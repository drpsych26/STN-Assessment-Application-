"""Regression tests for PR #99 review findings: on-call roster case access, handover audit,
contemporaneous resolution documentation, case-owner access and single-transaction queue.

Synthetic data only. Adapted from the review repro (on-call clinician notified but locked out;
stale signed-off documentation accepted).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import safety_escalations as svc
from app.main import app

client = TestClient(app, raise_server_exceptions=False)

OWNER, ONCALL, OTHER, REV, ADMIN = "clin-own-ax", "clin-oncall-ax", "clin-other-ax", "rev-ax", "admin-ax"
ORG = "org-synthetic-1"  # tests/conftest.py ORG
PAYLOAD = {"items": {"synthetic_item_1": "synthetic answer"}}


@pytest.fixture
def roster(monkeypatch):
    monkeypatch.setenv("STN_SAFETY_NOTIFY_SUBJECTS", f"{ONCALL},{ADMIN}")


def new_client(act, code: str = "SYN-AX") -> str:
    act(OWNER, "clinician")
    r = client.post("/v1/clients", json={"display_code": code})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def new_assessment(act, cid: str) -> str:
    act(OWNER, "clinician")
    r = client.post("/v1/assessments", json={"client_id": cid, "form_id": "whole_person_initial",
                                             "form_version": "v2.6", "payload": PAYLOAD})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def signed_off(act, cid: str) -> tuple[str, str]:
    aid = new_assessment(act, cid)
    assert client.post(f"/v1/assessments/{aid}/submit", json={"safety_flags": []}).status_code == 200
    act(REV, "reviewer")
    started = client.post(f"/v1/assessments/{aid}/start-review")
    assert started.status_code == 200, started.text
    digest = started.json()["content_hash"]
    assert client.post(f"/v1/assessments/{aid}/sign-off", json={"content_hash": digest}).status_code == 200
    return aid, digest


def open_emergency(cid: str, source: str = "client_contact"):
    return client.post("/v1/safety-escalations",
                       json={"client_id": cid, "source": source, "severity": "immediate_emergency"})


def audit_for(raw, record_id: str) -> list[tuple]:
    return raw("SELECT action, outcome, actor_sub, content_hash FROM audit_events WHERE record_id = ? ORDER BY id",
               (record_id,))


def test_on_call_roster_clinician_can_see_take_and_resolve_when_owner_is_off_shift(
        backend, act, roster, raw, open_review_pool):
    cid = new_client(act)
    r = open_emergency(cid)
    assert r.status_code == 201, r.text
    eid = r.json()["id"]

    act(ONCALL, "clinician")  # owner off shift; the notified on-call clinician must be able to act
    assert [e["id"] for e in client.get("/v1/safety-escalations").json()] == [eid]
    assert client.get(f"/v1/safety-escalations/{eid}").status_code == 200
    acked = client.post(f"/v1/safety-escalations/{eid}/acknowledge")
    assert acked.status_code == 200, acked.text
    assert acked.json()["owner_sub"] == ONCALL and acked.json()["status"] == "acknowledged"
    second = open_emergency(cid, source="third_party_report")  # roster clinician opens without owning the client
    assert second.status_code == 201, second.text

    aid, digest = signed_off(act, cid)  # contemporaneous documentation, signed off after opening
    act(ONCALL, "clinician")
    done = client.post(f"/v1/safety-escalations/{eid}/resolve",
                       json={"resolution_code": "emergency_services_contacted", "documentation_ref": aid})
    assert done.status_code == 200, done.text
    assert done.json()["resolved_by"] == ONCALL and done.json()["documentation_hash"] == digest


def test_roster_reviewer_counts_as_clinical(backend, act, monkeypatch):
    monkeypatch.setenv("STN_SAFETY_NOTIFY_SUBJECTS", REV)
    cid = new_client(act)
    eid = open_emergency(cid).json()["id"]
    act(REV, "reviewer")
    assert client.get(f"/v1/safety-escalations/{eid}").status_code == 200
    assert client.post(f"/v1/safety-escalations/{eid}/acknowledge").status_code == 200


def test_handover_between_owner_and_on_call_is_audited(backend, act, roster, raw):
    cid = new_client(act)
    eid = open_emergency(cid).json()["id"]
    assert client.post(f"/v1/safety-escalations/{eid}/acknowledge").json()["owner_sub"] == OWNER
    act(ONCALL, "clinician")
    r = client.post(f"/v1/safety-escalations/{eid}/acknowledge")  # take over
    assert r.status_code == 200 and r.json()["owner_sub"] == ONCALL
    act(OWNER, "clinician")
    r = client.post(f"/v1/safety-escalations/{eid}/acknowledge")  # hand back
    assert r.status_code == 200 and r.json()["owner_sub"] == OWNER
    ownership = [(a, actor) for a, outcome, actor, _ in audit_for(raw, eid)
                 if outcome == "ok" and a in {"safety_escalation.acknowledge", "safety_escalation.handover"}]
    assert ownership == [("safety_escalation.acknowledge", OWNER), ("safety_escalation.handover", ONCALL),
                         ("safety_escalation.handover", OWNER)]


def test_non_owner_with_access_must_take_over_before_resolving(backend, act, roster, raw, open_review_pool):
    cid = new_client(act)
    eid = open_emergency(cid).json()["id"]
    client.post(f"/v1/safety-escalations/{eid}/acknowledge")
    aid, _ = signed_off(act, cid)
    act(ONCALL, "clinician")
    r = client.post(f"/v1/safety-escalations/{eid}/resolve",
                    json={"resolution_code": "referred_crisis_team", "documentation_ref": aid})
    assert r.status_code == 409
    assert ("safety_escalation.resolve.referred_crisis_team", "rejected_not_owner") in \
        [(a, o) for a, o, _, _ in audit_for(raw, eid)]


def test_access_is_not_opened_to_all_clinicians_or_to_admins(backend, act, roster):
    cid = new_client(act)
    eid = open_emergency(cid).json()["id"]
    act(OTHER, "clinician")  # clinician not on the roster
    assert client.get("/v1/safety-escalations").json() == []
    assert client.get(f"/v1/safety-escalations/{eid}").status_code == 404
    assert client.post(f"/v1/safety-escalations/{eid}/acknowledge").status_code == 404
    assert open_emergency(cid).status_code == 404
    act(ADMIN, "admin")  # on the roster but without a clinical role: queue metadata only, no action
    assert client.post(f"/v1/safety-escalations/{eid}/acknowledge").status_code == 403
    assert client.get(f"/v1/safety-escalations/{eid}").status_code == 403
    assert svc.get(ONCALL, ORG, eid, ("clinician",))["id"] == eid  # control: same call, clinical role
    with pytest.raises(svc.EscalationNotFound):  # service layer refuses too, not only the route
        svc.acknowledge(ADMIN, ORG, eid, ("admin",))
    with pytest.raises(svc.EscalationNotFound):
        svc.open_escalation(ADMIN, ORG, {"client_id": cid, "source": "client_contact",
                                         "severity": "immediate_emergency"}, ("admin",))
    with pytest.raises(svc.EscalationNotFound):  # a roster subject from another organisation
        svc.get(ONCALL, "org-synthetic-2", eid, ("clinician",))


def test_signed_off_documentation_predating_the_escalation_is_rejected(backend, act, raw, open_review_pool):
    cid = new_client(act)
    stale, _ = signed_off(act, cid)  # signed off before the concern was raised
    act(OWNER, "clinician")
    eid = open_emergency(cid).json()["id"]
    client.post(f"/v1/safety-escalations/{eid}/acknowledge")
    r = client.post(f"/v1/safety-escalations/{eid}/resolve",
                    json={"resolution_code": "no_current_risk_documented", "documentation_ref": stale})
    assert r.status_code == 422, r.text
    assert client.get(f"/v1/safety-escalations/{eid}").json()["status"] == "acknowledged"

    fresh, digest = signed_off(act, cid)
    act(OWNER, "clinician")
    r = client.post(f"/v1/safety-escalations/{eid}/resolve",
                    json={"resolution_code": "no_current_risk_documented", "documentation_ref": fresh})
    assert r.status_code == 200, r.text
    assert r.json()["documentation_ref"] == fresh and r.json()["documentation_hash"] == digest
    events = audit_for(raw, eid)
    assert ("safety_escalation.resolve.no_current_risk_documented", "rejected_documentation") in \
        [(a, o) for a, o, _, _ in events]
    assert [h for a, o, _, h in events if o == "ok" and a.startswith("safety_escalation.resolve.")] == [digest]


def test_unsigned_documentation_still_cannot_close_a_case(backend, act):
    """D-SAFE-07 is open: the independent sign-off requirement is unchanged by this fix."""
    cid = new_client(act)
    eid = open_emergency(cid).json()["id"]
    client.post(f"/v1/safety-escalations/{eid}/acknowledge")
    aid = new_assessment(act, cid)
    r = client.post(f"/v1/safety-escalations/{eid}/resolve",
                    json={"resolution_code": "emergency_services_contacted", "documentation_ref": aid})
    assert r.status_code == 422


def test_case_owner_keeps_access_after_review_is_reassigned(backend, act, raw, open_review_pool):
    cid = new_client(act)
    aid = new_assessment(act, cid)
    assert client.post(f"/v1/assessments/{aid}/submit", json={"safety_flags": []}).status_code == 200
    act(REV, "reviewer")
    assert client.post(f"/v1/assessments/{aid}/start-review").status_code == 200
    r = client.post("/v1/safety-escalations", json={"client_id": cid, "assessment_id": aid,
                                                    "source": "assessment_item", "severity": "urgent_assessment"})
    assert r.status_code == 201, r.text
    eid = r.json()["id"]
    assert client.post(f"/v1/safety-escalations/{eid}/acknowledge").json()["owner_sub"] == REV
    # The review leaves REV (returned for changes): REV no longer holds the review, but owns the case.
    assert client.post(f"/v1/assessments/{aid}/return", json={"reason": "synthetic reason"}).status_code == 200
    assert client.get(f"/v1/safety-escalations/{eid}").status_code == 200
    assert [e["id"] for e in client.get("/v1/safety-escalations").json()] == [eid]
