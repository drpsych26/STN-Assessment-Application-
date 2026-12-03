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
                           json={"exception_code": "previously_made_aware",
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
                           json={"exception_code": "previously_made_aware",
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
            conn.execute("UPDATE rule3a_collection_records SET holding_agency_name = ? WHERE id = ?",
                         ("tamper", created["id"]))


# --------------------------------------------------------------------------- review regressions

from datetime import date, datetime, timedelta  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402


def _nz_today() -> date:
    return datetime.now(ZoneInfo("Pacific/Auckland")).date()


def _propose(cid_record, rationale="Synthetic proposed ground"):
    act_response = client.post(f"/v1/admin/rule3a/collections/{cid_record}/exception-proposals",
                               json={"exception_code": "previously_made_aware", "rationale": rationale})
    assert act_response.status_code == 201, act_response.text
    return act_response.json()["actions"][-1]["id"]


def _concurrently(calls):
    """Run the callables at the same instant on separate threads; return (results, errors)."""
    import threading
    barrier = threading.Barrier(len(calls))
    results, errors = [], []
    lock = threading.Lock()

    def run(fn):
        barrier.wait()
        try:
            value = fn()
        except Exception as exc:  # noqa: BLE001 - collected for assertions
            with lock:
                errors.append(exc)
        else:
            with lock:
                results.append(value)

    threads = [threading.Thread(target=run, args=(fn,)) for fn in calls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    return results, errors


def test_concurrent_notices_record_exactly_one(backend, act):
    """Finding 1: SELECT-then-INSERT under READ COMMITTED allowed duplicate notices."""
    from app import indirect_collection as rule3a
    from app.assessments import TransitionNotAllowed
    from app import db
    cid = _client(act)
    for _ in range(5):
        record = _create(act, cid)
        calls = [lambda: rule3a.record_notice(ADMIN, "org-synthetic-1", record["id"], TODAY, "letter")
                 for _ in range(4)]
        results, errors = _concurrently(calls)
        assert len(results) == 1, errors
        assert len(errors) == 3 and all(isinstance(e, TransitionNotAllowed) for e in errors), errors
        with db.transaction() as conn:
            rows = conn.execute("SELECT id FROM rule3a_collection_actions WHERE collection_id = ? "
                                "AND action_type = 'notice_sent'", (record["id"],)).fetchall()
        assert len(rows) == 1


def test_concurrent_approve_and_reject_record_one_decision(backend, act):
    """Finding 1: two second-person deciders raced to approve and reject one proposal."""
    from app import indirect_collection as rule3a
    from app.assessments import TransitionNotAllowed
    from app import db
    cid = _client(act)
    for _ in range(5):
        record = _create(act, cid)
        act(ADMIN, "admin")
        proposal_id = _propose(record["id"])
        calls = [
            lambda: rule3a.decide_exception(ADMIN2, "org-synthetic-1", record["id"], proposal_id, "approved", "ok"),
            lambda: rule3a.decide_exception("rule3a-admin3", "org-synthetic-1", record["id"], proposal_id,
                                            "rejected", "no"),
        ]
        results, errors = _concurrently(calls)
        assert len(results) == 1 and len(errors) == 1, errors
        assert isinstance(errors[0], TransitionNotAllowed)
        with db.transaction() as conn:
            rows = conn.execute("SELECT decision FROM rule3a_collection_actions WHERE related_action_id = ? "
                                "AND action_type = 'exception_decided'", (proposal_id,)).fetchall()
        assert len(rows) == 1


def test_database_rejects_duplicate_notice_and_decision(backend, act, raw):
    """Finding 1: partial unique indexes back up the workflow checks."""
    cid = _client(act)
    record = _create(act, cid)
    act(ADMIN, "admin")
    assert client.post(f"/v1/admin/rule3a/collections/{record['id']}/notice",
                       json={"notice_date": TODAY, "method": "letter"}).status_code == 200
    with pytest.raises(Exception, match="(?i)unique"):
        raw("INSERT INTO rule3a_collection_actions (id, org_id, collection_id, action_type, action_date, method, "
            "created_by, created_at) VALUES ('dup-notice', 'org-synthetic-1', ?, 'notice_sent', ?, 'letter', 'x', 'x')",
            (record["id"], TODAY))
    other = _create(act, cid)
    proposal_id = _propose(other["id"])
    act(ADMIN2, "admin")
    assert client.post(f"/v1/admin/rule3a/collections/{other['id']}/exception-proposals/{proposal_id}/decision",
                       json={"decision": "rejected", "rationale": "no"}).status_code == 200
    with pytest.raises(Exception, match="(?i)unique"):
        raw("INSERT INTO rule3a_collection_actions (id, org_id, collection_id, action_type, related_action_id, "
            "decision, created_by, created_at) VALUES ('dup-dec', 'org-synthetic-1', ?, 'exception_decided', ?, "
            "'approved', 'x', 'x')", (other["id"], proposal_id))


def test_unique_violation_maps_to_conflict(backend, act, monkeypatch):
    """Finding 1: if the database index fires, the API answers 409, not 500."""
    from app import indirect_collection as rule3a
    cid = _client(act)
    record = _create(act, cid)
    act(ADMIN, "admin")
    assert client.post(f"/v1/admin/rule3a/collections/{record['id']}/notice",
                       json={"notice_date": TODAY, "method": "letter"}).status_code == 200
    # Simulate losing the race after the in-transaction check: hide existing actions from the check.
    monkeypatch.setattr(rule3a, "_actions", lambda conn, collection_id, org: [])
    response = client.post(f"/v1/admin/rule3a/collections/{record['id']}/notice",
                           json={"notice_date": TODAY, "method": "phone"})
    assert response.status_code == 409, response.text


def test_future_dates_rejected_in_new_zealand_time(backend, act):
    """Finding 2: a 2099 notice date marked the record compliant."""
    cid = _client(act)
    act(ADMIN, "admin")
    tomorrow = (_nz_today() + timedelta(days=1)).isoformat()
    future = _payload(cid)
    future["collection_date"] = tomorrow
    assert client.post("/v1/admin/rule3a/collections", json=future).status_code == 422
    future["collection_date"] = "2099-01-01"
    assert client.post("/v1/admin/rule3a/collections", json=future).status_code == 422
    today_nz = _payload(cid)
    today_nz["collection_date"] = _nz_today().isoformat()
    assert client.post("/v1/admin/rule3a/collections", json=today_nz).status_code == 201
    record = _create(act, cid)
    for bad in ("2099-01-01", tomorrow):
        response = client.post(f"/v1/admin/rule3a/collections/{record['id']}/notice",
                               json={"notice_date": bad, "method": "letter"})
        assert response.status_code == 422, response.text
    listed = next(r for r in client.get("/v1/admin/rule3a/collections").json() if r["id"] == record["id"])
    assert listed["notice_recorded"] is False and listed["notice_action_required"] is True


def test_days_since_collection_and_configurable_overdue(backend, act, monkeypatch):
    """Finding 2: elapsed days are reported; 'overdue' is null until a threshold is configured."""
    from app import indirect_collection as rule3a
    monkeypatch.delenv(rule3a.NOTICE_OVERDUE_ENV, raising=False)
    cid = _client(act)
    act(ADMIN, "admin")
    payload = _payload(cid)
    payload["collection_date"] = (_nz_today() - timedelta(days=30)).isoformat()
    record = client.post("/v1/admin/rule3a/collections", json=payload).json()
    assert record["days_since_collection"] == 30
    assert record["notice_overdue"] is None
    monkeypatch.setenv(rule3a.NOTICE_OVERDUE_ENV, "not-a-number")
    assert client.get("/v1/admin/rule3a/collections").json()[0]["notice_overdue"] is None
    monkeypatch.setenv(rule3a.NOTICE_OVERDUE_ENV, "45")
    assert client.get("/v1/admin/rule3a/collections").json()[0]["notice_overdue"] is False
    monkeypatch.setenv(rule3a.NOTICE_OVERDUE_ENV, "10")
    assert client.get("/v1/admin/rule3a/collections").json()[0]["notice_overdue"] is True
    noticed = client.post(f"/v1/admin/rule3a/collections/{record['id']}/notice",
                          json={"notice_date": _nz_today().isoformat(), "method": "letter"})
    assert noticed.status_code == 200 and noticed.json()["notice_overdue"] is False


def test_free_text_is_encrypted_at_rest(backend, act, raw):
    """Finding 3: source agency, purpose and rationale were stored in plaintext."""
    cid = _client(act)
    record = _create(act, cid)
    assert record["source_agency"] == "Synthetic referral source"
    assert record["purpose"] == "Synthetic integration test"
    act(ADMIN, "admin")
    _propose(record["id"], rationale="Synthetic secret rationale text")
    blobs = [bytes(v) if isinstance(v, (bytes, memoryview)) else str(v).encode()
             for table in ("rule3a_collection_records", "rule3a_collection_actions")
             for row in raw(f"SELECT * FROM {table}") for v in row if v is not None]
    joined = b"\x00".join(blobs)
    for secret in (b"Synthetic referral source", b"Synthetic integration test", b"Synthetic secret rationale"):
        assert secret not in joined
    listed = client.get("/v1/admin/rule3a/collections").json()[0]
    assert listed["source_agency"] == "Synthetic referral source"
    assert listed["actions"][0]["rationale"] == "Synthetic secret rationale text"


def test_client_disposal_clears_rule3a_free_text_and_blocks_new_actions(backend, act, raw, monkeypatch):
    """Finding 3: governance disposal ignored the Rule 3A register."""
    from datetime import timezone
    from app import governance
    cid = _client(act)
    record = _create(act, cid)
    act(ADMIN, "admin")
    proposal_id = _propose(record["id"], rationale="Synthetic rationale to dispose")
    other = _create(act, cid)
    monkeypatch.setenv(governance.RETENTION_ENV, "365")
    monkeypatch.setattr(governance, "_now", lambda: datetime.now(timezone.utc) + timedelta(days=400))
    act(ADMIN, "admin")
    disposal = client.post("/v1/admin/disposals", json={"client_id": cid, "reason_code": "retention_elapsed"})
    assert disposal.status_code == 201, disposal.text
    act(ADMIN2, "admin")
    approved = client.post(f"/v1/admin/disposals/{disposal.json()['id']}/approve")
    assert approved.status_code == 200, approved.text

    for row in raw("SELECT detail_ciphertext, disposed_at FROM rule3a_collection_records WHERE client_id = ?", (cid,)):
        assert bytes(row[0]) == b"" and row[1]
    rows = raw("SELECT rationale_ciphertext, disposed_at FROM rule3a_collection_actions WHERE collection_id = ?",
               (record["id"],))
    assert rows and all(bytes(r[0]) == b"" and r[1] for r in rows)

    listed = {r["id"]: r for r in client.get("/v1/admin/rule3a/collections").json()}
    assert listed[record["id"]]["disposed"] is True
    assert listed[record["id"]]["source_agency"] is None and listed[record["id"]]["purpose"] is None
    assert listed[record["id"]]["actions"][0]["rationale"] is None

    act(ADMIN, "admin")
    assert client.post(f"/v1/admin/rule3a/collections/{other['id']}/notice",
                       json={"notice_date": TODAY, "method": "letter"}).status_code == 410
    assert client.post(f"/v1/admin/rule3a/collections/{other['id']}/exception-proposals",
                       json={"exception_code": "previously_made_aware", "rationale": "x"}).status_code == 410
    act(ADMIN2, "admin")
    assert client.post(
        f"/v1/admin/rule3a/collections/{record['id']}/exception-proposals/{proposal_id}/decision",
        json={"decision": "approved", "rationale": "x"}).status_code == 410
    act(ADMIN, "admin")
    assert client.post("/v1/admin/rule3a/collections", json=_payload(cid)).status_code == 410
    # Disposed rows are final: ciphertext cannot be restored.
    with pytest.raises(Exception, match="append-only"):
        raw("UPDATE rule3a_collection_records SET detail_ciphertext = ? WHERE id = ?", (b"restored", record["id"]))


def test_denied_create_audits_the_client_id(backend, act):
    """Finding 4: a denied create audited a random UUID that identified nothing."""
    from app import audit
    act(ADMIN, "admin")
    missing = "client-that-does-not-exist"
    assert client.post("/v1/admin/rule3a/collections", json=_payload(missing)).status_code == 404
    events = [e for e in audit.entries(None, org="org-synthetic-1") if e["action"] == "rule3a.collection.create"]
    assert events and events[-1]["outcome"] == "denied_or_missing"
    assert events[-1]["record_id"] == missing


def test_workflow_steps_return_only_the_affected_record(backend, act, monkeypatch):
    """Finding 5: each step reloaded the whole register and wrote an extra list audit row."""
    from app import audit
    from app import indirect_collection as rule3a
    cid = _client(act)
    _create(act, cid)
    record = _create(act, cid)

    def boom(*_args, **_kwargs):
        raise AssertionError("workflow steps must not reload the organisation register")

    monkeypatch.setattr(rule3a, "list_records", boom)
    act(ADMIN, "admin")
    proposal_id = _propose(record["id"])
    act(ADMIN2, "admin")
    decided = client.post(f"/v1/admin/rule3a/collections/{record['id']}/exception-proposals/{proposal_id}/decision",
                          json={"decision": "rejected", "rationale": "no"})
    assert decided.status_code == 200 and decided.json()["id"] == record["id"]
    noticed = client.post(f"/v1/admin/rule3a/collections/{record['id']}/notice",
                          json={"notice_date": TODAY, "method": "letter"})
    assert noticed.status_code == 200, noticed.text
    assert noticed.json()["id"] == record["id"] and len(noticed.json()["actions"]) == 3
    events = [e for e in audit.entries(None, org="org-synthetic-1") if e["action"] == "rule3a.collection.list"]
    assert events == []


def test_key_rotation_covers_rule3a_ciphertext(backend, act, monkeypatch):
    """Finding 3 follow-on: encrypted register text must move with data-key rotation."""
    import base64, secrets
    from app import crypto, rekey
    old_key = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    new_key = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    monkeypatch.delenv(crypto.KEY_ENV, raising=False)
    monkeypatch.setenv(crypto.KEYS_ENV, f"k-old:{old_key}")
    monkeypatch.setenv(crypto.ACTIVE_ENV, "k-old")
    cid = _client(act)
    record = _create(act, cid)
    act(ADMIN, "admin")
    _propose(record["id"], rationale="Synthetic rotated rationale")
    monkeypatch.setenv(crypto.KEYS_ENV, f"k-old:{old_key},k-new:{new_key}")
    monkeypatch.setenv(crypto.ACTIVE_ENV, "k-new")
    assert rekey.status(None)["ciphertexts_by_key_id"]["k-old"] == 3  # client record + detail + rationale
    result = rekey.reencrypt("system:test", None)
    assert result["remaining"] == 0 and result["failed"] == 0
    monkeypatch.setenv(crypto.KEYS_ENV, f"k-new:{new_key}")
    assert rekey.verify_decrypt(None)["ok"] is True
    act(ADMIN, "admin")
    listed = client.get("/v1/admin/rule3a/collections").json()[0]
    assert listed["source_agency"] == "Synthetic referral source"
    assert listed["actions"][0]["rationale"] == "Synthetic rotated rationale"
