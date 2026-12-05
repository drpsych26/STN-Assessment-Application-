"""Safety escalations: open, acknowledge (take ownership) and resolve, with unresolved-case monitoring.

This complements app.assessments' safety flags (raised at submission, acknowledged before
review). An escalation tracks a safety concern about a client through to a documented
outcome, whether it came from an assessment item, an acknowledged flag, a clinician's own
report, client contact or a third-party report.

Rules (enforced here and by the schema; covered by tests/test_safety_escalations.py):
- Clinical staff (clinician or reviewer role) open, acknowledge and resolve. Admins see the
  monitoring queue (identifiers, codes and times only) but cannot act: administrative
  privilege is not clinical authority.
- Case access (see, open, acknowledge, take over, resolve) is limited to: the client record's
  owning clinician; the reviewer assigned to the linked active or signed-off review; the
  clinician who currently owns the escalation (acknowledged or took it over), who keeps access
  even if the linked review is reassigned; and subjects listed in STN_SAFETY_NOTIFY_SUBJECTS
  (the on-call roster) who also hold a clinical role. The roster is the same list that is
  notified, so anyone told about a case can act on it when the owner is off shift. Other
  clinicians in the organisation do not get access. A roster member who is an admin without a
  clinical role is still excluded. Roster membership is an engineering default pending D-SAFE-01.
- Severity is one of four tiers (routine_monitoring, increased_concern, urgent_assessment,
  immediate_emergency) and is fixed once opened. If concern rises, open a new escalation at
  the higher tier; the earlier one stays on record.
- Acknowledging makes the acknowledging clinician the owner. Ownership can be taken over by
  another clinical user (handover); every change is audited.
- Resolution needs an acknowledged escalation, a coded outcome and a documentation reference:
  a signed-off assessment of the same client in the same organisation, signed off at or after
  the escalation was opened (older documentation cannot close a newer concern). The assessment
  id and its content hash are stored on the resolution record and the hash on the audit event.
  Free text is not accepted.
  TODO(D-SAFE-07, clinical decision, do not change in engineering): requiring an independently
  signed-off assessment means a crisis case for a new client, or one where no reviewer is
  available, cannot be closed until a second clinician signs documentation off. The clinical
  lead must decide what documentation may close an escalation without an independent sign-off
  (for example, a contemporaneous clinician-authored record). Until decided, the stricter rule stays.
- Resolved escalations are final. Rows are never deleted (schema triggers).
- The acknowledgement deadline is snapshotted when an escalation is opened and persisted.
  Changing STN_SAFETY_ACK_MINUTES later does not rewrite historical deadlines.
- Default and configured windows remain placeholders pending clinical approval.

Notifications: opening an escalation queues a content-free notice (app.notifications) to the
client record's owning clinician and to the subjects in STN_SAFETY_NOTIFY_SUBJECTS (comma-separated,
for an on-call roster), excluding the person who opened it. The notice is in the same transaction,
so the escalation never depends on the provider; delivery failures are retried and then dead-lettered
where admins can see them. queue_overdue_notifications() (run by the scheduled dispatcher) sends one
overdue notice per escalation. Who must be notified, and how fast, is clinical decision D-SAFE-01;
these recipients are engineering defaults, not an approved operating roster.

What this module does not do: it does not page or phone anyone, and a sent notification does not
mean anyone has read it. Nothing here implies anyone is watching the queue. A positive screen is
not a risk classification: the tier is a clinician's judgement recorded by that clinician.
For immediate danger the client-facing instruction is always to call 111; nothing here replaces it.

Codes and identifiers only enter the database and the audit chain; no clinical content.
"""
from __future__ import annotations

import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from . import audit, db, notifications
from .rbac import CLINICAL_ROLES

SEVERITIES = ("routine_monitoring", "increased_concern", "urgent_assessment", "immediate_emergency")
SOURCES = frozenset({"assessment_item", "safety_flag", "clinician_report", "client_contact", "third_party_report"})
RESOLUTION_CODES = frozenset({
    "emergency_services_contacted", "referred_crisis_team", "safety_plan_agreed",
    "urgent_appointment_booked", "monitoring_plan_documented", "no_current_risk_documented",
})
ACK_ENV = "STN_SAFETY_ACK_MINUTES"
# PLACEHOLDER acknowledgement windows (minutes). Not clinically approved.
DEFAULT_ACK_MINUTES = {
    "immediate_emergency": 5,
    "urgent_assessment": 60,
    "increased_concern": 24 * 60,
    "routine_monitoring": 7 * 24 * 60,
}
_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
NOTIFY_ENV = "STN_SAFETY_NOTIFY_SUBJECTS"
URGENT_TIERS = frozenset({"immediate_emergency", "urgent_assessment"})


def _recipients(conn: db.Conn, org: str, client_id: str, exclude: str | None) -> list[str]:
    owner = conn.execute("SELECT owner_sub FROM client_records WHERE id = ? AND org_id = ?", (client_id, org)).fetchone()
    roster = [s.strip() for s in os.getenv(NOTIFY_ENV, "").split(",") if s.strip()]
    people = ([owner["owner_sub"]] if owner else []) + roster
    return [p for p in dict.fromkeys(people) if p != exclude]


def _priority(severity: str) -> str:
    return "urgent" if severity in URGENT_TIERS else "routine"


class EscalationError(Exception):
    """Base class; routes map subclasses to HTTP status codes."""


class EscalationNotFound(EscalationError):
    pass


class EscalationInvalidInput(EscalationError):
    pass


class EscalationStateConflict(EscalationError):
    pass


def ack_minutes() -> dict[str, int]:
    """Per-tier acknowledgement windows. Values are placeholders pending clinical approval."""
    windows = dict(DEFAULT_ACK_MINUTES)
    for pair in os.getenv(ACK_ENV, "").split(","):
        if "=" not in pair:
            continue
        tier, value = (p.strip() for p in pair.split("=", 1))
        if tier in windows:
            try:
                windows[tier] = max(1, int(value))
            except ValueError:
                continue
    return windows


def _acknowledge_by(opened_at: str, severity: str) -> str:
    """Persist the deadline calculated from configuration at the time of opening."""
    opened = datetime.fromisoformat(opened_at)
    if opened.tzinfo is None:
        opened = opened.replace(tzinfo=timezone.utc)
    return (opened + timedelta(minutes=ack_minutes()[severity])).isoformat()


def _choice(value: Any, allowed, name: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise EscalationInvalidInput(f"{name} must be one of: {', '.join(sorted(allowed))}.")
    return value


def _ident(value: Any, name: str, required: bool = True) -> str | None:
    if value is None and not required:
        return None
    if not isinstance(value, str) or not _ID.match(value):
        raise EscalationInvalidInput(f"{name} must be an identifier of 1-128 letters, digits, '_', '.', ':' or '-'.")
    return value


SYNTHETIC_ESCALATION_DETAIL = (
    "This is a synthetic UAT record, not a real client. Safety escalations cannot be opened for it."
)


def _client(conn: db.Conn, org: str, client_id: str) -> dict[str, Any] | None:
    return conn.execute(
        "SELECT id, is_synthetic FROM client_records WHERE id = ? AND org_id = ? AND disposed_at IS NULL",
        (client_id, org),
    ).fetchone()


def _client_exists(conn: db.Conn, org: str, client_id: str) -> bool:
    return _client(conn, org, client_id) is not None


def _assessment_of_client(conn: db.Conn, org: str, client_id: str, assessment_id: str) -> bool:
    row = conn.execute(
        "SELECT id FROM assessments WHERE id = ? AND org_id = ? AND client_id = ? AND disposed_at IS NULL",
        (assessment_id, org, client_id),
    ).fetchone()
    return row is not None


def _roster() -> frozenset[str]:
    return frozenset(s.strip() for s in os.getenv(NOTIFY_ENV, "").split(",") if s.strip())


def _on_call_clinician(actor: str, roles: Any) -> bool:
    """A subject on the configured safety roster who also holds a clinical role (never admin alone)."""
    return actor in _roster() and bool(set(roles or ()) & CLINICAL_ROLES)


def _can_access(conn: db.Conn, actor: str, org: str, client_id: str, assessment_id: str | None,
                roles: Any = (), case_owner: str | None = None) -> bool:
    """Case-level access: owning clinician, the escalation's current owner, an on-call roster
    clinician, or the reviewer assigned to the linked active or signed-off review."""
    client = conn.execute(
        "SELECT owner_sub, disposed_at FROM client_records WHERE id = ? AND org_id = ?",
        (client_id, org),
    ).fetchone()
    if client is None or client["disposed_at"] is not None:
        return False
    if client["owner_sub"] == actor:
        return True
    if case_owner is not None and case_owner == actor:
        return True
    if _on_call_clinician(actor, roles):
        return True
    if assessment_id is None:
        return False
    assessment = conn.execute(
        "SELECT reviewer_sub, state, client_id, disposed_at FROM assessments WHERE id = ? AND org_id = ?",
        (assessment_id, org),
    ).fetchone()
    return bool(assessment is not None and assessment["client_id"] == client_id
        and assessment["disposed_at"] is None and assessment["reviewer_sub"] == actor
        and assessment["state"] in {"in_review", "signed_off"})


def _case_access(conn: db.Conn, actor: str, org: str, row: dict[str, Any], roles: Any) -> bool:
    return _can_access(conn, actor, org, row["client_id"], row["assessment_id"], roles, row.get("owner_sub"))


def _instant(value: str) -> datetime:
    stamp = datetime.fromisoformat(value)
    return stamp if stamp.tzinfo is not None else stamp.replace(tzinfo=timezone.utc)


def _resolution_evidence(conn: db.Conn, org: str, client_id: str, assessment_id: str,
                         opened_at: str) -> str | None:
    """Content hash of a signed-off assessment of this client signed off at or after opening, else None."""
    row = conn.execute(
        "SELECT state, signed_off_by, signed_off_at, content_hash FROM assessments "
        "WHERE id = ? AND org_id = ? AND client_id = ? AND disposed_at IS NULL",
        (assessment_id, org, client_id),
    ).fetchone()
    if row is None or row["state"] != "signed_off" or not row["signed_off_by"] or not row["signed_off_at"]:
        return None
    if not row["content_hash"] or _instant(row["signed_off_at"]) < _instant(opened_at):
        return None
    return row["content_hash"]


def _load(conn: db.Conn, org: str, escalation_id: str) -> dict[str, Any] | None:
    return conn.execute(
        "SELECT * FROM safety_escalations WHERE id = ? AND org_id = ?", (escalation_id, org)
    ).fetchone()


def _view(row: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    # Migration 008 backfills this field for existing rows. The fallback is defensive for
    # isolated callers using a pre-migration fixture; production schemas must be migrated.
    deadline_value = row.get("acknowledge_by")
    if deadline_value:
        deadline = datetime.fromisoformat(deadline_value)
    else:
        opened = datetime.fromisoformat(row["opened_at"])
        deadline = opened + timedelta(minutes=ack_minutes()[row["severity"]])
    out = {k: row[k] for k in (
        "id", "client_id", "assessment_id", "source", "severity", "status", "opened_by", "opened_at",
        "owner_sub", "acknowledged_at", "resolved_by", "resolved_at", "resolution_code", "documentation_ref",
    )}
    out["documentation_hash"] = row.get("documentation_hash")
    out["acknowledge_by"] = deadline.isoformat()
    out["overdue"] = row["status"] == "open" and now > deadline
    return out


def _finish(error: Exception | None, result: Any) -> Any:
    if error is not None:
        raise error
    return result


def open_escalation(actor: str, org: str, body: dict[str, Any], roles: Any = ()) -> dict[str, Any]:
    client_id = _ident(body.get("client_id"), "client_id")
    assessment_id = _ident(body.get("assessment_id"), "assessment_id", required=False)
    source = _choice(body.get("source"), SOURCES, "source")
    severity = _choice(body.get("severity"), SEVERITIES, "severity")
    if source in {"assessment_item", "safety_flag"} and assessment_id is None:
        raise EscalationInvalidInput("assessment_id is required when the source is an assessment item or safety flag.")
    result: dict[str, Any] | None = None
    escalation_id = str(uuid.uuid4())
    with db.transaction() as conn:
        target = _client(conn, org, client_id)
        if target is None:
            error, outcome = EscalationNotFound(client_id), "denied_or_missing"
        elif target["is_synthetic"]:
            error, outcome = EscalationStateConflict(SYNTHETIC_ESCALATION_DETAIL), "rejected_synthetic"
        elif assessment_id is not None and not _assessment_of_client(conn, org, client_id, assessment_id):
            error, outcome = EscalationNotFound(assessment_id), "denied_or_missing"
        elif not _can_access(conn, actor, org, client_id, assessment_id, roles):
            error, outcome = EscalationNotFound(client_id), "denied_or_missing"
        else:
            error, outcome = None, "ok"
            stamp = audit.now()
            deadline = _acknowledge_by(stamp, severity)
            conn.execute(
                "INSERT INTO safety_escalations (id, org_id, client_id, assessment_id, source, severity, status, "
                "opened_by, opened_at, acknowledge_by) VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?, ?)",
                (escalation_id, org, client_id, assessment_id, source, severity, actor, stamp, deadline),
            )
            result = _view(_load(conn, org, escalation_id))
            result["notified"] = notifications.enqueue(
                conn, org, "safety_escalation_opened", _recipients(conn, org, client_id, actor),
                {"priority": _priority(severity), "reference": escalation_id}, f"esc:{escalation_id}:opened")
        audit.append(conn, actor, f"safety_escalation.open.{severity}", "safety_escalation",
                     escalation_id if error is None else client_id, outcome, org=org)
    return _finish(error, result)


def acknowledge(actor: str, org: str, escalation_id: str, roles: Any = ()) -> dict[str, Any]:
    """First acknowledgement takes ownership; on an acknowledged escalation it is a handover.

    Handover is audited as safety_escalation.handover by the new owner; the sequence of
    acknowledge/handover events on the escalation is its full ownership history."""
    result: dict[str, Any] | None = None
    with db.transaction() as conn:
        row = _load(conn, org, escalation_id)
        action = "safety_escalation.acknowledge"
        if row is None or not _case_access(conn, actor, org, row, roles):
            error, outcome = EscalationNotFound(escalation_id), "denied_or_missing"
        elif row["status"] == "resolved":
            error, outcome = EscalationStateConflict("This escalation is resolved."), "rejected_state"
        elif row["status"] == "acknowledged" and row["owner_sub"] == actor:
            error, outcome = EscalationStateConflict("You already own this escalation."), "rejected_duplicate"
        else:
            error, outcome = None, "ok"
            stamp = audit.now()
            if row["status"] == "open":
                conn.execute(
                    "UPDATE safety_escalations SET status = 'acknowledged', owner_sub = ?, acknowledged_at = ? "
                    "WHERE id = ? AND org_id = ? AND status = 'open'",
                    (actor, stamp, escalation_id, org),
                )
            else:
                action = "safety_escalation.handover"
                conn.execute(
                    "UPDATE safety_escalations SET owner_sub = ? WHERE id = ? AND org_id = ? AND status = 'acknowledged'",
                    (actor, escalation_id, org),
                )
            result = _view(_load(conn, org, escalation_id))
        audit.append(conn, actor, action, "safety_escalation", escalation_id, outcome, org=org)
    return _finish(error, result)


def resolve(actor: str, org: str, escalation_id: str, body: dict[str, Any], roles: Any = ()) -> dict[str, Any]:
    code = _choice(body.get("resolution_code"), RESOLUTION_CODES, "resolution_code")
    doc_ref = _ident(body.get("documentation_ref"), "documentation_ref")
    result: dict[str, Any] | None = None
    evidence: str | None = None
    with db.transaction() as conn:
        row = _load(conn, org, escalation_id)
        if row is None or not _case_access(conn, actor, org, row, roles):
            error, outcome = EscalationNotFound(escalation_id), "denied_or_missing"
        elif row["status"] != "acknowledged":
            error = EscalationStateConflict("An escalation must be acknowledged (owned) before it is resolved.")
            outcome = "rejected_state"
        elif row["owner_sub"] != actor:
            error = EscalationStateConflict("Only the clinician who owns this escalation can resolve it; take it over first.")
            outcome = "rejected_not_owner"
        elif (evidence := _resolution_evidence(conn, org, row["client_id"], doc_ref, row["opened_at"])) is None:
            # D-SAFE-07: the documentation standard is a clinical-governance decision; do not relax here.
            error = EscalationInvalidInput(
                "documentation_ref must be an assessment of this client in this organisation that was signed off "
                "at or after this escalation was opened.")
            outcome = "rejected_documentation"
        else:
            error, outcome = None, "ok"
            conn.execute(
                "UPDATE safety_escalations SET status = 'resolved', resolved_by = ?, resolved_at = ?, "
                "resolution_code = ?, documentation_ref = ?, documentation_hash = ? "
                "WHERE id = ? AND org_id = ? AND status = 'acknowledged'",
                (actor, audit.now(), code, doc_ref, evidence, escalation_id, org),
            )
            result = _view(_load(conn, org, escalation_id))
        audit.append(conn, actor, f"safety_escalation.resolve.{code}", "safety_escalation", escalation_id,
                     outcome, org=org, content_hash=evidence if error is None else None)
    return _finish(error, result)


def get(actor: str, org: str, escalation_id: str, roles: Any = ()) -> dict[str, Any]:
    with db.transaction() as conn:
        row = _load(conn, org, escalation_id)
        visible = row is not None and _case_access(conn, actor, org, row, roles)
        error, outcome = (EscalationNotFound(escalation_id), "denied_or_missing") if not visible else (None, "ok")
        audit.append(conn, actor, "safety_escalation.read", "safety_escalation", escalation_id, outcome, org=org)
    return _finish(error, None if row is None else _view(row))


def unresolved(actor: str, org: str, roles: Any = ()) -> list[dict[str, Any]]:
    """Admins see the metadata-only organisation queue; clinicians see the cases they can access
    (see _can_access: includes on-call roster clinicians). Read and filter in one transaction."""
    now = datetime.now(timezone.utc)
    with db.transaction() as conn:
        rows = conn.execute(
            "SELECT * FROM safety_escalations WHERE org_id = ? AND status <> 'resolved' ORDER BY opened_at, id", (org,)
        ).fetchall()
        if "admin" not in set(roles or ()):
            rows = [row for row in rows if _case_access(conn, actor, org, row, roles)]
        audit.append(conn, actor, "safety_escalation.queue", "safety_escalation", None, "ok", org=org)
    views = [_view(r, now) for r in rows]
    rank = {s: i for i, s in enumerate(reversed(SEVERITIES))}
    return sorted(views, key=lambda v: (not v["overdue"], rank[v["severity"]], v["opened_at"]))


def for_client(actor: str, org: str, client_id: str) -> list[dict[str, Any]]:
    client_id = _ident(client_id, "client_id")
    with db.transaction() as conn:
        owner = conn.execute("SELECT owner_sub FROM client_records WHERE id = ? AND org_id = ? AND disposed_at IS NULL",
                             (client_id, org)).fetchone()
        if owner is None or owner["owner_sub"] != actor:
            error, outcome, rows = EscalationNotFound(client_id), "denied_or_missing", []
        else:
            error, outcome = None, "ok"
            rows = conn.execute(
                "SELECT * FROM safety_escalations WHERE org_id = ? AND client_id = ? ORDER BY opened_at, id",
                (org, client_id),
            ).fetchall()
        audit.append(conn, actor, "safety_escalation.client_history", "client", client_id, outcome, org=org)
    return _finish(error, [_view(r) for r in rows])


def queue_overdue_notifications(now: datetime | None = None) -> int:
    """For every organisation, queue one overdue notice per open (unacknowledged) overdue escalation."""
    now = now or datetime.now(timezone.utc)
    queued = 0
    with db.transaction() as conn:
        for row in conn.execute("SELECT * FROM safety_escalations WHERE status = 'open'").fetchall():
            if not _view(row, now)["overdue"]:
                continue
            queued += notifications.enqueue(
                conn, row["org_id"], "safety_escalation_overdue", _recipients(conn, row["org_id"], row["client_id"], None),
                {"priority": _priority(row["severity"]), "reference": row["id"]}, f"esc:{row['id']}:overdue")
    return queued
