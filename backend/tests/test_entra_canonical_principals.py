"""Entra canonical tenant/object identity mapping. Synthetic RSA keys only; no live tenant verification."""
from __future__ import annotations

import time
import uuid

import jwt
import pytest
from fastapi.testclient import TestClient

from app import auth
from app.main import app
from tests import idp_fixtures

TENANT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
OTHER_TENANT = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
OBJECT = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
OTHER_OBJECT = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
TENANT_ISSUER = f"https://login.microsoftonline.com/{TENANT}/v2.0"

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def configured(monkeypatch):
    monkeypatch.setenv("STN_OIDC_ISSUER", TENANT_ISSUER)
    monkeypatch.setenv("STN_OIDC_AUDIENCE", idp_fixtures.API_AUDIENCE)
    monkeypatch.setenv("STN_OIDC_JWKS_URL", idp_fixtures.JWKS_URL)
    monkeypatch.setenv("STN_OIDC_SUBJECT_MODE", "tid_oid")
    monkeypatch.setenv("STN_OIDC_ALLOWED_TENANT_IDS", TENANT)
    monkeypatch.setattr(auth, "_jwks_client", lambda url: idp_fixtures._Jwks())


def token(sub: str, *, tid: str = TENANT, oid: str = OBJECT, email: str = "same@example.test") -> str:
    now = int(time.time())
    return jwt.encode({
        "iss": TENANT_ISSUER, "aud": idp_fixtures.API_AUDIENCE,
        "sub": sub, "tid": tid, "oid": oid, "email": email,
        "iat": now, "exp": now + 300,
    }, idp_fixtures.PRIVATE, algorithm="RS256")


def get(token_value: str):
    return client.get("/v1/me", headers={"Authorization": f"Bearer {token_value}"})


def test_tenant_object_id_becomes_canonical_subject(backend, raw):
    expected = f"entra:{TENANT}:{OBJECT}"
    response = get(token("pairwise-sub-app-a"))
    assert response.status_code == 200, response.text
    assert response.json() == {"subject": expected, "authenticated": True}
    rows = raw("SELECT tenant_id, object_id, token_sub FROM identity_principals WHERE application_subject = ?",
               (expected,))
    assert rows == [(TENANT, OBJECT, "pairwise-sub-app-a")]


def test_pairwise_sub_rotation_updates_mapping_without_changing_principal(backend, raw):
    expected = f"entra:{TENANT}:{OBJECT}"
    assert get(token("pairwise-sub-app-a")).status_code == 200
    assert get(token("pairwise-sub-app-b")).json()["subject"] == expected
    row = raw("SELECT token_sub FROM identity_principals WHERE application_subject = ?", (expected,))
    assert row == [("pairwise-sub-app-b",)]
    events = raw("SELECT previous_token_sub, new_token_sub FROM identity_principal_events "
                 "WHERE application_subject = ? ORDER BY changed_at", (expected,))
    assert events == [("pairwise-sub-app-a", "pairwise-sub-app-b")]


def test_email_matching_is_not_used_to_link_distinct_objects(backend):
    first = get(token("sub-a", oid=OBJECT, email="same@example.test"))
    second = get(token("sub-b", oid=OTHER_OBJECT, email="same@example.test"))
    assert first.json()["subject"] != second.json()["subject"]
    assert second.json()["subject"] == f"entra:{TENANT}:{OTHER_OBJECT}"


def test_untrusted_tenant_is_refused(backend):
    response = get(token("pairwise-sub", tid=OTHER_TENANT))
    assert response.status_code == 403


def test_invalid_guid_claims_are_refused(backend):
    response = get(token("pairwise-sub", oid="not-a-guid"))
    assert response.status_code == 401


def test_missing_tenant_allowlist_disables_entra_identity(monkeypatch):
    monkeypatch.delenv("STN_OIDC_ALLOWED_TENANT_IDS", raising=False)
    response = get(token("pairwise-sub"))
    assert response.status_code == 503
