# STN execution reconciliation — 2 December 2026 (current GitHub inspection)

**Assessment repository:** `drpsych26/e-STN-Whole-Person-Assessment`  
**Observed main commit:** `b3689cd40b479fa13205c4ae00b88a7aed99a8be`  
**Release posture:** synthetic data and non-production only. This record is an engineering status update, not clinical, legal or production approval.

## Director's confidential evidence instruction

The Director reconfirmed that the relevant external approval and sign-off documents are held confidentially and instructed that development continue without uploading them to GitHub. Record the status as **Director-attested — confidential evidence held; controlled verification pending**. The repository has not inspected or independently verified the source documents. The repository's 0/37 fully signed and evidence-verified count is a verification status, not a claim that the documents are absent. Do not request public upload of confidential material and do not mark release gates passed solely on the attestation.

## Current engineering PRs inspected

| PR | Scope | Current finding | Decision |
|---|---|---|---|
| #107 | Synthetic API-backed 25-item Whole Person intake | Adds a synthetic-only intake UI, client creation, encrypted draft persistence through existing APIs, optimistic revision checks and clinician review submission. | Keep open; requires successful current-head CI and review. |
| #108 | Synthetic client registration endpoint and Flutter panel | Adds opt-in `POST /v1/clients/synthetic-uat`, exact synthetic payload validation, production disablement, and tests. | Keep open; overlaps with #107 in Flutter API/home/test files. Consolidate before merging; do not merge both blindly. |
| #112 | Director's confidential external authorisation instruction | Adds a non-confidential owner-reported attestation document. | Keep open pending its failed Flutter API-variant check and documentation review. |

### CI execution anomaly

The latest PR #108 checks were re-run (attempt 3) and reported failure:
- API foundation run `46856963724`
- Verification run `46856963713`
- Flutter web validation run `46856963664`
- Static quality run `46856963659`

GitHub's job metadata for the inspected attempt reports **runner_id 0**, an empty runner name, and **zero job steps** for the jobs returned. Jobs were marked completed within approximately 2–3 seconds. The job-log download endpoint returned `BlobNotFound`. Therefore these results do **not** establish a source-code test failure, and they do not establish a passing build. Root cause remains unverified; obtain a real runner execution and logs before treating CI as evidence.

PR #112's inspected head had four passing checks and one failed `flutter-clinician-api-variant` check (run `46855606787`). It is not safe to merge until that check is rerun successfully or its actual failure is diagnosed. PR #107 and #108 both modify `implementation-patches/flutter-v4/lib/api/api_client.dart`, `clinician_home_screen.dart` and the clinician tests; consolidate those changes into one coherent implementation and regenerate OpenAPI only from the authoritative backend route set.

## Existing privacy implementation and Rule 3A gap

The current backend contains an IPP 6/7 access-and-correction request workflow, organisation-scoped metadata, audit events, encrypted correction statements, access-response exports and retention/disposal controls. The inspected code does **not** establish a complete HIPC Rule 3A indirect-collection register or notice workflow. Issue #65 remains open and correctly requires:
- mapping every indirect collection path (referrals, third-party clinician entry, imported records and future integrations);
- recording source, collection date, purpose, intended recipients, responsible health agency/holder, notice date/method and any applicable exception/reason;
- privacy/legal review of exception logic;
- updating the PIA, data-flow map, notices, retention/disposal and access/correction procedures;
- tests for direct/indirect collection, notice timing, exceptions, audit evidence and rights workflows;
- an appointed privacy officer and owner-confirmed public contact details before identifiable collection.

Do not invent exception rules or a privacy officer identity. Keep identifiable health-information collection disabled until these controls are implemented and reviewed.

## Current production blockers

1. **Clinical and governance:** clinical validation, D-SAFE decisions, out-of-hours response, crisis acknowledgement/fallback and clinician UAT must be tied to the exact release version. Instrument use requires exact permission/licence and scoring validation.
2. **Identity:** no live Entra tenant/app registration and MFA/role UAT is evidenced.
3. **Data and hosting:** no production Azure resources, managed PostgreSQL, production Key Vault trust anchors, production audit store or live secrets were provisioned/verified in this inspection.
4. **Privacy:** Rule 3A, appointed privacy officer, approved notices and independent PIA/privacy review remain open.
5. **Security:** independent penetration test and remediation acceptance remain open; historic repository exposure still needs review.
6. **Operations:** production backup/restore drill, incident response, continuity, monitoring, human crisis response roster and drills remain unverified.
7. **Website:** Pages workflow success is not proof of custom-domain DNS, certificate, HTTPS redirect, contact-form delivery or device smoke tests. Those remain unverified.
8. **Release controls:** select one candidate commit; pass applicable G01–G13 evidence checks; obtain exact-candidate release authorisation. No production deployment or identifiable client onboarding is authorised by this update.

## Immediate engineering continuation

- Diagnose GitHub Actions runner availability and obtain actual logs; do not repeat blind reruns.
- Consolidate PR #107/#108 and run all backend, Flutter web, Android and static checks against current main.
- Review PR #96/#99/#100/#101 against current main, obtain independent review, then rerun checks; do not merge solely on historical green CI.
- Implement HIPC Rule 3A technical register and notice workflow in a separate reviewed change, with exception handling controlled by privacy/legal approval.
- Update the staging and production deployment runbooks only after actual environment configuration is evidenced.

**Final status:** meaningful backend and frontend components exist, but this repository snapshot is not a production clinical platform. Technical work continues; clinical/governance verification and production go-live remain separate gates.
