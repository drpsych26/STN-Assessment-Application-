"""HIPC Rule 3A metadata register. Synthetic records only; no legal exception is presumed."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)
OWNER, ADMIN, ADMIN2, OTHER = "rule3a-owner", "rule3a-admin", "rule3a-admin2", "rule3a-other"
TODAY = "2026-12-03"


@pytest.fixture(autouse=True)
def _open_review_pool(monkeypatch):
    monkeypatch.setenv("STN_REVIEW_ASSIGNMENT_REQUIRED", "false")


@pytest.fixture
def act(backend, monkeypatch):
    from app import auth, crypto, ratelimit
    import base64, secrets
    ratelimit.limiter().reset()
    monkeypatch.setenv("STN_DATA_KEY", base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())
    current = {"sub": "nobody", "roles": (), "mfa": True, "org": "org-synthetic-1"}
    monkeypatch.setitem(app.dependency_overrides, auth.require_identity, lambda: dict(current))

    def switch(sub, *roles, org="org-synthetic-1", mfa=True):
        current.update(sub=sub, roles=tuple(roles), org=org, mfa=mfa)
    yield switch
    app.dependency_overrides.pop(auth.require_identity, None)
    ratelimit.limiter().reset()


@pytest.fixture(params=["sqlite", "postgres"])
def backend(request, tmp_path, monkeypatch):
    import os
    from app import db
    import base64, secrets
    monkeypatch.setenv("STN_DATA_KEY", base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())
    if request.param == "sqlite":
        monkeypatch.delenv(db.URL_ENV, raising=False)
        monkeypatch.setenv(db.DB_ENV, str(tmp_path / "rule3a.sqlite3"))
        return "sqlite"
    url = os.getenv("STN_TEST_DATABASE_URL", "").strip()
    if not url:
        if os.getenv("STN_REQUIRE_PG_TESTS") == "1":
            pytest.fail("STN_REQUIRE_PG_TESTS=1 but STN_TEST_DATABASE_URL is not set.")
        pytest.skip("PostgreSQL tests need STN_TEST_DATABASE_URL.")
    import psycopg
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        conn.execute("CREATE SCHEMA public")
    db.reset_migration_cache()
    monkeypatch.delenv(db.DB_ENV, raising=False)
    monkeypatch.setenv(db.URL_ENV, url)
    return "postgres"


def _client(act):
    act(OWNER, "clinician")
    response = client.post("/v1/clients", json={"display_code": "SYN-R3A", "note": "synthetic only"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _payload(client_id):
    return {
        "client_id": client_id,
        "source_type": "referral",
        "source_agency": "Synthetic referral source",
        "collection_date": TODAY,
        "purpose": "Synthetic integration test",
        "intended_recipients": ["owning clinician", "privacy officer"],
        "collecting_agency_name": "Supportive Therapy Network Limited",
        "collecting_agency_address": "Synthetic address",
        "holding_agency_name": "Supportive Therapy Network Limited",
        "holding_agency_address": "Synthetic address",
        "law_authorised": False,
        "law_reference": None,
    }


def _create(act, cid):
    act(ADMIN, "admin")
    response = client.post("/v1/admin/rule3a/collections", json=_payload(cid))
    assert response.status_code == 201, response.text
    return response.json()


def test_rule3a_record_and_notice_workflow(backend, act):
    cid = _client(act)
    created = _create(act, cid)
    assert created["rule3a_applicable"] is True
    assert created["notice_action_required"] is True
    assert created["notice_recorded"] is False

    act(ADMIN, "admin")
    notice = client.post(f"/v1/admin/rule3a/collections/{created['id']}/notice",
                         json={"notice_date": TODAY, "method": "secure_portal",
                               "evidence_ref": "notice-record-001"})
    assert notice.status_code == 200, notice.text
    assert notice.json()["notice_recorded"] is True
    assert notice.json()["notice_action_required"] is False
    assert len(notice.json()["actions"]) == 1

    duplicate = client.post(f"/v1/admin/rule3a/collections/{created['id']}/notice",
                            json={"notice_date": TODAY, "method": "letter"})
    assert duplicate.status_code == 409


def test_exception_requires_different_second_person_and_never_auto_approves(backend, act):
    cid = _client(act)
    created = _create(act, cid)
    act(ADMIN, "admin")
    proposed = client.post(f"/v1/admin/rule3a/collections/{created['id']}/exception-proposals",
                           json={"exception_code": "not_reasonably_practicable",
                                 "rationale": "Synthetic rationale; privacy/legal review required.",
                                 "evidence_ref": "review-evidence-001"})
    assert proposed.status_code == 201, proposed.text
    proposal_id = proposed.json()["actions"][-1]["id"]
    assert proposed.json()["notice_action_required"] is True
    self_decision = client.post(
        f"/v1/admin/rule3a/collections/{created['id']}/exception-proposals/{proposal_id}/decision",
        json={"decision": "approved", "rationale": "same person must be blocked"})
    assert self_decision.status_code == 409

    act(ADMIN2, "admin")
    decision = client.post(
        f"/v1/admin/rule3a/collections/{created['id']}/exception-proposals/{proposal_id}/decision",
        json={"decision": "approved", "rationale": "Second-person decision recorded; external legal review remains required.",
              "evidence_ref": "decision-evidence-001"})
    assert decision.status_code == 200, decision.text
    assert decision.json()["exception_approved"] is True
    assert decision.json()["notice_action_required"] is False


def test_rejected_exception_leaves_notice_required_and_org_scoped(backend, act):
    cid = _client(act)
    created = _create(act, cid)
    act(ADMIN, "admin")
    proposal = client.post(f"/v1/admin/rule3a/collections/{created['id']}/exception-proposals",
                           json={"exception_code": "not_reasonably_practicable",
                                 "rationale": "Synthetic proposed ground"})
    proposal_id = proposal.json()["actions"][-1]["id"]
    act(ADMIN2, "admin")
    rejected = client.post(
        f"/v1/admin/rule3a/collections/{created['id']}/exception-proposals/{proposal_id}/decision",
        json={"decision": "rejected", "rationale": "No approval recorded"})
    assert rejected.status_code == 200
    assert rejected.json()["notice_action_required"] is True

    act(OTHER, "admin", org="org-synthetic-2")
    assert client.get("/v1/admin/rule3a/collections").json() == []
    assert client.get(f"/v1/admin/rule3a/collections?client_id={cid}").json() == []


def test_record_validation_and_append_only_actions(backend, act):
    cid = _client(act)
    act(ADMIN, "admin")
    bad = _payload(cid)
    bad["unexpected_clinical_payload"] = {"diagnosis": "not allowed"}
    assert client.post("/v1/admin/rule3a/collections", json=bad).status_code == 422
    bad = _payload(cid)
    bad["law_authorised"] = True
    assert client.post("/v1/admin/rule3a/collections", json=bad).status_code == 422
    created = _create(act, cid)
    from app import db
    with db.transaction() as conn:
        with pytest.raises(Exception, match="append-only"):
            conn.execute("UPDATE rule3a_collection_records SET purpose = ? WHERE id = ?",
                         ("tamper", created["id"]))
