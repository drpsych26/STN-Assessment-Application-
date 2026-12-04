"""HIPC Rule 3A indirect health-information collection register.

This is an auditable workflow scaffold, not a legal decision engine. It records
indirect collection metadata, notice actions and independently recorded exception
decisions. It never stores clinical payloads or decides whether an exception is
legally available. Only synthetic data is permitted until privacy/legal approval.

Free text that may identify the client or describe their health (source agency,
purpose, exception rationale) is stored only as ciphertext (app.crypto), bound by
associated data to its row, organisation and client. Client disposal
(app.governance) empties that ciphertext and marks the rows disposed; disposed
registers keep their metadata tombstone and accept no new actions.

Workflow steps lock the parent collection row (SELECT ... FOR UPDATE on PostgreSQL;
SQLite's BEGIN IMMEDIATE already serialises writers) before checking state, and
partial unique indexes enforce one notice per collection and one decision per
proposal. A unique-index violation is reported as a state conflict.

Dates are checked against today's date in New Zealand (Pacific/Auckland): a notice
or collection date in the future is rejected. Each record reports
days_since_collection. notice_overdue is null unless STN_RULE3A_NOTICE_OVERDUE_DAYS
is set: no statutory day count is assumed, and the threshold needs privacy-officer
sign-off before it is configured.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import date, datetime
from typing import Any, Callable
from zoneinfo import ZoneInfo

from . import audit, db
from .assessments import InvalidInput, TransitionNotAllowed
from .crypto import decrypt_payload, encrypt_payload
from .store import RecordDisposed, RecordNotFound, client_row

RULE3A_START = date(2026, 5, 1)
NZ_TZ = ZoneInfo("Pacific/Auckland")
# Days after collection at which an outstanding notice is reported as overdue. Deliberately
# no default: Rule 3A sets no fixed day count, so the value is an organisational policy that
# needs privacy-officer sign-off. Unset or invalid -> notice_overdue is null (unknown).
NOTICE_OVERDUE_ENV = "STN_RULE3A_NOTICE_OVERDUE_DAYS"
SOURCE_TYPES = {"referral", "clinician_third_party", "imported_record", "integration", "other"}
# Candidate grounds mirror HIPC Rule 3A(3)–(4). These are labels only:
# recording one does not establish that the statutory test is met.
EXCEPTION_CODES = {
    "previously_made_aware",
    "prejudice_individual_interests",
    "prejudice_collection_purpose",
    "not_reasonably_practicable",
    "maintenance_of_law",
    "protection_of_public_revenue",
    "court_or_tribunal_proceedings",
    "serious_public_health_or_safety_threat",
    "serious_threat_to_another_individual",
    "publicly_available_information",
    "family_or_genetic_history_from_individual",
    "not_identifiable",
    "statistical_use_not_identifiable_on_publication",
    "ethics_approved_research_not_identifiable_on_publication",
}
NOTICE_METHODS = {"secure_email", "letter", "phone", "in_person", "secure_portal", "other"}
EVIDENCE_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}$")
_COLUMNS = (
    "id, org_id, client_id, source_type, detail_ciphertext, collection_date, "
    "intended_recipients, collecting_agency_name, collecting_agency_address, "
    "holding_agency_name, holding_agency_address, law_authorised, law_reference, "
    "created_by, created_at, disposed_at"
)
_ACTION_COLUMNS = (
    "id, action_type, action_date, method, evidence_ref, exception_code, rationale_ciphertext, "
    "related_action_id, decision, created_by, created_at, disposed_at"
)


def collection_aad(record_id: str, org: str, client_id: str) -> bytes:
    return f"rule3a_collection\x1f{record_id}\x1f{org}\x1f{client_id}".encode("utf-8")


def action_aad(action_id: str, collection_id: str) -> bytes:
    return f"rule3a_action\x1f{action_id}\x1f{collection_id}".encode("utf-8")


def _today() -> date:
    """Today's date in New Zealand, where the collecting agency operates."""
    return datetime.now(NZ_TZ).date()


def notice_overdue_days() -> int | None:
    raw = os.getenv(NOTICE_OVERDUE_ENV, "").strip()
    if not raw.isdigit() or int(raw) < 1:
        return None
    return int(raw)


def _text(value: Any, field: str, maximum: int, *, required: bool = True) -> str | None:
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise InvalidInput(f"{field} must be text.")
    value = value.strip()
    if (required and not value) or len(value) > maximum:
        raise InvalidInput(f"{field} is required and must be no more than {maximum} characters.")
    return value or None


def _iso_date(value: Any, field: str) -> date:
    if not isinstance(value, str):
        raise InvalidInput(f"{field} must use YYYY-MM-DD.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise InvalidInput(f"{field} must use YYYY-MM-DD.") from exc
    if parsed.isoformat() != value:
        raise InvalidInput(f"{field} must use YYYY-MM-DD.")
    if parsed > _today():
        raise InvalidInput(f"{field} cannot be later than today (New Zealand time).")
    return parsed


def _evidence_ref(value: Any) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str) or EVIDENCE_REF.fullmatch(value.strip()) is None:
        raise InvalidInput("evidence_ref must be a non-sensitive internal reference (1–120 safe characters).")
    return value.strip()


def _record(conn: db.Conn, collection_id: str, org: str, *, lock: bool = False) -> dict[str, Any] | None:
    sql = f"SELECT {_COLUMNS} FROM rule3a_collection_records WHERE id = ? AND org_id = ?"  # nosec B608 - fixed column list; values are bound
    if lock and conn.kind == "postgres":  # SQLite: BEGIN IMMEDIATE already holds the write lock
        sql += " FOR UPDATE"
    return conn.execute(sql, (collection_id, org)).fetchone()


def _actions(conn: db.Conn, collection_id: str, org: str) -> list[dict[str, Any]]:
    return conn.execute(
        f"SELECT {_ACTION_COLUMNS} FROM rule3a_collection_actions "  # nosec B608 - fixed column list; values are bound
        "WHERE collection_id = ? AND org_id = ? ORDER BY created_at, id",
        (collection_id, org),
    ).fetchall()


def _public_action(action: dict[str, Any], collection_id: str) -> dict[str, Any]:
    result = dict(action)
    blob = result.pop("rationale_ciphertext")
    disposed_at = result.pop("disposed_at")
    result["rationale"] = (
        decrypt_payload(blob, action_aad(result["id"], collection_id))["rationale"]
        if blob and disposed_at is None else None
    )
    return result


def _public(row: dict[str, Any], actions: list[dict[str, Any]]) -> dict[str, Any]:
    result = dict(row)
    blob = result.pop("detail_ciphertext")
    result["disposed"] = result["disposed_at"] is not None
    detail = (
        decrypt_payload(blob, collection_aad(result["id"], result["org_id"], result["client_id"]))
        if blob and not result["disposed"] else {}
    )
    result["source_agency"] = detail.get("source_agency")
    result["purpose"] = detail.get("purpose")
    result["intended_recipients"] = json.loads(result["intended_recipients"])
    result["law_authorised"] = bool(result["law_authorised"])
    collected = date.fromisoformat(result["collection_date"])
    result["rule3a_applicable"] = collected >= RULE3A_START
    result["actions"] = [_public_action(a, result["id"]) for a in actions]
    result["notice_recorded"] = any(a["action_type"] == "notice_sent" for a in actions)
    result["exception_approved"] = any(
        a["action_type"] == "exception_decided" and a["decision"] == "approved" for a in actions
    )
    result["notice_action_required"] = (
        result["rule3a_applicable"] and not result["notice_recorded"] and not result["exception_approved"]
    )
    result["days_since_collection"] = (_today() - collected).days
    threshold = notice_overdue_days()
    result["notice_overdue"] = (
        None if threshold is None
        else bool(result["notice_action_required"] and result["days_since_collection"] > threshold)
    )
    return result


def _unique_violation(exc: BaseException) -> bool:
    if isinstance(exc, sqlite3.IntegrityError):
        return "UNIQUE constraint failed" in str(exc)
    return getattr(exc, "sqlstate", None) == "23505"  # psycopg UniqueViolation


def create_record(actor: str, org: str, payload: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "client_id", "source_type", "source_agency", "collection_date", "purpose",
        "intended_recipients", "collecting_agency_name", "collecting_agency_address",
        "holding_agency_name", "holding_agency_address", "law_authorised", "law_reference",
    }
    if set(payload) != allowed:
        raise InvalidInput("The indirect-collection record must contain exactly the documented fields.")
    client_id = _text(payload["client_id"], "client_id", 80)
    source_type = payload["source_type"]
    if not isinstance(source_type, str) or source_type not in SOURCE_TYPES:
        raise InvalidInput(f"source_type must be one of: {', '.join(sorted(SOURCE_TYPES))}.")
    source_agency = _text(payload["source_agency"], "source_agency", 200)
    collected = _iso_date(payload["collection_date"], "collection_date")
    purpose = _text(payload["purpose"], "purpose", 500)
    recipients = payload["intended_recipients"]
    if not isinstance(recipients, list) or not 1 <= len(recipients) <= 20:
        raise InvalidInput("intended_recipients must be a list containing 1–20 entries.")
    recipients = [_text(v, "intended recipient", 200) for v in recipients]
    collecting_name = _text(payload["collecting_agency_name"], "collecting_agency_name", 200)
    collecting_address = _text(payload["collecting_agency_address"], "collecting_agency_address", 300)
    holding_name = _text(payload["holding_agency_name"], "holding_agency_name", 200)
    holding_address = _text(payload["holding_agency_address"], "holding_agency_address", 300)
    law_authorised = payload["law_authorised"]
    if not isinstance(law_authorised, bool):
        raise InvalidInput("law_authorised must be true or false.")
    law_reference = _text(payload["law_reference"], "law_reference", 300, required=False)
    if law_authorised and not law_reference:
        raise InvalidInput("law_reference is required when law_authorised is true.")
    if not law_authorised and law_reference:
        raise InvalidInput("law_reference must be omitted when collection is not authorised or required by law.")

    db.dialect()  # fail closed before encrypting or touching storage
    record_id = str(uuid.uuid4())
    blob = encrypt_payload({"source_agency": source_agency, "purpose": purpose},
                           collection_aad(record_id, org, client_id))
    result: dict[str, Any] | None = None
    with db.transaction() as conn:
        client = client_row(conn, client_id, org)
        if client is None:
            error, outcome = RecordNotFound(client_id), "denied_or_missing"
        elif client["disposed_at"] is not None:
            error, outcome = RecordDisposed(client_id), "rejected_disposed"
        else:
            error, outcome = None, "ok"
            conn.execute(
                "INSERT INTO rule3a_collection_records (id, org_id, client_id, source_type, detail_ciphertext, "
                "collection_date, intended_recipients, collecting_agency_name, collecting_agency_address, "
                "holding_agency_name, holding_agency_address, law_authorised, law_reference, created_by, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (record_id, org, client_id, source_type, blob, collected.isoformat(),
                 json.dumps(recipients, separators=(",", ":")), collecting_name, collecting_address,
                 holding_name, holding_address, int(law_authorised), law_reference, actor, audit.now()),
            )
            result = _public(_record(conn, record_id, org), [])
        if error is None:
            audit.append(conn, actor, "rule3a.collection.create", "rule3a_collection", record_id, outcome, org=org)
        else:  # nothing was created: audit against the client id the caller supplied
            audit.append(conn, actor, "rule3a.collection.create", "client", client_id, outcome, org=org)
    if error:
        raise error
    return result


def list_records(actor: str, org: str, client_id: str | None = None) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        sql = f"SELECT {_COLUMNS} FROM rule3a_collection_records WHERE org_id = ?"  # nosec B608 - fixed column list; values are bound
        params: list[Any] = [org]
        if client_id:
            sql += " AND client_id = ?"
            params.append(client_id)
        rows = conn.execute(sql + " ORDER BY collection_date DESC, created_at DESC", tuple(params)).fetchall()
        output = []
        for row in rows:
            output.append(_public(row, _actions(conn, row["id"], org)))
        audit.append(conn, actor, "rule3a.collection.list", "rule3a_collection", client_id, "ok", org=org)
        return output


_Step = Callable[[db.Conn, dict[str, Any], list[dict[str, Any]]], tuple[Exception | None, str]]


def _workflow_step(actor: str, org: str, collection_id: str, action: str, step: _Step) -> dict[str, Any]:
    """Lock the collection row, run the state checks and insert, audit, and return that one record."""
    result: dict[str, Any] | None = None
    try:
        with db.transaction() as conn:
            row = _record(conn, collection_id, org, lock=True)
            client = client_row(conn, row["client_id"], org) if row is not None else None
            if row is None or client is None:
                error, outcome = RecordNotFound(collection_id), "denied_or_missing"
            elif row["disposed_at"] is not None or client["disposed_at"] is not None:
                error, outcome = RecordDisposed(collection_id), "rejected_disposed"
            else:
                error, outcome = step(conn, row, _actions(conn, collection_id, org))
                if error is None:
                    result = _public(row, _actions(conn, collection_id, org))
            audit.append(conn, actor, action, "rule3a_collection", collection_id, outcome, org=org)
    except Exception as exc:
        if not _unique_violation(exc):
            raise
        with db.transaction() as conn:
            audit.append(conn, actor, action, "rule3a_collection", collection_id, "rejected_state", org=org)
        raise TransitionNotAllowed("A conflicting Rule 3A action was recorded at the same time; reload and retry.") from exc
    if error:
        raise error
    return result


def record_notice(actor: str, org: str, collection_id: str, action_date: Any, method: Any,
                  evidence_ref: Any = None) -> dict[str, Any]:
    when = _iso_date(action_date, "notice_date")
    if not isinstance(method, str) or method not in NOTICE_METHODS:
        raise InvalidInput(f"method must be one of: {', '.join(sorted(NOTICE_METHODS))}.")
    evidence = _evidence_ref(evidence_ref)
    action_id = str(uuid.uuid4())

    def step(conn: db.Conn, row: dict[str, Any], actions: list[dict[str, Any]]) -> tuple[Exception | None, str]:
        if any(a["action_type"] == "notice_sent" for a in actions):
            return TransitionNotAllowed("A notice action is already recorded."), "rejected_state"
        if any(a["action_type"] == "exception_decided" and a["decision"] == "approved" for a in actions):
            return TransitionNotAllowed(
                "A recorded approved exception exists; notice is not required by this workflow."), "rejected_state"
        conn.execute(
            "INSERT INTO rule3a_collection_actions (id, org_id, collection_id, action_type, action_date, "
            "method, evidence_ref, created_by, created_at) VALUES (?, ?, ?, 'notice_sent', ?, ?, ?, ?, ?)",
            (action_id, org, collection_id, when.isoformat(), method, evidence, actor, audit.now()),
        )
        return None, "ok"

    return _workflow_step(actor, org, collection_id, "rule3a.notice.record", step)


def propose_exception(actor: str, org: str, collection_id: str, exception_code: Any,
                      rationale: Any, evidence_ref: Any = None) -> dict[str, Any]:
    if not isinstance(exception_code, str) or exception_code not in EXCEPTION_CODES:
        raise InvalidInput(f"exception_code must be one of: {', '.join(sorted(EXCEPTION_CODES))}.")
    reason = _text(rationale, "rationale", 1000)
    evidence = _evidence_ref(evidence_ref)
    db.dialect()
    action_id = str(uuid.uuid4())
    blob = encrypt_payload({"rationale": reason}, action_aad(action_id, collection_id))

    def step(conn: db.Conn, row: dict[str, Any], actions: list[dict[str, Any]]) -> tuple[Exception | None, str]:
        if any(a["action_type"] == "notice_sent" for a in actions):
            return TransitionNotAllowed("A notice has already been recorded."), "rejected_state"
        if any(a["action_type"] == "exception_decided" and a["decision"] == "approved" for a in actions):
            return TransitionNotAllowed("An exception decision has already been approved."), "rejected_state"
        if any(a["action_type"] == "exception_proposed" and not any(
            d["action_type"] == "exception_decided" and d["related_action_id"] == a["id"] for d in actions
        ) for a in actions):
            return TransitionNotAllowed("An exception proposal is awaiting a second-person decision."), "rejected_state"
        conn.execute(
            "INSERT INTO rule3a_collection_actions (id, org_id, collection_id, action_type, exception_code, "
            "rationale_ciphertext, evidence_ref, created_by, created_at) "
            "VALUES (?, ?, ?, 'exception_proposed', ?, ?, ?, ?, ?)",
            (action_id, org, collection_id, exception_code, blob, evidence, actor, audit.now()),
        )
        return None, "ok"

    return _workflow_step(actor, org, collection_id, "rule3a.exception.propose", step)


def decide_exception(actor: str, org: str, collection_id: str, proposal_id: str,
                     decision: Any, rationale: Any, evidence_ref: Any = None) -> dict[str, Any]:
    if not isinstance(decision, str) or decision not in {"approved", "rejected"}:
        raise InvalidInput("decision must be approved or rejected.")
    reason = _text(rationale, "decision_rationale", 1000)
    evidence = _evidence_ref(evidence_ref)
    db.dialect()
    action_id = str(uuid.uuid4())
    blob = encrypt_payload({"rationale": reason}, action_aad(action_id, collection_id))

    def step(conn: db.Conn, row: dict[str, Any], actions: list[dict[str, Any]]) -> tuple[Exception | None, str]:
        proposal = next((a for a in actions if a["id"] == proposal_id and a["action_type"] == "exception_proposed"), None)
        already_decided = any(a["action_type"] == "exception_decided" and a["related_action_id"] == proposal_id
                              for a in actions)
        if proposal is None:
            return RecordNotFound(proposal_id), "denied_or_missing"
        if proposal["created_by"] == actor:
            return TransitionNotAllowed("A different authorised person must decide the exception proposal."), \
                "rejected_same_person"
        if already_decided:
            return TransitionNotAllowed("This exception proposal has already been decided."), "rejected_state"
        if any(a["action_type"] == "notice_sent" for a in actions):
            return TransitionNotAllowed("A notice has already been recorded."), "rejected_state"
        conn.execute(
            "INSERT INTO rule3a_collection_actions (id, org_id, collection_id, action_type, related_action_id, "
            "decision, rationale_ciphertext, evidence_ref, created_by, created_at) "
            "VALUES (?, ?, ?, 'exception_decided', ?, ?, ?, ?, ?, ?)",
            (action_id, org, collection_id, proposal_id, decision, blob, evidence, actor, audit.now()),
        )
        return None, "ok"

    return _workflow_step(actor, org, collection_id, "rule3a.exception.decide", step)


def dispose_for_client(conn: db.Conn, org: str, client_id: str, stamp: str) -> list[str]:
    """Empty Rule 3A free-text ciphertext for a client being disposed (called by app.governance).

    Metadata (dates, source type, agency names, action types and decisions) remains as a
    tombstone; no further Rule 3A action can be recorded. Returns the disposed record ids.
    Runs inside the caller's transaction and before the caller's audit appends, so row locks
    are taken in the same order as the workflow steps (collection row, then audit chain).
    """
    ids = [r["id"] for r in conn.execute(
        "SELECT id FROM rule3a_collection_records WHERE client_id = ? AND org_id = ? AND disposed_at IS NULL "
        "ORDER BY id", (client_id, org)).fetchall()]
    if not ids:
        return []
    conn.execute(
        "UPDATE rule3a_collection_records SET detail_ciphertext = ?, disposed_at = ? "
        "WHERE client_id = ? AND org_id = ? AND disposed_at IS NULL",
        (b"", stamp, client_id, org),
    )
    conn.execute(
        "UPDATE rule3a_collection_actions SET rationale_ciphertext = CASE WHEN rationale_ciphertext IS NULL "
        "THEN NULL ELSE ? END, disposed_at = ? WHERE org_id = ? AND disposed_at IS NULL AND collection_id IN "
        "(SELECT id FROM rule3a_collection_records WHERE client_id = ? AND org_id = ?)",
        (b"", stamp, org, client_id, org),
    )
    return ids
