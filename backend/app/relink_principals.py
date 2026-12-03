"""Audited relink of legacy provider subjects to canonical Entra principals (operator CLI).

    python -m app.relink_principals --mapping FILE.csv --operator ID [--dry-run] [--accept-unmapped]

Run this, with the migration (table-owner) database role, before serving traffic with
STN_OIDC_SUBJECT_MODE=tid_oid. Until a relink run is recorded, tid_oid mode refuses every
authenticated request (app.identity_principals.require_relink_complete), unless no legacy
subject is stored at all.

The mapping is an operator-supplied CSV with exactly the header legacy_sub,tid,oid. Each row
says which Entra tenant/object a legacy provider subject belongs to; it must come from the
identity provider's own records (for example a Graph export of the app's pairwise subjects).
Nothing is ever matched by email or any other profile attribute. Every tid must be in
STN_OIDC_ALLOWED_TENANT_IDS; each legacy_sub and each entra:<tid>:<oid> may appear only once.

In one transaction, every column in identity_principals.SUBJECT_COLUMNS holding a mapped
legacy subject is rewritten to the canonical subject (client and assessment payloads, whose
AES-GCM associated data includes the owner/author subject, are re-encrypted to match; the data
key must therefore be available, as for app.rekey), so registry status (suspended,
deactivated), client ownership, reviewer assignments, registrations and attestations carry
across unchanged. The immutability triggers on those tables are lifted for the rewrite and
restored before commit (PostgreSQL: ALTER TABLE ... DISABLE/ENABLE TRIGGER USER, so it needs
the table owner; SQLite: the triggers are dropped and recreated). The hash-chained audit trail
is not rewritten: each link is written to the append-only principal_links table and to the audit
chain, and a principal_relink_runs row records the run (mapping SHA-256, counts, operator).

If legacy subjects not in the mapping would remain, nothing is written unless
--accept-unmapped is given; unmapped subjects can never sign in under tid_oid, but any
records they own stay with them, so review the list first. --dry-run reports and rolls back.
Any collision (for example the canonical subject already registered in the same organisation)
aborts the whole run.

Exit status: 0 success, 1 refused or failed, 2 invalid input.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import uuid
from pathlib import Path
from typing import Any

from . import audit, db
from .crypto import decrypt_payload, encrypt_payload
from .auth import parse_allowed_tenants
from .identity_principals import NON_LEGACY_PREFIXES, legacy_subjects, present_subject_columns

ACTOR = "operator:relink"
HEADER = ["legacy_sub", "tid", "oid"]
_LEGACY = re.compile(r"^[A-Za-z0-9_.:@|+=/-]{1,256}$")
_OPERATOR = re.compile(r"^[A-Za-z0-9_.:@-]{1,128}$")


class RelinkInputError(ValueError):
    """The mapping file or arguments are invalid."""


class RelinkRefused(RuntimeError):
    """The relink would be unsafe; nothing was written."""


class _DryRun(Exception):
    pass


def parse_mapping(text: str, allowed_tenants: set[str]) -> list[dict[str, str]]:
    """Validate the CSV and return [{legacy_sub, tenant_id, object_id, application_subject}]."""
    if not allowed_tenants:
        raise RelinkInputError("STN_OIDC_ALLOWED_TENANT_IDS must list the tenant(s) being linked.")
    reader = csv.reader(io.StringIO(text))
    try:
        header = [h.strip() for h in next(reader)]
    except StopIteration:
        raise RelinkInputError("The mapping file is empty.") from None
    if header != HEADER:
        raise RelinkInputError("The mapping header must be exactly: legacy_sub,tid,oid")
    out: list[dict[str, str]] = []
    seen_legacy: set[str] = set()
    seen_canonical: set[str] = set()
    for line, row in enumerate(reader, start=2):
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != 3:
            raise RelinkInputError(f"Line {line}: expected 3 columns.")
        legacy, tid, oid = (cell.strip() for cell in row)
        if not _LEGACY.match(legacy) or legacy.lower().startswith(NON_LEGACY_PREFIXES):
            raise RelinkInputError(f"Line {line}: legacy_sub is not a valid legacy provider subject.")
        try:
            tenant_id, object_id = str(uuid.UUID(tid)), str(uuid.UUID(oid))
        except ValueError:
            raise RelinkInputError(f"Line {line}: tid and oid must be GUIDs.") from None
        if tenant_id not in allowed_tenants:
            raise RelinkInputError(f"Line {line}: tid is not in STN_OIDC_ALLOWED_TENANT_IDS.")
        canonical = f"entra:{tenant_id}:{object_id}"
        if legacy in seen_legacy:
            raise RelinkInputError(f"Line {line}: legacy_sub appears more than once.")
        if canonical in seen_canonical:
            raise RelinkInputError(f"Line {line}: two legacy subjects map to the same Entra object; "
                                   "merging identities needs a separate, reviewed decision.")
        seen_legacy.add(legacy)
        seen_canonical.add(canonical)
        out.append({"legacy_sub": legacy, "tenant_id": tenant_id, "object_id": object_id,
                    "application_subject": canonical})
    if not out:
        raise RelinkInputError("The mapping file has no rows.")
    return out


def _integrity_errors() -> tuple[type[BaseException], ...]:
    errors: list[type[BaseException]] = [sqlite3.IntegrityError]
    try:
        import psycopg
        errors.append(psycopg.errors.IntegrityError)
    except ImportError:  # pragma: no cover - PostgreSQL driver not installed
        pass
    return tuple(errors)


def _db_errors() -> tuple[type[BaseException], ...]:
    errors: list[type[BaseException]] = [sqlite3.Error]
    try:
        import psycopg
        errors.append(psycopg.Error)
    except ImportError:  # pragma: no cover
        pass
    return tuple(errors)


def _lift_triggers(conn: db.Conn) -> list[str]:
    """Disable the immutability triggers on subject tables; return what restore needs."""
    restore: list[str] = []
    for table in present_subject_columns(conn):
        if conn.kind == "postgres":
            conn.execute(f"ALTER TABLE {table} DISABLE TRIGGER USER")  # nosec B608 - fixed identifiers
            restore.append(f"ALTER TABLE {table} ENABLE TRIGGER USER")
        else:
            for trig in conn.execute(
                "SELECT name, sql FROM sqlite_master WHERE type = 'trigger' AND tbl_name = ?", (table,)
            ).fetchall():
                conn.execute(f'DROP TRIGGER "{trig["name"]}"')
                restore.append(trig["sql"])
    return restore


def _rebind_ciphertexts(conn: db.Conn, mapping: list[dict[str, str]], updated: dict[str, int]) -> None:
    """Client and assessment payloads are AES-GCM bound to the owner/author subject (AAD).

    Re-encrypt them under the canonical subject together with the subject change; an integrity
    failure aborts the whole relink rather than leave a record that can no longer be decrypted.
    """
    from .assessments import _aad as assessment_aad
    from .store import client_aad

    targets = (
        ("client_records", "owner_sub", client_aad),
        ("assessments", "author_sub", assessment_aad),
    )
    for table, column, aad in targets:
        count = 0
        for m in mapping:
            legacy, canonical = m["legacy_sub"], m["application_subject"]
            rows = conn.execute(
                f"SELECT id, ciphertext FROM {table} WHERE {column} = ?", (legacy,)  # nosec B608 - fixed identifiers
            ).fetchall()
            for row in rows:
                blob = row["ciphertext"]
                if blob:
                    try:
                        blob = encrypt_payload(decrypt_payload(blob, aad(row["id"], legacy)), aad(row["id"], canonical))
                    except Exception as exc:  # noqa: BLE001 - integrity or key failure: abort, write nothing
                        raise RelinkRefused(f"A {table} payload could not be verified for re-binding "
                                            f"(id {row['id']}); nothing was written.") from exc
                count += conn.execute(
                    f"UPDATE {table} SET ciphertext = ?, {column} = ? "  # nosec B608 - fixed identifiers
                    f"WHERE id = ? AND {column} = ?",
                    (blob, canonical, row["id"], legacy),
                ).rowcount
        if count:
            updated[f"{table}.{column}"] = count


def relink(mapping: list[dict[str, str]], operator: str, mapping_sha256: str, *,
           accept_unmapped: bool = False, dry_run: bool = False) -> dict[str, Any]:
    """Apply the mapping in one transaction. Returns a report; raises RelinkRefused if unsafe."""
    if not _OPERATOR.match(operator or ""):
        raise RelinkInputError("operator must be 1-128 characters of letters, digits or _ . : @ -")
    report: dict[str, Any] = {}
    try:
        with db.transaction() as conn:
            report = _apply(conn, mapping, operator, mapping_sha256, accept_unmapped)
            if dry_run:
                raise _DryRun()
    except _DryRun:
        report["dry_run"] = True
    return report


def _apply(conn: db.Conn, mapping: list[dict[str, str]], operator: str, mapping_sha256: str,
           accept_unmapped: bool) -> dict[str, Any]:
    db.lock_audit_chain(conn)
    existing = {r["legacy_sub"]: r["application_subject"]
                for r in conn.execute("SELECT legacy_sub, application_subject FROM principal_links").fetchall()}
    linked_canonical = {v: k for k, v in existing.items()}
    new_links = []
    for m in mapping:
        prior = existing.get(m["legacy_sub"])
        if prior is not None and prior != m["application_subject"]:
            raise RelinkRefused("A legacy subject in the mapping is already linked to a different principal.")
        other = linked_canonical.get(m["application_subject"])
        if other is not None and other != m["legacy_sub"]:
            raise RelinkRefused("An Entra principal in the mapping is already linked to a different legacy subject.")
        if prior is None:
            new_links.append(m)
    before = legacy_subjects(conn)
    mapped = {m["legacy_sub"] for m in mapping}
    unmapped = sorted(s for s in before if s not in mapped)
    report: dict[str, Any] = {
        "mapping_rows": len(mapping),
        "new_links": len(new_links),
        "legacy_subjects_before": len(before),
        "mapped_present": sorted(s for s in mapped if s in before),
        "mapped_absent": sorted(s for s in mapped if s not in before),
        "unmapped": unmapped,
    }
    if unmapped and not accept_unmapped:
        raise RelinkRefused(f"{len(unmapped)} legacy subject(s) are not in the mapping; review them and "
                            "re-run with --accept-unmapped only if they must stay unlinked.")
    restore = _lift_triggers(conn)
    updated: dict[str, int] = {}
    try:
        _rebind_ciphertexts(conn, mapping, updated)
        for table, columns in present_subject_columns(conn).items():
            for column in columns:
                count = 0
                for m in mapping:
                    count += conn.execute(
                        f"UPDATE {table} SET {column} = ? WHERE {column} = ?",  # nosec B608 - fixed identifiers
                        (m["application_subject"], m["legacy_sub"]),
                    ).rowcount
                if count:
                    updated[f"{table}.{column}"] = updated.get(f"{table}.{column}", 0) + count
    except _integrity_errors() as exc:
        raise RelinkRefused("The relink collided with existing data (for example a canonical subject already "
                            "registered in the same organisation); nothing was written.") from exc
    for statement in restore:
        conn.execute(statement)
    run_id = str(uuid.uuid4())
    stamp = audit.now()
    total = sum(updated.values())
    conn.execute(
        "INSERT INTO principal_relink_runs (id, method, mapping_sha256, linked_count, rows_updated, unmapped_count, "
        "operator, completed_at) VALUES (?, 'mapping', ?, ?, ?, ?, ?, ?)",
        (run_id, mapping_sha256, len(new_links), total, len(unmapped), operator, stamp),
    )
    for m in new_links:
        conn.execute(
            "INSERT INTO principal_links (legacy_sub, application_subject, tenant_id, object_id, run_id, linked_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (m["legacy_sub"], m["application_subject"], m["tenant_id"], m["object_id"], run_id, stamp),
        )
        audit.append(conn, ACTOR, "identity.principal_relinked", "identity_principal", m["application_subject"], "ok")
    outcome = "ok" if not unmapped else "ok_unmapped_accepted"
    audit.append(conn, ACTOR, "identity.relink_completed", "principal_relink_run", run_id, outcome,
                 content_hash=mapping_sha256)
    remaining = legacy_subjects(conn)
    if any(s in remaining for s in mapped):
        raise RelinkRefused("Mapped legacy subjects remain after the rewrite; nothing was written.")
    report.update({"run_id": run_id, "rows_updated": total, "updated": updated,
                   "legacy_subjects_after": len(remaining), "operator": operator,
                   "mapping_sha256": mapping_sha256})
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Relink legacy provider subjects to canonical Entra principals.")
    parser.add_argument("--mapping", required=True, help="CSV with header legacy_sub,tid,oid.")
    parser.add_argument("--operator", required=True, help="Who is running this (person or change-ticket id).")
    parser.add_argument("--accept-unmapped", action="store_true",
                        help="Complete even though some stored legacy subjects are not in the mapping.")
    parser.add_argument("--dry-run", action="store_true", help="Report what would change, then roll back.")
    args = parser.parse_args(argv)
    try:
        data = Path(args.mapping).read_bytes()
        allowed = parse_allowed_tenants(os.getenv("STN_OIDC_ALLOWED_TENANT_IDS", ""))
        mapping = parse_mapping(data.decode("utf-8-sig"), allowed)
        report = relink(mapping, args.operator, hashlib.sha256(data).hexdigest(),
                        accept_unmapped=args.accept_unmapped, dry_run=args.dry_run)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"relink: invalid input: {exc}", file=sys.stderr)
        return 2
    except RelinkRefused as exc:
        print(f"relink: refused: {exc}", file=sys.stderr)
        return 1
    except db.StoreNotConfigured as exc:
        print(f"relink: database not available: {exc}", file=sys.stderr)
        return 1
    except _db_errors() as exc:
        # For example: not the table owner (run with the migration role). Nothing was written.
        print(f"relink: database error ({type(exc).__name__}); nothing was written.", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
