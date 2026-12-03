"""Routes for licence-confirmed screening scores, including record-bound scoring."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status

from . import assessments as assessment_records
from . import audit, db
from . import scoring as svc
from .clients import _payload
from .crypto import DataKeyError, RecordIntegrityError
from .store import RecordDisposed
from .rbac import ADMIN, CLINICIAN, REVIEWER, require_roles

router = APIRouter(prefix="/v1/scoring", tags=["scoring"])
clinical = require_roles(CLINICIAN, REVIEWER)
record_author = require_roles(CLINICIAN)
staff = require_roles(CLINICIAN, REVIEWER, ADMIN)


def _audit_rejected(identity: dict, assessment_id: str, outcome: str) -> None:
    """Commit an audit event for a record-bound scoring attempt refused after the assessment was read.

    The action is fixed ("scoring.attempt") so a caller-supplied instrument id never becomes an audit action.
    """
    with db.transaction() as conn:
        audit.append(conn, identity["sub"], "scoring.attempt", "assessment", assessment_id, outcome,
                     org=identity["org"])


@router.get("/instruments")
def instruments(identity: dict = Depends(staff)) -> dict:
    """Licence register: implemented instruments (and whether active) and those not implemented, with reasons."""
    return svc.register()


@router.post("/assessments/{assessment_id}/{instrument_id}")
async def score_into_assessment(
    assessment_id: str, instrument_id: str, request: Request, identity: dict = Depends(record_author)
) -> dict:
    """Score a permitted instrument and persist responses/results in the author's encrypted draft assessment.

    Body: {"responses": {"phq9_1": 0, ...}}. Signed-off or non-draft assessments are immutable.
    """
    body = await _payload(request)
    try:
        record = assessment_records.read(
            identity["sub"], identity["org"], identity.get("roles", ()), assessment_id
        )
        if record["state"] != assessment_records.DRAFT:
            _audit_rejected(identity, assessment_id, "rejected_state")
            raise HTTPException(status.HTTP_409_CONFLICT, "Scores can only be added to a draft assessment.")
        payload = record.get("payload")
        if not isinstance(payload, dict):
            _audit_rejected(identity, assessment_id, "rejected_invalid_payload")
            raise HTTPException(status.HTTP_409_CONFLICT, "Assessment payload is not a valid object.")
        history = payload.get(assessment_records.MEASURE_RESULTS_KEY, [])
        if not isinstance(history, list):
            _audit_rejected(identity, assessment_id, "rejected_invalid_history")
            raise HTTPException(status.HTTP_409_CONFLICT, "Assessment measure-result history is invalid.")

        # Check assessment visibility, ownership and draft state before instrument activation or scoring.
        try:
            result = svc.score(instrument_id, body.get("responses"))
        except svc.InstrumentNotActive:
            _audit_rejected(identity, assessment_id, "rejected_instrument_inactive")
            raise
        except svc.ScoringError:
            _audit_rejected(identity, assessment_id, "rejected_invalid_responses")
            raise
        entry = {
            "result_id": str(uuid.uuid4()),
            "instrument_id": instrument_id,
            "instrument_version": result["version"],
            "responses": body["responses"],
            "result": result,
            "scored_by": identity["sub"],
            "scored_at": audit.now(),
        }
        payload[assessment_records.MEASURE_RESULTS_KEY] = [*history, entry]
        updated = assessment_records.update(
            identity["sub"], identity["org"], assessment_id, payload, record["revision"],
            audit_action=f"scoring.{instrument_id}",
            audit_outcome=assessment_records.SCORING_OK_OUTCOMES[0 if result["complete"] else 1],
            measure_result=entry,
        )
    except svc.InstrumentNotActive as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    except svc.ScoringError as exc:
        raise HTTPException(422, str(exc)) from exc
    except assessment_records.AssessmentNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Assessment not found.") from exc
    except RecordDisposed as exc:
        raise HTTPException(status.HTTP_410_GONE, "Assessment has been disposed.") from exc
    except assessment_records.TransitionNotAllowed as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except assessment_records.RevisionConflict as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except assessment_records.InvalidInput as exc:
        raise HTTPException(422, str(exc)) from exc
    except DataKeyError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Record encryption is not available.") from exc
    except RecordIntegrityError as exc:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Assessment integrity check failed.") from exc
    except db.StoreNotConfigured as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Record storage is not available.") from exc

    return {
        "assessment_id": assessment_id,
        "assessment_revision": updated["revision"],
        "measure_result": entry,
    }


@router.post("/{instrument_id}")
async def score(instrument_id: str, request: Request, identity: dict = Depends(clinical)) -> dict:
    """Compatibility endpoint: computes a score without attaching it to a client assessment.

    Production clinical workflows should use /assessments/{assessment_id}/{instrument_id}.
    """
    body = await _payload(request)
    try:
        result = svc.score(instrument_id, body.get("responses"))
    except svc.InstrumentNotActive as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    except svc.ScoringError as exc:
        raise HTTPException(422, str(exc)) from exc
    try:
        with db.transaction() as conn:
            audit.append(conn, identity["sub"], f"scoring.{instrument_id}", "instrument", instrument_id,
                         "ok_complete" if result["complete"] else "ok_incomplete", org=identity["org"])
    except db.StoreNotConfigured as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Record storage is not available.") from exc
    return result
