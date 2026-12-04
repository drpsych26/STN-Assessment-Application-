"""Switching to tid_oid keying fails closed until legacy subjects are relinked (PR #101 review).

Synthetic RSA keys and identifiers only; no live tenant.
"""
from __future__ import annotations

import sqlite3
import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app import accounts, audit, auth, db, identity_principals, relink_principals
from app.main import app
from tests import idp_fixtures
from tests.conftest import ORG

TENANT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
OTHER_TENANT = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
OBJECT = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
OTHER_OBJECT = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
THIRD_OBJECT = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"
TENANT_ISSUER = f"https://login.microsoftonline.com/{TENANT}/v2.0"
CANONICAL = f"entra:{TENANT}:{OBJECT}"
OTHER_CANONICAL = f"entra:{TENANT}:{OTHER_OBJECT}"

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def configured(monkeypatch):
    monkeypatch.setenv("STN_OIDC_ISSUER", TENANT_ISSUER)
    monkeypatch.setenv("STN_OIDC_AUDIENCE", idp_fixtures.API_AUDIENCE)
    monkeypatch.setenv("STN_OIDC_JWKS_URL", idp_fixtures.JWKS_URL)
    monkeypatch.setenv("STN_OIDC_ALLOWED_TENANT_IDS", TENANT)
    monkeypatch.delenv("STN_OIDC_SUBJECT_MODE", raising=False)
    monkeypatch.delenv(accounts.REQUIRED_ENV, raising=False)
    monkeypatch.setattr(auth, "_jwks_client", lambda url: idp_fixtures._Jwks())


def tok(sub: str, *, oid: str = OBJECT, tid: str = TENANT, iss: str = TENANT_ISSUER,
        roles=("clinician", "reviewer"), **extra) -> dict[str, str]:
    now = int(time.time())
    claims = {"iss": iss, "aud": idp_fixtures.API_AUDIENCE, "sub": sub, "tid": tid, "oid": oid,
              "roles": list(roles), "amr": ["mfa"], "stn_org": ORG, "iat": now, "exp": now + 300, **extra}
    return {"Authorization": f"Bearer {jwt.encode(claims, idp_fixtures.PRIVATE, algorithm='RS256')}"}


def tid_oid(monkeypatch):
    monkeypatch.setenv("STN_OIDC_SUBJECT_MODE", "tid_oid")


def run_relink(rows: list[tuple[str, str, str]], **kwargs):
    text = "legacy_sub,tid,oid\n" + "".join(f"{a},{b},{c}\n" for a, b, c in rows)
    mapping = relink_principals.parse_mapping(text, {TENANT})
    return relink_principals.relink(mapping, "ops-ticket-101", "0" * 64, **kwargs)


def active(subject: str) -> None:
    accounts.invite(accounts.CLI_ACTOR, ORG, subject)
    accounts.change_status(accounts.CLI_ACTOR, ORG, subject, "activate", "test")


# --------------------------------------------------------------------------- finding 1 (blocker)


def test_suspended_legacy_clinician_stays_denied_after_mode_switch(backend, monkeypatch):
    """Review repro: a suspended clinician used to get 200 after the switch. Now 503, then 403 after relink."""
    legacy = tok("legacy-sub")
    accounts.invite(accounts.CLI_ACTOR, ORG, "legacy-sub")
    with db.transaction() as conn:
        conn.execute("UPDATE clinician_accounts SET status = 'suspended' WHERE subject = 'legacy-sub'")
    assert client.get("/v1/review-queue", headers=legacy).status_code == 403

    tid_oid(monkeypatch)
    before = client.get("/v1/review-queue", headers=legacy)
    assert before.status_code == 503, before.text  # relink pending: nobody is served
    assert client.get("/v1/me", headers=legacy).status_code == 503

    run_relink([("legacy-sub", TENANT, OBJECT)])
    after = client.get("/v1/review-queue", headers=legacy)
    assert after.status_code == 403, after.text
    assert "suspended" in after.json()["detail"]
    with db.transaction() as conn:
        assert accounts.account_row(conn, ORG, CANONICAL)["status"] == "suspended"
        assert accounts.account_row(conn, ORG, "legacy-sub") is None


def test_tid_oid_mode_refuses_unregistered_subjects_even_when_registry_optional(backend, monkeypatch):
    tid_oid(monkeypatch)
    assert not accounts.os.getenv(accounts.REQUIRED_ENV)
    assert accounts.registry_required()
    response = client.get("/v1/review-queue", headers=tok("new-sub", oid=OTHER_OBJECT))
    assert response.status_code == 403
    assert "not registered" in response.json()["detail"]
    active(OTHER_CANONICAL)
    assert client.get("/v1/review-queue", headers=tok("new-sub", oid=OTHER_OBJECT)).status_code == 200


def test_sub_mode_keeps_optional_registry_default(monkeypatch):
    monkeypatch.delenv("STN_OIDC_SUBJECT_MODE", raising=False)
    assert accounts.registry_required() is False
    monkeypatch.setenv("STN_OIDC_SUBJECT_MODE", "something-else")
    assert accounts.registry_required() is True


def test_fresh_database_needs_no_relink_and_records_marker(backend, monkeypatch, raw):
    tid_oid(monkeypatch)
    assert client.get("/v1/me", headers=tok("sub-a")).status_code == 200
    assert raw("SELECT id, method FROM principal_relink_runs") == [
        (identity_principals.AUTO_RUN_ID, "auto_no_legacy")]
    assert client.get("/v1/me", headers=tok("sub-a")).status_code == 200
    assert len(raw("SELECT id FROM principal_relink_runs")) == 1


def test_operator_and_system_actors_are_not_legacy_subjects(backend, monkeypatch):
    active(CANONICAL)  # invited_by / status_changed_by = operator:cli
    tid_oid(monkeypatch)
    assert client.get("/v1/review-queue", headers=tok("sub-a")).status_code == 200


def test_relink_refuses_unmapped_legacy_subjects_unless_accepted(backend, monkeypatch, raw):
    active("legacy-a")
    active("legacy-b")
    with pytest.raises(relink_principals.RelinkRefused):
        run_relink([("legacy-a", TENANT, OBJECT)])
    assert raw("SELECT COUNT(*) FROM principal_relink_runs") == [(0,)]
    assert raw("SELECT COUNT(*) FROM clinician_accounts WHERE subject = ?", (CANONICAL,)) == [(0,)]
    report = run_relink([("legacy-a", TENANT, OBJECT)], accept_unmapped=True)
    assert report["unmapped"] == ["legacy-b"]
    assert raw("SELECT unmapped_count FROM principal_relink_runs") == [(1,)]
    tid_oid(monkeypatch)
    assert client.get("/v1/review-queue", headers=tok("legacy-a")).status_code == 200


def test_dry_run_changes_nothing(backend, raw):
    active("legacy-a")
    report = run_relink([("legacy-a", TENANT, OBJECT)], dry_run=True)
    assert report["dry_run"] is True and report["rows_updated"] > 0
    assert raw("SELECT subject FROM clinician_accounts") == [("legacy-a",)]
    assert raw("SELECT COUNT(*) FROM principal_relink_runs") == [(0,)]
    assert raw("SELECT COUNT(*) FROM principal_links") == [(0,)]


def test_relink_collision_aborts_everything(backend, raw):
    active("legacy-a")
    active(CANONICAL)  # canonical subject pre-registered in the same organisation
    with pytest.raises(relink_principals.RelinkRefused):
        run_relink([("legacy-a", TENANT, OBJECT)])
    assert sorted(raw("SELECT subject FROM clinician_accounts")) == [(CANONICAL,), ("legacy-a",)]
    assert raw("SELECT COUNT(*) FROM principal_links") == [(0,)]


def test_relink_preserves_immutability_triggers_and_audit_chain(backend, raw):
    active("legacy-a")
    run_relink([("legacy-a", TENANT, OBJECT)])
    assert audit.verify_chain()["ok"] is True
    with pytest.raises(Exception):
        raw("UPDATE account_events SET actor = 'x'")
    with pytest.raises(Exception):
        raw("DELETE FROM clinician_accounts")
    with pytest.raises(Exception):
        raw("UPDATE principal_links SET legacy_sub = 'x'")
    # history moved with the principal; the audit trail kept its original actors
    assert raw("SELECT COUNT(*) FROM account_events WHERE subject = ?", (CANONICAL,)) == [(2,)]
    assert raw("SELECT legacy_sub, application_subject FROM principal_links") == [("legacy-a", CANONICAL)]
    actions = [r[0] for r in raw("SELECT action FROM audit_events WHERE actor_sub = 'operator:relink' ORDER BY id")]
    assert actions == ["identity.principal_relinked", "identity.relink_completed"]


def test_relink_is_idempotent_for_the_same_mapping(backend):
    active("legacy-a")
    run_relink([("legacy-a", TENANT, OBJECT)])
    report = run_relink([("legacy-a", TENANT, OBJECT)])
    assert report["new_links"] == 0 and report["rows_updated"] == 0
    with pytest.raises(relink_principals.RelinkRefused):
        run_relink([("legacy-a", TENANT, OTHER_OBJECT)])


def test_mapping_validation_never_uses_email_and_fails_closed():
    parse = relink_principals.parse_mapping
    with pytest.raises(relink_principals.RelinkInputError):
        parse("legacy_sub,tid,oid,email\nx,%s,%s,a@b.test\n" % (TENANT, OBJECT), {TENANT})
    with pytest.raises(relink_principals.RelinkInputError):
        parse("email,tid,oid\na@b.test,%s,%s\n" % (TENANT, OBJECT), {TENANT})
    with pytest.raises(relink_principals.RelinkInputError):
        parse("legacy_sub,tid,oid\nx,%s,%s\n" % (OTHER_TENANT, OBJECT), {TENANT})
    with pytest.raises(relink_principals.RelinkInputError):
        parse("legacy_sub,tid,oid\nx,%s,not-a-guid\n" % TENANT, {TENANT})
    with pytest.raises(relink_principals.RelinkInputError):
        parse("legacy_sub,tid,oid\nx,%s,%s\ny,%s,%s\n" % (TENANT, OBJECT, TENANT, OBJECT), {TENANT})
    with pytest.raises(relink_principals.RelinkInputError):
        parse("legacy_sub,tid,oid\nx,%s,%s\nx,%s,%s\n" % (TENANT, OBJECT, TENANT, OTHER_OBJECT), {TENANT})
    with pytest.raises(relink_principals.RelinkInputError):
        parse("legacy_sub,tid,oid\nentra:%s:%s,%s,%s\n" % (TENANT, OBJECT, TENANT, OBJECT), {TENANT})
    with pytest.raises(relink_principals.RelinkInputError):
        parse("legacy_sub,tid,oid\nx,%s,%s\n" % (TENANT, OBJECT), set())
    rows = parse("legacy_sub,tid,oid\nx,%s,%s\n" % (TENANT.upper(), OBJECT), {TENANT})
    assert rows[0]["application_subject"] == CANONICAL


def test_cli_relinks_from_csv(backend, monkeypatch, tmp_path, capsys, raw):
    active("legacy-a")
    path = tmp_path / "map.csv"
    path.write_text(f"legacy_sub,tid,oid\nlegacy-a,{TENANT},{OBJECT}\n", encoding="utf-8")
    assert relink_principals.main(["--mapping", str(path), "--operator", "ops-1", "--dry-run"]) == 0
    assert raw("SELECT subject FROM clinician_accounts") == [("legacy-a",)]
    assert relink_principals.main(["--mapping", str(path), "--operator", "ops-1"]) == 0
    assert raw("SELECT subject FROM clinician_accounts") == [(CANONICAL,)]
    assert raw("SELECT operator, linked_count FROM principal_relink_runs") == [("ops-1", 1)]
    bad = tmp_path / "bad.csv"
    bad.write_text("legacy_sub,tid,oid\nlegacy-b,not-a-guid,x\n", encoding="utf-8")
    assert relink_principals.main(["--mapping", str(bad), "--operator", "ops-1"]) == 2
    capsys.readouterr()


def test_subject_column_registry_covers_the_schema(backend):
    """Any new subject-bearing column must be added to SUBJECT_COLUMNS (or deliberately excluded)."""
    excluded = {("audit_events", "actor_sub"), ("identity_principals", "token_sub"),
                ("identity_principal_events", "previous_token_sub"), ("identity_principal_events", "new_token_sub"),
                ("principal_links", "legacy_sub")}
    not_subjects = {("safety_escalations", "acknowledge_by")}  # a deadline timestamp
    with db.transaction() as conn:
        if conn.kind == "sqlite":
            tables = [r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()]
            columns = {(t, r["name"]) for t in tables for r in conn.execute(f"PRAGMA table_info({t})").fetchall()}
        else:
            columns = {(r["table_name"], r["column_name"]) for r in conn.execute(
                "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public'"
            ).fetchall()}
    found = {(t, c) for t, c in columns
             if c.endswith("_sub") or c.endswith("_by") or c in {"subject", "actor"}}
    with db.transaction() as conn:
        present = identity_principals.present_subject_columns(conn)
    listed = {(t, c) for t, cols in present.items() for c in cols}
    assert found - excluded - not_subjects == listed


# --------------------------------------------------------------------------- finding 2 (major)


def test_owner_still_owns_clients_and_escalations_after_relink(backend, monkeypatch):
    active("legacy-owner")
    active("legacy-other")
    owner = tok("legacy-owner", roles=("clinician",))
    created = client.post("/v1/clients", json={"display_code": "SYN-RL-1"}, headers=owner)
    assert created.status_code == 201, created.text
    record_id = created.json()["id"]
    assessment = client.post("/v1/assessments", headers=owner, json={
        "client_id": record_id, "form_id": "whole_person_initial", "form_version": "v2.6", "payload": {}})
    assert assessment.status_code == 201, assessment.text
    from app import safety_escalations
    # legacy-other opens as an on-call roster clinician, which case access rules (PR #99) allow
    # for non-owners; roles are passed only where open_escalation accepts them.
    import inspect
    monkeypatch.setenv("STN_SAFETY_NOTIFY_SUBJECTS", "legacy-other")
    extra = ({"roles": ("clinician",)}
             if "roles" in inspect.signature(safety_escalations.open_escalation).parameters else {})
    esc = safety_escalations.open_escalation("legacy-other", ORG, {
        "client_id": record_id, "source": "clinician_report", "severity": "urgent_assessment"}, **extra)
    safety_escalations.acknowledge("legacy-owner", ORG, esc["id"])

    tid_oid(monkeypatch)
    run_relink([("legacy-owner", TENANT, OBJECT), ("legacy-other", TENANT, OTHER_OBJECT)])

    new_owner = tok("pairwise-new-app", roles=("clinician",))  # provider sub may rotate; oid is the key
    read = client.get(f"/v1/clients/{record_id}", headers=new_owner)
    assert read.status_code == 200, read.text
    other = client.get(f"/v1/clients/{record_id}", headers=tok("x", oid=OTHER_OBJECT, roles=("clinician",)))
    assert other.status_code == 404
    # assessment payloads are AAD-bound to the author: re-encrypted with the subject change
    read_assessment = client.get(f"/v1/assessments/{assessment.json()['id']}", headers=new_owner)
    assert read_assessment.status_code == 200, read_assessment.text
    with db.transaction() as conn:
        assert conn.execute("SELECT owner_sub FROM client_records WHERE id = ?", (record_id,)).fetchone()[
            "owner_sub"] == CANONICAL
        row = conn.execute("SELECT opened_by, owner_sub FROM safety_escalations WHERE id = ?", (esc["id"],)).fetchone()
        assert row == {"opened_by": OTHER_CANONICAL, "owner_sub": CANONICAL}
        recipients = {r["recipient_sub"] for r in conn.execute("SELECT recipient_sub FROM notification_outbox").fetchall()}
        # the owner is always notified; the roster clinician may also be. All must be canonical.
        assert CANONICAL in recipients and recipients <= {CANONICAL, OTHER_CANONICAL}
        assert identity_principals.legacy_subjects(conn) == {}


# --------------------------------------------------------------------------- finding 3 (minor)


def test_issuer_must_match_token_tenant(backend, monkeypatch):
    tid_oid(monkeypatch)
    monkeypatch.setenv("STN_OIDC_ISSUER", idp_fixtures.ISSUER)
    response = client.get("/v1/me", headers=tok("sub-a", iss=idp_fixtures.ISSUER))
    assert response.status_code == 401
    other_issuer = f"https://login.microsoftonline.com/{OTHER_TENANT}/v2.0"
    monkeypatch.setenv("STN_OIDC_ISSUER", other_issuer)
    monkeypatch.setenv("STN_OIDC_ALLOWED_TENANT_IDS", f"{TENANT},{OTHER_TENANT}")
    # signed by the other tenant's issuer but claiming this tenant's tid
    assert client.get("/v1/me", headers=tok("sub-a", iss=other_issuer, tid=TENANT)).status_code == 401
    assert client.get("/v1/me", headers=tok("sub-a", iss=other_issuer, tid=OTHER_TENANT)).status_code == 200


def test_issuer_template_is_configurable_and_validated(backend, monkeypatch):
    tid_oid(monkeypatch)
    ciam = f"https://{TENANT}.ciamlogin.com/{TENANT}/v2.0"
    monkeypatch.setenv("STN_OIDC_ISSUER", ciam)
    monkeypatch.setenv(auth.TENANT_ISSUER_TEMPLATE_ENV, "https://{tid}.ciamlogin.com/{tid}/v2.0")
    assert client.get("/v1/me", headers=tok("sub-a", iss=ciam)).status_code == 503  # {tid} twice: invalid
    monkeypatch.setenv(auth.TENANT_ISSUER_TEMPLATE_ENV, f"https://{TENANT}.ciamlogin.com/{{tid}}/v2.0")
    assert client.get("/v1/me", headers=tok("sub-a", iss=ciam)).status_code == 200


def test_app_only_tokens_are_refused(backend, monkeypatch):
    tid_oid(monkeypatch)
    assert client.get("/v1/me", headers=tok("sub-a", idtyp="app")).status_code == 403
    assert client.get("/v1/me", headers=tok("sub-a", idtyp="user")).status_code == 200


# --------------------------------------------------------------------------- finding 4 (minor)


def test_last_seen_is_throttled(backend, monkeypatch, raw):
    tid_oid(monkeypatch)
    assert client.get("/v1/me", headers=tok("sub-a")).status_code == 200
    first = raw("SELECT last_seen_at FROM identity_principals")
    assert client.get("/v1/me", headers=tok("sub-a")).status_code == 200
    assert raw("SELECT last_seen_at FROM identity_principals") == first
    monkeypatch.setattr(identity_principals, "LAST_SEEN_INTERVAL", 0)
    time.sleep(0.01)
    assert client.get("/v1/me", headers=tok("sub-a")).status_code == 200
    assert raw("SELECT last_seen_at FROM identity_principals") != first


def test_sqlite_trigger_restore_keeps_every_trigger(backend, tmp_path):
    if backend != "sqlite":
        pytest.skip("SQLite trigger recreation only")
    import os
    path = os.environ[db.DB_ENV]
    active("legacy-a")
    before = sorted(sqlite3.connect(path).execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'"))
    run_relink([("legacy-a", TENANT, OBJECT)])
    after = sorted(r for r in sqlite3.connect(path).execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'"))
    assert after == before
