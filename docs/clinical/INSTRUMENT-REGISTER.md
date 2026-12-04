> **CONTROLLING EVIDENCE STATUS — 2 DECEMBER 2026:** The current STN Master Status, Evidence Audit & Continuation Plan records **0 of 37** required governance, clinical, legal, privacy, security and operational instruments as fully signed and evidence-verified. This status supersedes any earlier owner-reported statements in this document that clinical validation, CR-01, D-SAFE decisions, instrument permissions or other external approvals are complete. Such statements are retained only as historical reports; they are not verified approvals and must not be used to pass a release gate. An item can be marked verified only after the underlying source, issuer, signature, approver credentials, scope, date and exact release-version applicability have been checked and recorded.
>
> **RELEASE RESTRICTION:** Synthetic data and non-production environments only. Do not process identifiable client health information, onboard live participants or authorise production clinical use until all applicable gates are independently verified and formally signed for one exact release candidate.

# Assessment instrument register

**Status (1 Dec 2026):** server-side scoring is implemented for PHQ-9 and GAD-7 only. **No instrument is activated** (`STN_ACTIVE_INSTRUMENTS` is empty by default). The owner reports that required external approvals, including instrument approvals/permissions, are complete and held in controlled external records under private clinical reference CR-01. These permissions have not been independently verified in this repository. The repository currently implements scoring only for PHQ-9 and GAD-7; other listed instruments remain unimplemented. Exact approved versions, digital reproduction/scoring rights, permission evidence and scoring specifications must be indexed and checked before implementation or activation. This register is not a substitute for the external permissions.

| Instrument | Licence (verified 25 Nov 2026) | Scoring implemented | Notes |
|---|---|---|---|
| PHQ-9 | "No permission required to reproduce, translate, display or distribute" (PHQ Screeners) | Yes: total 0–27; bands at 5/10/15/20 (Kroenke, Spitzer & Williams 2001) | Item 9 above 0 → `clinician_review_required` flag (not a risk classification) |
| GAD-7 | Same statement (PHQ Screeners) | Yes: total 0–21; bands at 5/10/15 (Spitzer et al. 2006) | — |
| PCL-5 | To be confirmed (US National Center for PTSD) | No | — |
| ASRS-5 | Commercial-use terms to be confirmed | No | Flagged in STN's clinical principles |
| AUDIT-C | Licence and NZ version to be confirmed | No | The paper pilot found a shared-scale bug; each item needs its own options |
| DAST-10 | Commercial-use terms to be confirmed | No | Flagged in STN's clinical principles |
| K10 | Licence and NZ norms to be confirmed | No | — |
| WHODAS 2.0 | WHO permission required | No | — |
| C-SSRS | Licence and training requirements to be confirmed | No | — |

Engineering rules (`backend/app/scoring.py`, tests `test_scoring.py`):

- No item wording is stored in the scoring engine; items are ids only. Display text lives with the approved assessment content.
- Responses must be integers 0–3; anything else is refused.
- **Missing items: no total and no band** (no prorating). This is STN's conservative default, pending clinical approval, not a published rule.
- Every result carries the citation and the statement that it is a screening result, not a diagnosis.
- Scoring is stateless; each call writes an audit event (instrument and outcome only).

Tests check every band boundary against the published cut points (PHQ-9: 0, 4, 5, 9, 10, 14, 15, 19, 20, 27; GAD-7: 0, 4, 5, 9, 10, 14, 15, 21). These are synthetic worked examples, not a clinical validation study.

## Record-bound scoring API

The record-bound endpoint is `POST /v1/scoring/assessments/{assessment_id}/{instrument_id}`. It stores the supplied responses and the computed screening result in the encrypted payload of the owning clinician's draft assessment, increments the assessment revision, and records an instrument-specific audit event against that assessment. It refuses non-draft records and uses the existing optimistic revision check to prevent lost updates.

The legacy `POST /v1/scoring/{instrument_id}` endpoint remains stateless for compatibility. It must not be used as the production clinical-record workflow because it does not attach the result to a client assessment.

Record-bound persistence does not activate an instrument. `STN_ACTIVE_INSTRUMENTS` remains empty by default; activation is controlled separately by the approved release configuration and gate G05.
