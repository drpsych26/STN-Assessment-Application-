"""HIPC Rule 3A indirect health-information collection register.

This is an auditable workflow scaffold, not a legal decision engine. It records
indirect collection metadata, notice actions and independently recorded exception
decisions. It never stores clinical payloads or decides whether an exception is
legally available. Only synthetic data is permitted until privacy/legal approval.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import date
from typing import Any

from . import audit, db
from .assessments import InvalidInput, TransitionNotAllowed
from .store import RecordDisposed, RecordNotFound, client_row

RULE3A_START = date(2026, 5, 1)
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
    "id, org_id, client_id, source_type, source_agency, collection_date, purpose, "
    "intended_recipients, collecting_agency_name, collecting_agency_address, "
    "holding_agency_name, holding_agency_address, law_authorised, law_reference, "
    "created_by, created_at"
)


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
    return parsed


def _evidence_ref(value: Any) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str) or EVIDENCE_REF.fullmatch(value.strip()) is None:
        raise InvalidInput("evidence_ref must be a non-sensitive internal reference (1–120 safe characters).")
    return value.strip()


def _record(conn: db.Conn, collection_id: str, org: str) -> dict[str, Any] | None:
    return conn.execute(
        f"SELECT {_COLUMNS} FROM rule3a_collection_records WHERE id = ? AND org_id = ?",
        (collection_id, org),
    ).fetchone()


def _actions(conn: db.Conn, collection_id: str, org: str) -> list[dict[str, Any]]:
    return conn.execute(
        "SELECT id, action_type, action_date, method, evidence_ref, exception_code, rationale, "
        "related_action_id, decision, created_by, created_at FROM rule3a_collection_actions "
        "WHERE collection_id = ? AND org_id = ? ORDER BY created_at, id",
        (collection_id, org),
    ).fetchall()


def _public(row: dict[str, Any], actions: list[dict[str, Any]]) -> dict[str, Any]:
    result = dict(row)
    result["intended_recipients"] = json.loads(result["intended_recipients"])
    result["law_authorised"] = bool(result["law_authorised"])
    result["rule3a_applicable"] = date.fromisoformat(result["collection_date"]) >= RULE3A_START
    result["actions"] = actions
    result["notice_recorded"] = any(a["action_type"] == "notice_sent" for a in actions)
    result["exception_approved"] = any(
        a["action_type"] == "exception_decided" and a["decision"] == "approved" for a in actions
    )
    result["notice_action_required"] = (
        result["rule3a_applicable"] and not result["notice_recorded"] and not result["exception_approved"]
    )
    return result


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

    record_id = str(uuid.uuid4())
    with db.transaction() as conn:
        client = client_row(conn, client_id, org)
        if client is None:
            error, outcome = RecordNotFound(client_id), "denied_or_missing"
        elif client["disposed_at"] is not None:
            error, outcome = RecordDisposed(client_id), "rejected_disposed"
        else:
            error, outcome = None, "ok"
            conn.execute(
                "INSERT INTO rule3a_collection_records (id, org_id, client_id, source_type, source_agency, "
                "collection_date, purpose, intended_recipients, collecting_agency_name, collecting_agency_address, "
                "holding_agency_name, holding_agency_address, law_authorised, law_reference, created_by, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (record_id, org, client_id, source_type, source_agency, collected.isoformat(), purpose,
                 json.dumps(recipients, separators=(",", ":")), collecting_name, collecting_address,
                 holding_name, holding_address, int(law_authorised), law_reference, actor, audit.now()),
            )
        audit.append(conn, actor, "rule3a.collection.create", "rule3a_collection", record_id, outcome, org=org)
    if error:
        raise error
    with db.transaction() as conn:
        row = _record(conn, record_id, org)
        return _public(row, [])


def list_records(actor: str, org: str, client_id: str | None = None) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        sql = f"SELECT {_COLUMNS} FROM rule3a_collection_records WHERE org_id = ?"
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


def record_notice(actor: str, org: str, collection_id: str, action_date: Any, method: Any,
                  evidence_ref: Any = None) -> dict[str, Any]:
    when = _iso_date(action_date, "notice_date")
    if not isinstance(method, str) or method not in NOTICE_METHODS:
        raise InvalidInput(f"method must be one of: {', '.join(sorted(NOTICE_METHODS))}.")
    evidence = _evidence_ref(evidence_ref)
    action_id = str(uuid.uuid4())
    with db.transaction() as conn:
        row = _record(conn, collection_id, org)
        if row is None:
            error, outcome = RecordNotFound(collection_id), "denied_or_missing"
        else:
            actions = _actions(conn, collection_id, org)
            if any(a["action_type"] == "notice_sent" for a in actions):
                error, outcome = TransitionNotAllowed("A notice action is already recorded."), "rejected_state"
            elif any(a["action_type"] == "exception_decided" and a["decision"] == "approved" for a in actions):
                error, outcome = TransitionNotAllowed("A recorded approved exception exists; notice is not required by this workflow."), "rejected_state"
            else:
                error, outcome = None, "ok"
                conn.execute(
                    "INSERT INTO rule3a_collection_actions (id, org_id, collection_id, action_type, action_date, "
                    "method, evidence_ref, created_by, created_at) VALUES (?, ?, ?, 'notice_sent', ?, ?, ?, ?, ?)",
                    (action_id, org, collection_id, when.isoformat(), method, evidence, actor, audit.now()),
                )
        audit.append(conn, actor, "rule3a.notice.record", "rule3a_collection", collection_id, outcome, org=org)
    if error:
        raise error
    return next(r for r in list_records(actor, org) if r["id"] == collection_id)


def propose_exception(actor: str, org: str, collection_id: str, exception_code: Any,
                      rationale: Any, evidence_ref: Any = None) -> dict[str, Any]:
    if not isinstance(exception_code, str) or exception_code not in EXCEPTION_CODES:
        raise InvalidInput(f"exception_code must be one of: {', '.join(sorted(EXCEPTION_CODES))}.")
    reason = _text(rationale, "rationale", 1000)
    evidence = _evidence_ref(evidence_ref)
    action_id = str(uuid.uuid4())
    with db.transaction() as conn:
        row = _record(conn, collection_id, org)
        if row is None:
            error, outcome = RecordNotFound(collection_id), "denied_or_missing"
        else:
            actions = _actions(conn, collection_id, org)
            if any(a["action_type"] == "notice_sent" for a in actions):
                error, outcome = TransitionNotAllowed("A notice has already been recorded."), "rejected_state"
            elif any(a["action_type"] == "exception_decided" and a["decision"] == "approved" for a in actions):
                error, outcome = TransitionNotAllowed("An exception decision has already been approved."), "rejected_state"
            elif any(a["action_type"] == "exception_proposed" and not any(
                d["action_type"] == "exception_decided" and d["related_action_id"] == a["id"] for d in actions
            ) for a in actions):
                error, outcome = TransitionNotAllowed("An exception proposal is awaiting a second-person decision."), "rejected_state"
            else:
                error, outcome = None, "ok"
                conn.execute(
                    "INSERT INTO rule3a_collection_actions (id, org_id, collection_id, action_type, exception_code, "
                    "rationale, evidence_ref, created_by, created_at) "
                    "VALUES (?, ?, ?, 'exception_proposed', ?, ?, ?, ?, ?)",
                    (action_id, org, collection_id, exception_code, reason, evidence, actor, audit.now()),
                )
        audit.append(conn, actor, "rule3a.exception.propose", "rule3a_collection", collection_id, outcome, org=org)
    if error:
        raise error
    return next(r for r in list_records(actor, org) if r["id"] == collection_id)


def decide_exception(actor: str, org: str, collection_id: str, proposal_id: str,
                     decision: Any, rationale: Any, evidence_ref: Any = None) -> dict[str, Any]:
    if not isinstance(decision, str) or decision not in {"approved", "rejected"}:
        raise InvalidInput("decision must be approved or rejected.")
    reason = _text(rationale, "decision_rationale", 1000)
    evidence = _evidence_ref(evidence_ref)
    action_id = str(uuid.uuid4())
    with db.transaction() as conn:
        row = _record(conn, collection_id, org)
        if row is None:
            error, outcome = RecordNotFound(collection_id), "denied_or_missing"
        else:
            actions = _actions(conn, collection_id, org)
            proposal = next((a for a in actions if a["id"] == proposal_id and a["action_type"] == "exception_proposed"), None)
            already_decided = any(a["action_type"] == "exception_decided" and a["related_action_id"] == proposal_id for a in actions)
            if proposal is None:
                error, outcome = RecordNotFound(proposal_id), "denied_or_missing"
            elif proposal["created_by"] == actor:
                error, outcome = TransitionNotAllowed("A different authorised person must decide the exception proposal."), "rejected_same_person"
            elif already_decided:
                error, outcome = TransitionNotAllowed("This exception proposal has already been decided."), "rejected_state"
            elif any(a["action_type"] == "notice_sent" for a in actions):
                error, outcome = TransitionNotAllowed("A notice has already been recorded."), "rejected_state"
            else:
                error, outcome = None, "ok"
                conn.execute(
                    "INSERT INTO rule3a_collection_actions (id, org_id, collection_id, action_type, related_action_id, "
                    "decision, rationale, evidence_ref, created_by, created_at) "
                    "VALUES (?, ?, ?, 'exception_decided', ?, ?, ?, ?, ?, ?)",
                    (action_id, org, collection_id, proposal_id, decision, reason, evidence, actor, audit.now()),
                )
        audit.append(conn, actor, "rule3a.exception.decide", "rule3a_collection", collection_id, outcome, org=org)
    if error:
        raise error
    return next(r for r in list_records(actor, org) if r["id"] == collection_id)
