"""Synthetic UAT client records (PR #108 review findings 1 and 2). Synthetic data only.

Regression tests adapted from the review reproductions: they assert that
- a synthetic record cannot be overwritten through the generic update route (finding 1);
- the synthetic marker is a server-controlled column, cannot be forged through the generic
  routes, cannot be changed in the database, and is honoured downstream: portal invitations
  and safety escalations are refused, and the retention list labels it (finding 2).
Both SQLite and PostgreSQL run through the shared `backend` fixture.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import governance
from app.main import app

client = TestClient(app, raise_server_exceptions=False)

OWNER, ADMIN = "clin-synth", "admin-synth"
SYNTH = {"record_type": "synthetic_uat_client", "synthetic_case_id": "SYNTH-UAT-001",
         "data_classification": "synthetic", "purpose": "private_uat"}
REAL_IDENTIFIERS = {"full_name": "Real Person", "nhi": "ZAC5361", "dob": "1990-01-01"}


@pytest.fixture
def uat_enabled(monkeypatch):
    monkeypatch.delenv("STN_ENVIRONMENT", raising=False)
    monkeypatch.setenv("STN_SYNTHETIC_UAT_ENABLED", "true")


def synthetic_record(act) -> str:
    act(OWNER, "clinician")
    response = client.post("/v1/clients/synthetic-uat", json=SYNTH)
    assert response.status_code == 201, response.text
    assert response.json()["is_synthetic"] is True
    return response.json()["id"]


def real_record(act) -> str:
    act(OWNER, "clinician")
    response = client.post("/v1/clients", json={"display_code": "SYN-REAL"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


# --------------------------------------------------------------------------- finding 1


def test_put_cannot_overwrite_synthetic_record_with_real_identifiers(backend, act, uat_enabled):
    rid = synthetic_record(act)
    with_marker = client.put(f"/v1/clients/{rid}", json={**SYNTH, **REAL_IDENTIFIERS})
    assert with_marker.status_code == 422
    without_marker = client.put(f"/v1/clients/{rid}", json=REAL_IDENTIFIERS)
    assert without_marker.status_code == 409
    assert "Synthetic UAT records cannot be updated" in without_marker.json()["detail"]
    read = client.get(f"/v1/clients/{rid}").json()
    assert read["payload"] == SYNTH and read["is_synthetic"] is True


def test_rejected_synthetic_update_is_audited(backend, act, uat_enabled):
    rid = synthetic_record(act)
    client.put(f"/v1/clients/{rid}", json=REAL_IDENTIFIERS)
    act(ADMIN, "admin")
    rows = [(e["action"], e["outcome"]) for e in client.get("/v1/audit?limit=500").json() if e["record_id"] == rid]
    assert ("create.synthetic", "ok") in rows and ("update", "rejected_synthetic") in rows


def test_real_records_still_update_and_read_as_not_synthetic(backend, act, uat_enabled):
    rid = real_record(act)
    assert client.put(f"/v1/clients/{rid}", json={"note": "changed"}).status_code == 200
    read = client.get(f"/v1/clients/{rid}").json()
    assert read["payload"] == {"note": "changed"} and read["is_synthetic"] is False


# --------------------------------------------------------------------------- finding 2


@pytest.mark.parametrize("uat_flag", ["true", ""])
def test_generic_routes_reject_forged_synthetic_marker(backend, act, monkeypatch, uat_flag):
    # The check is independent of the synthetic UAT gate: the generic routes never accept the marker.
    monkeypatch.delenv("STN_ENVIRONMENT", raising=False)
    monkeypatch.setenv("STN_SYNTHETIC_UAT_ENABLED", uat_flag)
    act(OWNER, "clinician")
    assert client.post("/v1/clients", json=SYNTH).status_code == 422
    forged = [
        {"data_classification": "synthetic"},
        {"data_classification": " Synthetic "},
        {"record_type": "synthetic_uat_client"},
        {"synthetic_case_id": "SYNTH-UAT-002"},
        {"is_synthetic": True},
        {"note": "x", "nested": {"meta": [{"data_classification": "synthetic"}]}},
    ]
    for payload in forged:
        assert client.post("/v1/clients", json=payload).status_code == 422, payload
    rid = real_record(act)
    for payload in forged:
        assert client.put(f"/v1/clients/{rid}", json=payload).status_code == 422, payload
    assert client.get(f"/v1/clients/{rid}").json()["is_synthetic"] is False


def test_synthetic_marker_is_a_server_column(backend, act, raw, uat_enabled):
    synthetic = synthetic_record(act)
    real = real_record(act)
    flags = dict(raw("SELECT id, is_synthetic FROM client_records"))
    assert flags == {synthetic: 1, real: 0}


def test_synthetic_marker_cannot_be_changed_in_the_database(backend, act, raw, uat_enabled):
    synthetic = synthetic_record(act)
    real = real_record(act)
    with pytest.raises(Exception, match="synthetic marker"):
        raw("UPDATE client_records SET is_synthetic = 0 WHERE id = ?", (synthetic,))
    with pytest.raises(Exception, match="synthetic marker"):
        raw("UPDATE client_records SET is_synthetic = 1 WHERE id = ?", (real,))
    with pytest.raises(Exception):
        raw("UPDATE client_records SET is_synthetic = 2 WHERE id = ?", (real,))


def test_portal_invitation_refused_for_synthetic_record(backend, act, uat_enabled):
    rid = synthetic_record(act)
    response = client.post(f"/v1/clients/{rid}/client-account/invitation")
    assert response.status_code == 409
    assert "Synthetic UAT records cannot be invited" in response.json()["detail"]
    assert "invitation_code" not in response.json()


def test_safety_escalation_refused_for_synthetic_record(backend, act, uat_enabled):
    rid = synthetic_record(act)
    response = client.post("/v1/safety-escalations",
                           json={"client_id": rid, "source": "clinician_report", "severity": "urgent_assessment"})
    assert response.status_code == 409
    assert "synthetic UAT record" in response.json()["detail"]
    real = real_record(act)
    ok = client.post("/v1/safety-escalations",
                     json={"client_id": real, "source": "clinician_report", "severity": "urgent_assessment"})
    assert ok.status_code == 201, ok.text


def test_retention_due_list_labels_synthetic_records(backend, act, monkeypatch, uat_enabled):
    synthetic = synthetic_record(act)
    real = real_record(act)
    monkeypatch.setenv(governance.RETENTION_ENV, "365")
    monkeypatch.setattr(governance, "_now", lambda: datetime.now(timezone.utc) + timedelta(days=400))
    act(ADMIN, "admin")
    due = {d["client_id"]: d["is_synthetic"] for d in client.get("/v1/admin/retention/due").json()}
    assert due == {synthetic: True, real: False}


# ------------------------------------------------- Flutter synthetic intake path (#107 -> #108 route)


def test_synthetic_intake_flow_uses_server_flagged_record(backend, act, uat_enabled):
    """The Flutter synthetic intake creates its client through the synthetic-UAT route, so the
    record carries the server-controlled synthetic flag; drafting and revising an assessment
    against it must still work."""
    rid = synthetic_record(act)
    created = client.post(
        "/v1/assessments",
        json={"client_id": rid, "form_id": "whole_person_initial", "form_version": "v2.6",
              "payload": {"source": "synthetic-flutter-intake", "responses": {}}},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    updated = client.put(
        f"/v1/assessments/{body['id']}",
        json={"revision": body["revision"],
              "payload": {"source": "synthetic-flutter-intake", "responses": {"q1": 1}}},
    )
    assert updated.status_code == 200, updated.text
    assert client.get(f"/v1/clients/{rid}").json()["is_synthetic"] is True


def test_generic_route_does_not_flag_synth_display_code_as_synthetic(backend, act, uat_enabled):
    """Why the intake must not use POST /v1/clients: a SYNTH- display code there is stored as an
    ordinary (non-synthetic) record."""
    act(OWNER, "clinician")
    rid = client.post("/v1/clients", json={"display_code": "SYNTH-TEST-001"}).json()["id"]
    assert client.get(f"/v1/clients/{rid}").json()["is_synthetic"] is False
