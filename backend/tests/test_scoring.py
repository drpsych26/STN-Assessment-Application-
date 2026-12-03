"""Server-side PHQ-9 and GAD-7 scoring against the published cut points. Synthetic responses only."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app import scoring
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("STN_ACTIVE_INSTRUMENTS", "phq9,gad7")


def answers(prefix, n, total, item9=0):
    """Synthetic responses summing to total (item 9 of PHQ-9 set separately)."""
    values, remaining = [], total - item9
    for i in range(n - (1 if item9 is not None and prefix == "phq9" else 0)):
        v = min(3, remaining)
        values.append(v)
        remaining -= v
    assert remaining == 0
    if prefix == "phq9":
        values.append(item9)
    return {f"{prefix}_{i + 1}": v for i, v in enumerate(values)}


@pytest.mark.parametrize("total, band", [(0, "none-minimal"), (4, "none-minimal"), (5, "mild"), (9, "mild"),
                                         (10, "moderate"), (14, "moderate"), (15, "moderately severe"),
                                         (19, "moderately severe"), (20, "severe"), (27, "severe")])
def test_phq9_bands_follow_kroenke_2001(on, total, band):
    item9 = 3 if total == 27 else 0
    r = scoring.score("phq9", answers("phq9", 9, total, item9))
    assert (r["total"], r["severity_band"], r["complete"]) == (total, band, True)
    assert "not a diagnosis" in r["limitations"]


@pytest.mark.parametrize("total, band", [(0, "minimal"), (4, "minimal"), (5, "mild"), (9, "mild"),
                                         (10, "moderate"), (14, "moderate"), (15, "severe"), (21, "severe")])
def test_gad7_bands_follow_spitzer_2006(on, total, band):
    r = scoring.score("gad7", answers("gad7", 7, total))
    assert (r["total"], r["severity_band"]) == (total, band)


def test_phq9_item9_flags_clinician_review_only(on):
    r = scoring.score("phq9", answers("phq9", 9, 1, item9=1))
    assert r["flags"] == ["clinician_review_required:phq9_9"] and r["severity_band"] == "none-minimal"
    assert scoring.score("phq9", answers("phq9", 9, 0))["flags"] == []


def test_missing_items_give_no_total(on):
    resp = answers("phq9", 9, 12)
    del resp["phq9_4"]
    r = scoring.score("phq9", resp)
    assert r["complete"] is False and r["total"] is None and r["severity_band"] is None and r["missing_items"] == ["phq9_4"]


@pytest.mark.parametrize("bad", [{"phq9_1": 4}, {"phq9_1": -1}, {"phq9_1": "2"}, {"phq9_1": 1.5}, {"phq9_1": True},
                                 {"phq9_10": 0}, {"mood": 1}, [], "x"])
def test_invalid_responses_refused(on, bad):
    with pytest.raises(scoring.ScoringError):
        scoring.score("phq9", bad)


def test_inactive_unknown_and_unlicensed(monkeypatch):
    monkeypatch.delenv("STN_ACTIVE_INSTRUMENTS", raising=False)
    with pytest.raises(scoring.InstrumentNotActive):
        scoring.score("phq9", {})
    for name in ("asrs5", "dast10", "pcl5", "nonsense"):
        with pytest.raises(scoring.ScoringError):
            scoring.score(name, {})


def test_api_roles_activation_and_audit(backend, act, on, raw, monkeypatch):
    act("clin-sc", "clinician")
    r = client.post("/v1/scoring/phq9", json={"responses": answers("phq9", 9, 11)})
    assert r.status_code == 200 and r.json()["severity_band"] == "moderate"
    assert client.post("/v1/scoring/phq9", json={"responses": {"phq9_1": 9}}).status_code == 422
    assert client.post("/v1/scoring/asrs5", json={"responses": {}}).status_code == 422
    reg = client.get("/v1/scoring/instruments").json()
    assert reg["implemented"]["phq9"]["active"] is True and "asrs5" in reg["not_implemented"]
    act("admin-sc", "admin")
    assert client.post("/v1/scoring/phq9", json={"responses": {}}).status_code == 403  # admin is not clinical
    act("client-sc", "client")
    assert client.post("/v1/scoring/phq9", json={"responses": {}}).status_code == 403
    monkeypatch.setenv("STN_ACTIVE_INSTRUMENTS", "gad7")
    act("clin-sc", "clinician")
    assert client.post("/v1/scoring/phq9", json={"responses": {}}).status_code == 503
    rows = raw("SELECT action, outcome FROM audit_events WHERE action LIKE ?", ("scoring.%",))
    assert ("scoring.phq9", "ok_complete") in [tuple(r) for r in rows]


def test_record_bound_scoring_persists_encrypted_assessment_and_audit(backend, act, on, raw):
    act("clin-score-record", "clinician")
    created_client = client.post("/v1/clients", json={"display_code": "SYN-SCORE-01"})
    assert created_client.status_code == 201, created_client.text
    client_id = created_client.json()["id"]
    created_assessment = client.post(
        "/v1/assessments",
        json={
            "client_id": client_id,
            "form_id": "whole_person_initial",
            "form_version": "v2.6",
            "payload": {"presenting_problem": "Synthetic assessment", "clinical_measure_results": []},
        },
    )
    assert created_assessment.status_code == 201, created_assessment.text
    assessment_id = created_assessment.json()["id"]

    response = client.post(
        f"/v1/scoring/assessments/{assessment_id}/phq9",
        json={"responses": answers("phq9", 9, 11)},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["measure_result"]["result"]["total"] == 11
    assert body["assessment_revision"] == 2

    stored = client.get(f"/v1/assessments/{assessment_id}")
    assert stored.status_code == 200, stored.text
    results = stored.json()["payload"]["clinical_measure_results"]
    assert len(results) == 1
    assert results[0]["instrument_id"] == "phq9"
    assert results[0]["responses"] == answers("phq9", 9, 11)
    assert results[0]["result"]["severity_band"] == "moderate"
    rows = raw("SELECT action, object_type, record_id, outcome FROM audit_events WHERE action = ?",
               ("scoring.phq9",))
    assert ("scoring.phq9", "assessment", assessment_id, "ok_complete") in [tuple(r) for r in rows]


def test_record_bound_scoring_rolls_back_if_scoring_audit_append_fails(backend, act, on, monkeypatch):
    from app import assessments as assessment_records

    act("clin-score-audit-rollback", "clinician")
    created_client = client.post("/v1/clients", json={"display_code": "SYN-SCORE-ROLLBACK"})
    client_id = created_client.json()["id"]
    created_assessment = client.post(
        "/v1/assessments",
        json={
            "client_id": client_id,
            "form_id": "whole_person_initial",
            "form_version": "v2.6",
            "payload": {"presenting_problem": "Synthetic assessment", "clinical_measure_results": []},
        },
    )
    assessment_id = created_assessment.json()["id"]
    original_append = assessment_records.audit.append

    def fail_scoring_event(conn, actor, action, object_type, record_id, outcome, **kwargs):
        if action == "scoring.phq9":
            raise RuntimeError("synthetic audit-store failure")
        return original_append(conn, actor, action, object_type, record_id, outcome, **kwargs)

    monkeypatch.setattr(assessment_records.audit, "append", fail_scoring_event)
    response = client.post(
        f"/v1/scoring/assessments/{assessment_id}/phq9",
        json={"responses": answers("phq9", 9, 11)},
    )
    assert response.status_code == 500

    monkeypatch.setattr(assessment_records.audit, "append", original_append)
    stored = client.get(f"/v1/assessments/{assessment_id}")
    assert stored.status_code == 200
    assert stored.json()["revision"] == 1
    assert stored.json()["payload"]["clinical_measure_results"] == []


def test_record_bound_scoring_refuses_submitted_assessment(backend, act, on):
    act("clin-score-submitted", "clinician")
    created_client = client.post("/v1/clients", json={"display_code": "SYN-SCORE-02"})
    client_id = created_client.json()["id"]
    created_assessment = client.post(
        "/v1/assessments",
        json={
            "client_id": client_id,
            "form_id": "whole_person_initial",
            "form_version": "v2.6",
            "payload": {"presenting_problem": "Synthetic assessment"},
        },
    )
    assessment_id = created_assessment.json()["id"]
    submitted = client.post(f"/v1/assessments/{assessment_id}/submit", json={})
    assert submitted.status_code == 200, submitted.text

    response = client.post(
        f"/v1/scoring/assessments/{assessment_id}/phq9",
        json={"responses": answers("phq9", 9, 11)},
    )
    assert response.status_code == 409


def test_record_bound_scoring_does_not_write_when_instrument_is_inactive(backend, act, raw, monkeypatch):
    monkeypatch.delenv("STN_ACTIVE_INSTRUMENTS", raising=False)
    act("clin-score-inactive", "clinician")
    created_client = client.post("/v1/clients", json={"display_code": "SYN-SCORE-INACTIVE"})
    assert created_client.status_code == 201, created_client.text
    client_id = created_client.json()["id"]
    created_assessment = client.post(
        "/v1/assessments",
        json={
            "client_id": client_id,
            "form_id": "whole_person_initial",
            "form_version": "v2.6",
            "payload": {"presenting_problem": "Synthetic inactive-instrument assessment",
                        "clinical_measure_results": []},
        },
    )
    assert created_assessment.status_code == 201, created_assessment.text
    assessment_id = created_assessment.json()["id"]

    response = client.post(
        f"/v1/scoring/assessments/{assessment_id}/phq9",
        json={"responses": answers("phq9", 9, 11)},
    )
    assert response.status_code == 503

    stored = client.get(f"/v1/assessments/{assessment_id}")
    assert stored.status_code == 200, stored.text
    assert stored.json()["revision"] == 1
    assert stored.json()["payload"]["clinical_measure_results"] == []
    rows = raw(
        "SELECT action FROM audit_events WHERE action = ? AND record_id = ?",
        ("scoring.phq9", assessment_id),
    )
    assert rows == []

def test_record_bound_scoring_checks_assessment_visibility_before_scoring(backend, act, raw, monkeypatch):
    act("clin-score-owner", "clinician")
    created_client = client.post("/v1/clients", json={"display_code": "SYN-SCORE-OWNER"})
    assert created_client.status_code == 201, created_client.text
    created_assessment = client.post(
        "/v1/assessments",
        json={
            "client_id": created_client.json()["id"],
            "form_id": "whole_person_initial",
            "form_version": "v2.6",
            "payload": {"presenting_problem": "Synthetic owner-only assessment"},
        },
    )
    assert created_assessment.status_code == 201, created_assessment.text
    assessment_id = created_assessment.json()["id"]

    act("clin-score-non-owner", "clinician")

    def unexpected_scoring(*args, **kwargs):
        raise AssertionError("instrument lookup must not run before assessment visibility is checked")

    monkeypatch.setattr(scoring, "score", unexpected_scoring)
    response = client.post(
        f"/v1/scoring/assessments/{assessment_id}/phq9",
        json={"responses": {}},
    )
    assert response.status_code == 404

    rows = raw(
        "SELECT outcome FROM audit_events WHERE action = ? AND record_id = ?",
        ("assessment.read", assessment_id),
    )
    assert ("denied_or_missing",) in [tuple(row) for row in rows]



# --------------------------------------------------------------------------- review findings (PR #96)


def _content_hash(value) -> str:
    import hashlib
    import json

    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _scored_draft(act, sub, *, item9=0, total=11, payload=None):
    """Create a draft for a fresh synthetic client and score one PHQ-9 into it. Returns (assessment_id, entry)."""
    act(sub, "clinician")
    created_client = client.post("/v1/clients", json={"display_code": "SYN-SCORE-FIND"})
    assert created_client.status_code == 201, created_client.text
    created = client.post(
        "/v1/assessments",
        json={"client_id": created_client.json()["id"], "form_id": "whole_person_initial", "form_version": "v2.6",
              "payload": payload if payload is not None else {"presenting_problem": "Synthetic finding test"}},
    )
    assert created.status_code == 201, created.text
    assessment_id = created.json()["id"]
    if total is None:
        return assessment_id, None
    scored = client.post(f"/v1/scoring/assessments/{assessment_id}/phq9",
                         json={"responses": answers("phq9", 9, total, item9=item9)})
    assert scored.status_code == 200, scored.text
    return assessment_id, scored.json()["measure_result"]


def test_put_cannot_alter_or_remove_server_scored_results(backend, act, on, raw):
    assessment_id, entry = _scored_draft(act, "clin-score-tamper")
    stored = client.get(f"/v1/assessments/{assessment_id}").json()
    revision = stored["revision"]

    def put(payload):
        return client.put(f"/v1/assessments/{assessment_id}", json={"payload": payload, "revision": revision})

    forged = json.loads(json.dumps(stored["payload"]))
    forged["clinical_measure_results"][0]["result"].update(total=2, severity_band="none-minimal", flags=[])
    forged["clinical_measure_results"][0]["scored_by"] = "someone-else"
    assert put(forged).status_code == 409

    removed = {k: v for k, v in stored["payload"].items() if k != "clinical_measure_results"}
    assert put(removed).status_code == 409
    assert put({**stored["payload"], "clinical_measure_results": []}).status_code == 409

    injected = json.loads(json.dumps(stored["payload"]))
    injected["clinical_measure_results"].append({**entry, "result_id": "client-made"})
    assert put(injected).status_code == 409

    after = client.get(f"/v1/assessments/{assessment_id}").json()
    assert after["revision"] == revision
    assert after["payload"]["clinical_measure_results"] == [entry]
    outcomes = [r[0] for r in raw("SELECT outcome FROM audit_events WHERE action = ? AND record_id = ?",
                                  ("assessment.edit", assessment_id))]
    assert outcomes.count("rejected_measure_results") == 4

    # Ordinary edits that carry the stored results unchanged still work.
    edited = put({**stored["payload"], "presenting_problem": "Synthetic edit"})
    assert edited.status_code == 200, edited.text


def test_scoring_audit_event_carries_result_hash(backend, act, on, raw):
    assessment_id, entry = _scored_draft(act, "clin-score-hash")
    rows = raw("SELECT content_hash FROM audit_events WHERE action = ? AND record_id = ?",
               ("scoring.phq9", assessment_id))
    assert [r[0] for r in rows] == [_content_hash(entry)]


def test_submit_rejects_measure_results_not_written_by_scoring_route(backend, act, on, raw):
    forged_entry = {
        "result_id": "00000000-0000-4000-8000-000000000000", "instrument_id": "phq9",
        "instrument_version": "PHQ-9 (2001)", "responses": answers("phq9", 9, 2),
        "result": {"instrument": "phq9", "total": 2, "severity_band": "none-minimal", "flags": []},
        "scored_by": "clin-score-forge", "scored_at": "2026-12-01T00:00:00+00:00",
    }
    assessment_id, _ = _scored_draft(
        act, "clin-score-forge", total=None,
        payload={"presenting_problem": "Synthetic", "clinical_measure_results": [forged_entry]},
    )
    response = client.post(f"/v1/assessments/{assessment_id}/submit", json={})
    assert response.status_code == 409, response.text
    assert client.get(f"/v1/assessments/{assessment_id}").json()["state"] == "draft"
    rows = raw("SELECT outcome FROM audit_events WHERE action = ? AND record_id = ?",
               ("assessment.submit", assessment_id))
    assert ("rejected_unverified_measure_result",) in [tuple(r) for r in rows]


def test_amended_version_may_carry_parent_scores_unchanged(backend, act, on, open_review_pool):
    assessment_id, entry = _scored_draft(act, "clin-score-amend")
    stored = client.get(f"/v1/assessments/{assessment_id}").json()
    assert client.post(f"/v1/assessments/{assessment_id}/submit", json={}).status_code == 200
    act("rev-score-amend", "reviewer")
    assert client.post(f"/v1/assessments/{assessment_id}/start-review").status_code == 200
    signed = client.post(f"/v1/assessments/{assessment_id}/sign-off",
                         json={"content_hash": _content_hash(stored["payload"])})
    assert signed.status_code == 200, signed.text
    act("clin-score-amend", "clinician")
    amended = client.post(f"/v1/assessments/{assessment_id}/amendments",
                          json={"payload": stored["payload"], "reason": "Synthetic correction."})
    assert amended.status_code == 201, amended.text
    submitted = client.post(f"/v1/assessments/{amended.json()['id']}/submit", json={})
    assert submitted.status_code == 200, submitted.text


def test_phq9_item9_positive_raises_server_derived_safety_flag(backend, act, on, raw, open_review_pool):
    assessment_id, entry = _scored_draft(act, "clin-score-item9", item9=1, total=6)
    assert entry["result"]["flags"] == ["clinician_review_required:phq9_9"]
    # The client omits the flag entirely; the server must still raise it.
    submitted = client.post(f"/v1/assessments/{assessment_id}/submit", json={"safety_flags": ["synthetic_other"]})
    assert submitted.status_code == 200, submitted.text
    flags = client.get(f"/v1/assessments/{assessment_id}/safety-flags").json()
    assert sorted(f["code"] for f in flags) == ["clinician_review_required:phq9_9", "synthetic_other"]
    act("rev-score-item9", "reviewer")
    assert client.post(f"/v1/assessments/{assessment_id}/start-review").status_code == 409
    rows = raw("SELECT outcome FROM audit_events WHERE action = ?", ("safety_flag.raise",))
    assert ("ok_derived_from_measure_result",) in [tuple(r) for r in rows]


def test_failed_record_bound_scoring_attempts_are_audited(backend, act, on, raw, monkeypatch):
    assessment_id, _ = _scored_draft(act, "clin-score-fail", total=None)
    bad = client.post(f"/v1/scoring/assessments/{assessment_id}/phq9", json={"responses": {"phq9_1": 9}})
    assert bad.status_code == 422
    unknown = client.post(f"/v1/scoring/assessments/{assessment_id}/asrs5", json={"responses": {}})
    assert unknown.status_code == 422
    monkeypatch.setenv("STN_ACTIVE_INSTRUMENTS", "gad7")
    inactive = client.post(f"/v1/scoring/assessments/{assessment_id}/phq9", json={"responses": {}})
    assert inactive.status_code == 503
    rows = raw("SELECT action, outcome FROM audit_events WHERE record_id = ? AND action = ?",
               (assessment_id, "scoring.attempt"))
    assert sorted(r[1] for r in rows) == [
        "rejected_instrument_inactive", "rejected_invalid_responses", "rejected_invalid_responses"]
