> **CONTROLLING EVIDENCE STATUS — 2 DECEMBER 2026:** The current STN Master Status, Evidence Audit & Continuation Plan records **0 of 37** required governance, clinical, legal, privacy, security and operational instruments as fully signed and evidence-verified. This status supersedes any earlier owner-reported statements in this document that clinical validation, CR-01, D-SAFE decisions, instrument permissions or other external approvals are complete. Such statements are retained only as historical reports; they are not verified approvals and must not be used to pass a release gate. An item can be marked verified only after the underlying source, issuer, signature, approver credentials, scope, date and exact release-version applicability have been checked and recorded.
>
> **RELEASE RESTRICTION:** Synthetic data and non-production environments only. Do not process identifiable client health information, onboard live participants or authorise production clinical use until all applicable gates are independently verified and formally signed for one exact release candidate.

# STN development handover

**Updated:** 1 December 2026 (NZDT)  
**Current main at reconciliation:** `11d5347d12241c43b01e556504a2a3126faf080b`  
**Operating boundary:** private/non-production engineering; synthetic data only; no identifiable client data or clinical production release.

## 1. Reconciled repository state

- Assessment repository metadata is PRIVATE as of 1 December 2026. Earlier public exposure remains a separate historical-exposure review; visibility change does not erase history.
- Website repository remains public and separate.
- Main branch metadata reports protected=false in both repositories. Website rulesets are empty; private assessment-repository rulesets could not be inspected on the current GitHub plan. Owner action: verify plan eligibility, then configure required PR reviews/status checks and disable force-push/deletion, or document an alternative control; no branch settings were changed.
- Current main static-quality, API foundation, Flutter web and verification workflows all passed on 9648dbe8bec2554b9a451c56be67ce1fe6f3c499:
  - Static quality: 46563210032
  - API foundation: 46563209938
  - Flutter web: 46563210204
  - Verification: 46563209934
- Website Pages deployment passed on 1 December: run 46556836261, commit e23bf4b8f9b62e2c2beabd1af28e799bc4e72b9e. Public DNS/TLS/redirect evidence remains outstanding; website issue #24 is open.

## 2. Active application pull requests

- **PR #78** was closed as superseded by the integrated crisis-support navigation change in PR #85, merged as `11d5347d12241c43b01e556504a2a3126faf080b`.
- **PR #88** record-bound scoring: draft, rebased on latest main; head `9c23a19704a701bf6aaf74acb918e6cb02cc4ea9`. Consolidates encrypted record-bound persistence, atomic audit, and ownership-before-scoring regression coverage while preserving Stage 2 tests. Current PR CI runs: verification `46597774663`, static quality `46597774670`, API foundation `46597774666` (in progress/queued at handover). Instruments remain inactive pending exact G05 evidence mapping.
- **PR #83** was closed because its head was based on the pre-crisis-panel main. Its changes were rebased into PR #88.
- **PR #85** crisis-support navigation was merged as `11d5347d12241c43b01e556504a2a3126faf080b` after static quality, Flutter web, prototype, Android debug and clinician API variant checks passed. Crisis content remains explicitly provisional; this merge did not introduce automated risk classification, alerting or dispatch.
- **PR #87** and **PR #84** were closed as superseded duplicates; the access-before-scoring fix and regression test are consolidated in PR #88.
- **PR #86** is this documentation reconciliation. It changes status and evidence documentation only; checks must pass on its latest head before merge.

## 3. Immediate engineering sequence

1. Complete PR #88 CI on the rebased latest-main head, inspect failures if any, and retain the ownership-before-scoring regression test. Keep instrument activation disabled until exact approved versions and scoring references are mapped to G05.
2. PR #83 is closed as stale-base; PR #88 is the single consolidated record-bound scoring change. Do not merge until all latest CI checks pass and its diff is reviewed.
3. Continue client portal implementation against docs/architecture/CLIENT-PORTAL-API.md. Verify every endpoint exists and is authorised before wiring UI; do not assume profile, document, questionnaire or care-plan routes exist.
4. Continue clinician and administrator web interfaces with role, MFA, organisation and record-level access controls. Admin access must not expose clinical content.
5. Implement identity-provider integration only after the owner supplies the approved Entra tenant/app registrations and chooses the signed event-relay or token-claim design.
6. Keep notification delivery disabled until provider, sender domain, approved roster, dispatch schedule, acknowledgement and fallback operations are authorised and tested.
7. Continue source-to-screen-to-rule-to-test-to-report traceability for the approved assessment version. Do not invent content, scoring, clinical thresholds or safety triggers.
8. Prepare non-production infrastructure only after owner authorisation; validate migrations, monitoring, backup/restore, audit export, key lifecycle and rollback using synthetic data.
9. Populate release/evidence/current.json only from real, attributable, version-specific evidence. Do not use synthetic CI, owner statements or documentation checkboxes as substitutes for clinical, privacy, security, operational or final-release approvals.

## 4. Human-owner and external dependencies

- Owner confirms clinical, governance, instrument, privacy, security and operational approvals are complete and held externally under CR-01. No new approval is being requested; the remaining action is controlled evidence indexing, scope/version mapping and technical implementation/verification.
- D-SAFE-01..06 are owner-reported as covered by the external approval package. Implement the approved decisions and verify operational controls, including unresolved-escalation disposal, against the exact release candidate.
- Privacy officer/legal reviewer: complete and evidence the NZ privacy assessment, data-flow/processor/cross-border review, privacy notice, access/correction, retention/disposal and breach response.
- Security lead and independent tester: complete independent penetration testing, remediate critical/high findings and record residual-risk acceptance.
- Operations/owner: confirm Azure subscription, Entra tenant, managed database, Key Vault, hosting, monitoring, notification provider and roster; perform a real target-environment restore drill.
- Website/domain owner: verify GitHub Pages custom-domain setting, authoritative DNS, TLS certificate, HTTPS enforcement and apex/www redirect chain; attach dated external evidence to website issue #24.

## 5. Safety and release constraints

- Synthetic data only. Never put client records or identifiable health information in repository, tests, CI, prototypes or chat.
- No production credentials, API keys, signing keys or secrets in source control.
- Do not activate PHQ-9/GAD-7 or implement other instruments for clinical use without verified permissions and the authorised G05 decision.
- Do not alter scoring thresholds, severity bands, safety triggers, escalation tiers or acknowledgement windows without authorised clinical decisions.
- Do not describe STN as an emergency service or imply continuous monitoring. Crisis resources remain provisional until clinical approval and human regional verification.
- Do not deploy, publish a clinical portal or enable identifiable-client processing until every applicable G01–G13 gate is supported by exact-version evidence and signed by the accountable owners.

## 6. Reporting standard

For each batch record exact files, commit SHA, PR, CI run IDs and outcomes, tests executed, known limitations, owner dependencies and next task. Distinguish repository evidence from owner-reported external approvals. Never mark G01–G13 passed by hand.
