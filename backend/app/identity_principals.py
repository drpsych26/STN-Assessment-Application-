"""Canonical Entra principal registry for the optional tid/oid identity mode.

The application subject is entra:<tid>:<oid>. Provider pairwise sub values are retained
separately and may rotate across app registrations without changing the STN principal.
No email matching or automatic legacy-account relinking is performed.

Switching an existing database to tid_oid changes every caller's subject, so rows keyed by
legacy provider subjects (accounts, suspensions, client ownership, assignments...) would no
longer match anyone. tid_oid mode therefore refuses every authenticated request (RelinkPending)
until a principal_relink_runs row exists: written by the audited operator relink
(python -m app.relink_principals), or automatically here when no legacy-format subject is
stored anywhere in SUBJECT_COLUMNS.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from . import accounts, audit, db

# Throttle for last_seen_at writes, matching the account registry.
LAST_SEEN_INTERVAL = accounts.LAST_SEEN_INTERVAL

# Every column that stores an application subject, by table. Kept complete by
# tests/test_principal_relink.py, which compares it with the migrated schema.
# Not listed, deliberately:
# - audit_events.actor_sub: the hash-chained audit trail is never rewritten; the relink records
#   each legacy -> canonical link in principal_links and the audit chain instead.
# - identity_principals.token_sub, identity_principal_events.*_token_sub: provider subjects by design.
SUBJECT_COLUMNS: dict[str, tuple[str, ...]] = {
    "client_records": ("owner_sub",),
    "assessments": ("author_sub", "reviewer_sub", "signed_off_by"),
    "safety_flags": ("raised_by", "acknowledged_by"),
    "consents": ("captured_by", "withdrawn_by"),
    "legal_holds": ("placed_by", "released_by"),
    "disposals": ("requested_by", "decided_by"),
    "exports": ("exported_by",),
    "review_assignments": ("reviewer_sub", "assigned_by", "ended_by"),
    "clinician_accounts": ("subject", "invited_by", "status_changed_by"),
    "account_events": ("subject", "actor"),
    "account_reactivations": ("subject", "requested_by", "decided_by"),
    "privacy_requests": ("logged_by", "responded_by", "closed_by"),
    "correction_statements": ("attached_by",),
    "safety_escalations": ("opened_by", "owner_sub", "resolved_by"),
    # HIPC Rule 3A register (PR #116). Listed ahead of that table existing; present_subject_columns
    # skips tables not yet created, so this registry works whichever order the migrations land in.
    "rule3a_collection_records": ("created_by",),
    "rule3a_collection_actions": ("created_by",),
    "identity_verification_events": ("subject",),
    "client_accounts": ("subject", "invited_by", "activated_by", "status_changed_by"),
    "client_acknowledgements": ("subject",),
    "clinician_registrations": ("subject",),
    "attestations": ("subject", "attested_by", "revoked_by"),
    "registration_findings": ("subject", "recorded_by"),
    "notification_outbox": ("recipient_sub",),
    "notification_preferences": ("subject",),
}

# Values with these prefixes are not provider subjects: canonical principals and the
# operator/system actors written by CLIs and workers.
NON_LEGACY_PREFIXES = ("entra:", "operator:", "system:")
AUTO_RUN_ID = "auto-no-legacy"
AUTO_OPERATOR = "system:relink-gate"


class RelinkPending(RuntimeError):
    """tid_oid mode is on but legacy subjects are stored and no relink has completed."""


def _legacy_filter(column: str) -> str:
    clauses = " AND ".join(f"{column} NOT LIKE ?" for _ in NON_LEGACY_PREFIXES)
    return f"{column} IS NOT NULL AND {clauses}"


_LEGACY_PARAMS = tuple(f"{prefix}%" for prefix in NON_LEGACY_PREFIXES)


def _table_exists(conn: db.Conn, table: str) -> bool:
    if conn.kind == "postgres":
        row = conn.execute("SELECT to_regclass(?) AS t", (table,)).fetchone()
        return row is not None and row["t"] is not None
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)
    ).fetchone() is not None


def present_subject_columns(conn: db.Conn) -> dict[str, tuple[str, ...]]:
    """SUBJECT_COLUMNS restricted to tables that exist in this database's schema."""
    return {t: cols for t, cols in SUBJECT_COLUMNS.items() if _table_exists(conn, t)}


def legacy_subjects(conn: db.Conn) -> dict[str, int]:
    """Every legacy-format subject still stored, with the number of column values holding it."""
    found: dict[str, int] = {}
    for table, columns in present_subject_columns(conn).items():
        for column in columns:
            rows = conn.execute(
                f"SELECT {column} AS s, COUNT(*) AS n FROM {table} "  # nosec B608 - fixed identifiers
                f"WHERE {_legacy_filter(column)} GROUP BY {column}",
                _LEGACY_PARAMS,
            ).fetchall()
            for row in rows:
                found[row["s"]] = found.get(row["s"], 0) + int(row["n"])
    return found


def relink_complete(conn: db.Conn) -> bool:
    return conn.execute("SELECT 1 AS x FROM principal_relink_runs LIMIT 1").fetchone() is not None


def require_relink_complete(conn: db.Conn) -> None:
    """Fail closed in tid_oid mode until a relink run exists; record one if nothing needs relinking."""
    if relink_complete(conn):
        return
    if legacy_subjects(conn):
        raise RelinkPending("Legacy subjects are stored and no principal relink has completed.")
    inserted = conn.execute(
        "INSERT INTO principal_relink_runs (id, method, operator, completed_at) VALUES (?, 'auto_no_legacy', ?, ?) "
        "ON CONFLICT(id) DO NOTHING",
        (AUTO_RUN_ID, AUTO_OPERATOR, audit.now()),
    ).rowcount
    if inserted:
        audit.append(conn, AUTO_OPERATOR, "identity.relink_completed", "principal_relink_run", AUTO_RUN_ID,
                     "no_legacy_subjects")


def _fresh(stamp: str | None) -> bool:
    if not stamp:
        return False
    try:
        seen = datetime.fromisoformat(stamp)
    except ValueError:
        return False
    return seen >= datetime.now(timezone.utc) - timedelta(seconds=LAST_SEEN_INTERVAL)


_SELECT = ("SELECT tenant_id, object_id, issuer, token_sub, last_seen_at FROM identity_principals "
           "WHERE application_subject = ?")


def record(application_subject: str, tenant_id: str, object_id: str, issuer: str, token_sub: str) -> None:
    """Gate on relink completion, then record first sighting and any provider-subject change.

    An unchanged sighting updates last_seen_at at most once every LAST_SEEN_INTERVAL seconds.
    """
    with db.transaction() as conn:
        require_relink_complete(conn)
        row = conn.execute(_SELECT, (application_subject,)).fetchone()
        if row is None:
            stamp = audit.now()
            conn.execute(
                "INSERT INTO identity_principals "
                "(application_subject, tenant_id, object_id, issuer, token_sub, first_seen_at, last_seen_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(application_subject) DO NOTHING",
                (application_subject, tenant_id, object_id, issuer, token_sub, stamp, stamp),
            )
            row = conn.execute(_SELECT, (application_subject,)).fetchone()
        if row is None or row["tenant_id"] != tenant_id or row["object_id"] != object_id:
            raise db.StoreNotConfigured("Canonical identity principal registry is inconsistent.")
        if row["token_sub"] != token_sub:
            stamp = audit.now()
            conn.execute(
                "INSERT INTO identity_principal_events "
                "(id, application_subject, issuer, previous_token_sub, new_token_sub, changed_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), application_subject, issuer, row["token_sub"], token_sub, stamp),
            )
            conn.execute(
                "UPDATE identity_principals SET issuer = ?, token_sub = ?, last_seen_at = ?, token_sub_changed_at = ? "
                "WHERE application_subject = ?",
                (issuer, token_sub, stamp, stamp, application_subject),
            )
            audit.append(conn, application_subject, "identity.token_subject_changed", "identity_principal",
                         application_subject, "ok")
        elif row["issuer"] != issuer or not _fresh(row["last_seen_at"]):
            conn.execute(
                "UPDATE identity_principals SET issuer = ?, last_seen_at = ? WHERE application_subject = ?",
                (issuer, audit.now(), application_subject),
            )
