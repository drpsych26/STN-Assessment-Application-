"""Authenticated client-record routes. Every route requires a verified identity.

Access rule: the caller needs the clinician role (and MFA when required) and an
organisation, and can create, read and update only records they own in that
organisation. Missing, not-owned and other-organisation records all return 404;
disposed records return 410 to their owner. Payloads are capped in size.
The payload schema is intentionally generic: clinical field definitions must be
approved through clinical governance before any real client data is entered.
"""
from __future__ import annotations

import os
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from . import store
from .rbac import CLINICIAN, require_roles
from .crypto import DataKeyError, RecordIntegrityError

router = APIRouter(prefix="/v1/clients", tags=["client-records"])

require_clinician = require_roles(CLINICIAN)

MAX_PAYLOAD_BYTES = 64 * 1024
DISPOSED_DETAIL = "Record was disposed under the retention policy."


async def _payload(request: Request) -> dict[str, Any]:
    raw = await request.body()
    if len(raw) > MAX_PAYLOAD_BYTES:
        raise HTTPException(413, "Payload exceeds the size limit.")
    try:
        body = await request.json()
    except ValueError as exc:
        raise HTTPException(422, "Body must be a JSON object.") from exc
    if not isinstance(body, dict):
        raise HTTPException(422, "Body must be a JSON object.")
    return body


def _map_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, store.StoreNotConfigured) or isinstance(exc, DataKeyError):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Client record storage is not available.")
    if isinstance(exc, RecordIntegrityError):
        return HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Record could not be verified.")
    raise exc


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_client_record(request: Request, identity: dict = Depends(require_clinician)) -> dict:
    payload = await _payload(request)
    try:
        record_id = store.create_record(identity["sub"], identity["org"], payload)
    except (store.StoreNotConfigured, DataKeyError) as exc:
        raise _map_errors(exc) from exc
    return {"id": record_id}


def _synthetic_uat_enabled() -> None:
    """Hide the synthetic UAT route (404) in production or unless explicitly enabled.

    Runs as a path-operation dependency, before authentication and storage checks,
    so a production deployment answers 404 rather than a storage or auth error.
    """
    if (
        os.getenv("STN_ENVIRONMENT", "").strip().lower() == "production"
        or os.getenv("STN_SYNTHETIC_UAT_ENABLED", "").strip().lower() not in {"true", "1", "yes"}
    ):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Endpoint not found.")


@router.post(
    "/synthetic-uat",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_synthetic_uat_enabled)],
)
async def create_synthetic_uat_client_record(
    request: Request, identity: dict = Depends(require_clinician)
) -> dict:
    """Create a strictly synthetic UAT record; unavailable in production."""
    payload = await _payload(request)
    expected = {
        "record_type", "synthetic_case_id", "data_classification", "purpose",
    }
    case_id = payload.get("synthetic_case_id")
    if (
        set(payload) != expected
        or payload.get("record_type") != "synthetic_uat_client"
        or not isinstance(case_id, str)
        or re.fullmatch(r"SYNTH-[A-Z0-9-]{3,40}", case_id) is None
        or payload.get("data_classification") != "synthetic"
        or payload.get("purpose") != "private_uat"
    ):
        raise HTTPException(422, "A valid synthetic UAT record payload is required.")
    try:
        record_id = store.create_record(identity["sub"], identity["org"], payload)
    except (store.StoreNotConfigured, DataKeyError) as exc:
        raise _map_errors(exc) from exc
    return {"id": record_id}


@router.get("/{record_id}")
def read_client_record(record_id: str, identity: dict = Depends(require_clinician)) -> dict:
    try:
        payload = store.read_record(identity["sub"], identity["org"], record_id)
    except store.RecordNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found.") from exc
    except store.RecordDisposed as exc:
        raise HTTPException(status.HTTP_410_GONE, DISPOSED_DETAIL) from exc
    except (store.StoreNotConfigured, DataKeyError, RecordIntegrityError) as exc:
        raise _map_errors(exc) from exc
    return {"id": record_id, "payload": payload}


@router.put("/{record_id}")
async def update_client_record(
    record_id: str, request: Request, identity: dict = Depends(require_clinician)
) -> dict:
    payload = await _payload(request)
    try:
        store.update_record(identity["sub"], identity["org"], record_id, payload)
    except store.RecordNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found.") from exc
    except store.RecordDisposed as exc:
        raise HTTPException(status.HTTP_410_GONE, DISPOSED_DETAIL) from exc
    except (store.StoreNotConfigured, DataKeyError) as exc:
        raise _map_errors(exc) from exc
    return {"id": record_id, "updated": True}
