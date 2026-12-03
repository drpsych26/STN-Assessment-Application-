"""Fail-closed OIDC access-token verification for the non-live STN API."""
from __future__ import annotations

import os
import uuid
from functools import lru_cache
from typing import Any

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from . import ratelimit

_bearer = HTTPBearer(auto_error=False)


class SubjectMappingError(ValueError):
    """The verified token cannot be mapped to a configured application principal."""


SUBJECT_MODE_ENV = "STN_OIDC_SUBJECT_MODE"
TENANT_ISSUER_TEMPLATE_ENV = "STN_OIDC_TENANT_ISSUER_TEMPLATE"
DEFAULT_TENANT_ISSUER_TEMPLATE = "https://login.microsoftonline.com/{tid}/v2.0"


def subject_mode() -> str:
    """Configured subject-key mode ("sub" default, "tid_oid"); other values are returned as-is (invalid)."""
    return os.getenv(SUBJECT_MODE_ENV, "sub").strip().lower() or "sub"


def parse_allowed_tenants(raw: str) -> set[str]:
    """Parse a comma-separated tenant GUID allowlist. Raises ValueError on any malformed entry."""
    allowed: set[str] = set()
    for value in raw.split(","):
        value = value.strip()
        if value:
            allowed.add(str(uuid.UUID(value)))
    return allowed


def tenant_issuer(tenant_id: str) -> str:
    """The only issuer accepted for a token carrying this tid (tid_oid mode)."""
    template = os.getenv(TENANT_ISSUER_TEMPLATE_ENV, "").strip() or DEFAULT_TENANT_ISSUER_TEMPLATE
    if template.count("{tid}") != 1 or not template.startswith("https://"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="The Entra tenant issuer template is invalid.")
    return template.replace("{tid}", tenant_id)


def application_subject(claims: dict[str, Any], *, bind_issuer: bool = True) -> tuple[str, dict[str, str] | None]:
    """Return the database principal and Entra identifiers; default OIDC mode remains sub.

    In tid_oid mode an access token (bind_issuer=True) must also carry the issuer of its own
    tenant (iss == tenant_issuer(tid)) and must not be an app-only token (idtyp == "app").
    Signed identity events come from a separate signer and pass bind_issuer=False.
    """
    token_sub = claims.get("sub")
    if not isinstance(token_sub, str) or not token_sub.strip():
        raise SubjectMappingError("Access token has no valid subject.")
    mode = subject_mode()
    if mode == "sub":
        return token_sub, None
    if mode != "tid_oid":
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Identity subject mode is not configured correctly.")
    try:
        allowed = parse_allowed_tenants(os.getenv("STN_OIDC_ALLOWED_TENANT_IDS", ""))
    except (ValueError, AttributeError):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="The allowed Entra tenant list is invalid.")
    if not allowed:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="No Entra tenant is trusted; identity access is disabled.")
    try:
        tenant_id = str(uuid.UUID(str(claims.get("tid", ""))))
        object_id = str(uuid.UUID(str(claims.get("oid", ""))))
    except (ValueError, AttributeError):
        raise SubjectMappingError("Access token is missing valid tenant and object identifiers.")
    if tenant_id not in allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="This Entra tenant is not authorised for STN.")
    if bind_issuer:
        if claims.get("iss") != tenant_issuer(tenant_id):
            raise SubjectMappingError("Access token issuer does not match its tenant.")
        if claims.get("idtyp") == "app":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail="App-only tokens are not accepted; a signed-in user is required.")
    return f"entra:{tenant_id}:{object_id}", {"tenant_id": tenant_id, "object_id": object_id}


@lru_cache(maxsize=4)
def _jwks_client(url: str) -> PyJWKClient:
    return PyJWKClient(url, cache_jwk_set=True, lifespan=300)


def require_identity(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict[str, Any]:
    """Validate a signed RS256 bearer token; never trust client-supplied roles.

    Rejected tokens count towards a per-IP failure limit (app.ratelimit); an IP over
    the limit gets 429 before its token is examined.
    """
    ratelimit.auth_blocked(request)
    if credentials is None or credentials.scheme.lower() != "bearer":
        ratelimit.record_auth_failure(request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid bearer access token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    issuer = os.getenv("STN_OIDC_ISSUER", "").strip()
    audience = os.getenv("STN_OIDC_AUDIENCE", "").strip()
    jwks_url = os.getenv("STN_OIDC_JWKS_URL", "").strip()
    if not issuer or not audience or not jwks_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Identity provider is not configured; protected routes are disabled.",
        )

    token = credentials.credentials
    try:
        signing_key = _jwks_client(jwks_url).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=audience,
            issuer=issuer,
            options={"require": ["exp", "sub"]},
        )
    except Exception as exc:
        # Fail closed. Do not expose token, key, or provider details to callers.
        ratelimit.record_auth_failure(request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    token_sub = claims.get("sub")
    if not isinstance(token_sub, str) or not token_sub.strip():
        ratelimit.record_auth_failure(request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has no valid subject.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        subject, entra_ids = application_subject(claims)
    except SubjectMappingError as exc:
        ratelimit.record_auth_failure(request)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc),
                            headers={"WWW-Authenticate": "Bearer"}) from exc
    from .rbac import mfa_from_claims, org_from_claims, roles_from_claims

    if entra_ids is not None:
        from . import identity_principals
        try:
            identity_principals.record(
                subject, entra_ids["tenant_id"], entra_ids["object_id"], issuer, token_sub
            )
        except identity_principals.RelinkPending as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                                detail="Existing accounts have not been relinked to Entra principals; "
                                       "identity access is disabled.") from exc
        except Exception as exc:
            from .db import StoreNotConfigured
            if isinstance(exc, StoreNotConfigured):
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                                    detail="Identity principal storage is not available.") from exc
            raise

    return {
        "sub": subject,
        "token_sub": token_sub,
        "issuer": issuer,
        "audience": audience,
        "roles": roles_from_claims(claims),
        "mfa": mfa_from_claims(claims),
        "org": org_from_claims(claims),
    }
