"""Clinician registration, attestation reference validation (D-08) and clinical-access enforcement.

Synthetic data only. These tests cover what the platform records and enforces; they do not and
cannot verify anyone's registration with a real authority.
"""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)

CLIN, REV, ADMIN, CLIN_ADMIN = "clin-reg-1", "rev-reg-1", "admin-reg-1", "clin-admin-reg-1"
NEXT_YEAR = (date.today() + timedelta(days=365)).isoformat()
TODAY = date.today().isoformat()
REG = {"authority": "nz_psychologists_board", "registration_number": "SYN-00001", "scope_code": "clinical_psychologist",
       "expires_on": NEXT_YEAR}
ATTEST = {"source_url": "https://register.synthetic.test/entry/SYN-00001", "checked_on": TODAY}


@pytest.fixture
def enforced(monkeypatch):
    monkeypatch.setenv("STN_REQUIRE_VERIFIED_REGISTRATION", "true")
    monkeypatch.setenv("STN_REGISTER_HOSTS", "register.synthetic.test")  # explicit synthetic host


def submit(act, who=CLIN, role="clinician", body=REG):
    act(who, role)
    return client.post("/v1/me/clinician-registration", json=body)


def attest(act, reg_id, who=ADMIN, body=ATTEST, *roles):
    act(who, *(roles or ("admin",)))
    return client.post(f"/v1/admin/clinician-registrations/{reg_id}/attest", json=body)


def test_unverified_clinicians_have_no_clinical_access_when_enforced(backend, act, enforced):
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 403
    r = submit(act)
    assert r.status_code == 201 and r.json()["verified"] is False and r.json()["reason"] == "awaiting_attestation"
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 403  # a declaration grants nothing
    ok = attest(act, r.json()["registration"]["id"])
    assert ok.status_code == 201 and ok.json()["verified"] is True
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 201
    act(ADMIN, "admin")  # admin-only routes never needed a registration
    assert client.get("/v1/admin/clinician-registrations").status_code == 200


def test_reviewers_are_enforced_too_and_admin_role_is_not_clinical_authority(backend, act, enforced):
    act(REV, "reviewer")
    assert client.get("/v1/review-queue").status_code == 403
    reg_id = submit(act, REV, "reviewer").json()["registration"]["id"]
    attest(act, reg_id)
    act(REV, "reviewer")
    assert client.get("/v1/review-queue").status_code == 200
    act(CLIN_ADMIN, "clinician", "admin")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 403  # clinician route, unverified
    assert client.get("/v1/admin/clinician-registrations").status_code == 200  # admin route still works


def test_attestation_reference_validation(backend, act, enforced, monkeypatch):
    reg_id = submit(act).json()["registration"]["id"]
    assert attest(act, "no-such-registration").status_code == 404
    act("admin-other-org", "admin", org="org-synthetic-2")
    assert client.post(f"/v1/admin/clinician-registrations/{reg_id}/attest", json=ATTEST).status_code == 404
    assert attest(act, reg_id, body={**ATTEST, "source_url": "http://register.synthetic.test/x"}).status_code == 422
    assert attest(act, reg_id, body={**ATTEST, "source_url": "javascript:alert(1)"}).status_code == 422
    future = (date.today() + timedelta(days=1)).isoformat()
    stale = (date.today() - timedelta(days=31)).isoformat()
    assert attest(act, reg_id, body={**ATTEST, "checked_on": future}).status_code == 422
    assert attest(act, reg_id, body={**ATTEST, "checked_on": stale}).status_code == 422
    monkeypatch.setenv("STN_REGISTER_HOSTS", "register.approved.test")
    assert attest(act, reg_id).status_code == 422
    monkeypatch.setenv("STN_REGISTER_HOSTS", "register.synthetic.test")
    assert attest(act, reg_id, body={**ATTEST, "source_url": "https://evil.register.synthetic.test/x"}).status_code == 422
    assert attest(act, reg_id, body={**ATTEST, "source_url": "https://register.synthetic.test.evil.test/x"}).status_code == 422
    newer = submit(act, body={**REG, "registration_number": "SYN-00002"}).json()["registration"]["id"]
    assert attest(act, reg_id).status_code == 409  # superseded by a newer submission
    assert attest(act, newer).status_code == 201
    assert attest(act, newer).status_code == 409  # already attested


def test_self_attestation_is_refused(backend, act, enforced, raw):
    reg_id = submit(act, CLIN_ADMIN, "clinician").json()["registration"]["id"]
    r = attest(act, reg_id, CLIN_ADMIN, ATTEST, "clinician", "admin")
    assert r.status_code == 403
    with pytest.raises(Exception):  # and the schema refuses it even if the code did not
        raw("INSERT INTO attestations (id, org_id, kind, reference_type, reference_id, subject, source_url, checked_on, "
            "attested_by, attested_at) VALUES ('x', 'org-synthetic-1', 'registration_verified', 'clinician_registration', "
            "?, ?, 'https://r.test', ?, ?, ?)", (reg_id, CLIN_ADMIN, TODAY, CLIN_ADMIN, TODAY))


def test_revocation_and_expiry_remove_clinical_access(backend, act, enforced, raw):
    reg_id = submit(act).json()["registration"]["id"]
    att = attest(act, reg_id).json()["attestation"]["id"]
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 201
    act(ADMIN, "admin")
    assert client.post(f"/v1/admin/attestations/{att}/revoke").json()["verified"] is False
    assert client.post(f"/v1/admin/attestations/{att}/revoke").status_code == 409
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 403
    with pytest.raises(Exception):
        raw("UPDATE attestations SET revoked_at = NULL WHERE id = ?", (att,))
    with pytest.raises(Exception):
        raw("UPDATE clinician_registrations SET expires_on = '2099-01-01' WHERE id = ?", (reg_id,))


def test_submission_validation(backend, act):
    assert submit(act, body={**REG, "expires_on": "2020-01-01"}).status_code == 422
    assert submit(act, body={**REG, "authority": "Psychologists Board!"}).status_code == 422
    assert submit(act, body={**REG, "registration_number": "x" * 40}).status_code == 422
    act(ADMIN, "admin")
    assert client.post("/v1/me/clinician-registration", json=REG).status_code == 403
    act("client-subj-x", "client")
    assert client.post("/v1/me/clinician-registration", json=REG).status_code == 403


def test_enforcement_defaults_follow_the_environment(backend, act, monkeypatch):
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 201  # local default: off
    from app import clinician_registry, db
    monkeypatch.setenv(db.ENVIRONMENT_ENV, "production")
    assert clinician_registry.enforcement_required() is True
    monkeypatch.setenv("STN_REQUIRE_VERIFIED_REGISTRATION", "false")
    assert clinician_registry.enforcement_required() is False


@pytest.mark.parametrize("env", [{"STN_REQUIRE_VERIFIED_REGISTRATION": "true"}, {"STN_ENVIRONMENT": "production"},
                                 {"STN_ENVIRONMENT": "staging"}])
def test_missing_host_list_fails_closed_when_enforced_or_hosted(backend, act, monkeypatch, env):
    monkeypatch.delenv("STN_REGISTER_HOSTS", raising=False)
    reg_id = submit(act).json()["registration"]["id"]
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    if "STN_ENVIRONMENT" in env:  # hosted environments refuse SQLite; exercise the registry rule directly
        from app import clinician_registry
        with pytest.raises(clinician_registry.RegistryNotConfigured):
            clinician_registry.attest(ADMIN, "org-synthetic-1", reg_id, ATTEST)
        return
    r = attest(act, reg_id)
    assert r.status_code == 503 and "STN_REGISTER_HOSTS" in r.json()["detail"]
    monkeypatch.setenv("STN_REGISTER_HOSTS", " , ")  # blank entries count as empty
    assert attest(act, reg_id).status_code == 503
    monkeypatch.setenv("STN_REGISTER_HOSTS", "register.synthetic.test")
    assert attest(act, reg_id).status_code == 201  # exact approved host accepted


# --------------------------------------------------------------------------- re-verification and findings


def finding(act, reg_id, outcome="suspended", who=ADMIN, **extra):
    act(who, "admin")
    return client.post(f"/v1/admin/clinician-registrations/{reg_id}/findings",
                       json={**ATTEST, "outcome": outcome, **extra})


def test_attestation_due_for_reverification_stops_counting(backend, act, enforced, monkeypatch):
    monkeypatch.setenv("STN_REVERIFY_INTERVAL_DAYS", "1")
    reg_id = submit(act).json()["registration"]["id"]
    two_days_ago = (date.today() - timedelta(days=2)).isoformat()
    r = attest(act, reg_id, body={**ATTEST, "checked_on": two_days_ago})
    assert r.status_code == 201
    assert r.json()["verified"] is False and r.json()["status"] == "reverification_due"
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 403
    fresh = attest(act, reg_id)  # a stale attestation does not block a fresh check
    assert fresh.status_code == 201 and fresh.json()["status"] == "verified"
    assert attest(act, reg_id).status_code == 409  # but a current one still does
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 201


def test_reverification_interval_defaults_to_a_year(backend, monkeypatch):
    from app import clinician_registry
    monkeypatch.delenv("STN_REVERIFY_INTERVAL_DAYS", raising=False)
    assert clinician_registry.reverify_cutoff(date(2026, 12, 8)) == date(2025, 12, 8)
    monkeypatch.setenv("STN_REVERIFY_INTERVAL_DAYS", "not-a-number")
    assert clinician_registry.reverify_cutoff(date(2026, 12, 8)) == date(2025, 12, 8)


@pytest.mark.parametrize("outcome", ["suspended", "cancelled", "unable_to_verify"])
def test_adverse_finding_removes_clinical_access_until_reattested(backend, act, enforced, outcome):
    reg_id = submit(act).json()["registration"]["id"]
    assert attest(act, reg_id).json()["status"] == "verified"
    r = finding(act, reg_id, outcome)
    assert r.status_code == 201
    body = r.json()
    assert body["verified"] is False and body["status"] == outcome and body["attestation"] is None
    assert body["finding"]["outcome"] == outcome
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 403
    assert client.get("/v1/me/clinician-registration").json()["status"] == outcome
    again = attest(act, reg_id)  # e.g. a later check finds the registration reinstated
    assert again.status_code == 201 and again.json()["status"] == "verified"
    act(CLIN, "clinician")
    assert client.post("/v1/clients", json={"display_code": "SYN-R"}).status_code == 201


def test_finding_validation_and_self_recording(backend, act, enforced, raw):
    reg_id = submit(act).json()["registration"]["id"]
    assert finding(act, reg_id, "struck_off").status_code == 422
    assert finding(act, reg_id, source_url="https://elsewhere.test/x").status_code == 422
    assert finding(act, reg_id, checked_on=(date.today() + timedelta(days=1)).isoformat()).status_code == 422
    assert finding(act, "no-such-registration").status_code == 404
    act("admin-other-org", "admin", org="org-synthetic-2")
    assert client.post(f"/v1/admin/clinician-registrations/{reg_id}/findings",
                       json={**ATTEST, "outcome": "suspended"}).status_code == 404
    own = submit(act, CLIN_ADMIN, "clinician").json()["registration"]["id"]
    act(CLIN_ADMIN, "clinician", "admin")
    r = client.post(f"/v1/admin/clinician-registrations/{own}/findings", json={**ATTEST, "outcome": "suspended"})
    assert r.status_code == 403
    newer = submit(act, body={**REG, "registration_number": "SYN-00003"}).json()["registration"]["id"]
    assert finding(act, reg_id).status_code == 409  # superseded
    assert finding(act, newer).status_code == 201
    act(CLIN, "clinician")
    assert client.post("/v1/admin/clinician-registrations/x/findings", json={}).status_code == 403  # admin only
    with pytest.raises(Exception):
        raw("UPDATE registration_findings SET outcome = 'unable_to_verify' WHERE registration_id = ?", (newer,))
    with pytest.raises(Exception):
        raw("DELETE FROM registration_findings WHERE registration_id = ?", (newer,))
    with pytest.raises(Exception):  # the schema refuses a self-recorded finding too
        raw("INSERT INTO registration_findings (id, org_id, registration_id, subject, outcome, source_url, checked_on, "
            "recorded_by, recorded_at) VALUES ('f', 'org-synthetic-1', ?, ?, 'suspended', 'https://r.test', ?, ?, ?)",
            (own, CLIN_ADMIN, TODAY, CLIN_ADMIN, TODAY))


def test_registration_history_is_complete_and_admin_only(backend, act, enforced):
    first = submit(act).json()["registration"]["id"]
    attest(act, first)
    finding(act, first, "unable_to_verify")
    second = submit(act, body={**REG, "registration_number": "SYN-00004"}).json()["registration"]["id"]
    attest(act, second)
    act(ADMIN, "admin")
    h = client.get(f"/v1/admin/clinicians/{CLIN}/registration-history")
    assert h.status_code == 200
    body = h.json()
    assert [r["id"] for r in body["registrations"]] == [first, second]
    assert len(body["attestations"]) == 2 and body["attestations"][0]["revoked_at"] is not None
    assert [f["outcome"] for f in body["findings"]] == ["unable_to_verify"]
    assert body["current"]["status"] == "verified" and body["current"]["registration"]["id"] == second
    assert client.get("/v1/admin/clinicians/nobody-here/registration-history").status_code == 404
    act(CLIN, "clinician")
    assert client.get(f"/v1/admin/clinicians/{CLIN}/registration-history").status_code == 403


def test_status_labels_cover_the_lifecycle(backend, act, enforced):
    act(CLIN, "clinician")
    assert client.get("/v1/me/clinician-registration").json()["status"] == "pending_verification"
    reg_id = submit(act).json()["registration"]["id"]
    act(CLIN, "clinician")
    assert client.get("/v1/me/clinician-registration").json()["status"] == "pending_verification"
    assert attest(act, reg_id).json()["status"] == "verified"
