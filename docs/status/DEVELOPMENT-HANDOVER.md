# STN development handover

**Updated:** 1 December 2026 (NZDT)  
**Current main:** 9648dbe8bec2554b9a451c56be67ce1fe6f3c499  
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

- **PR #78** is a draft component-only crisis panel/API change on an earlier base. Its three checks passed on its head, but the existing review note identifies that the panel is not wired into the app. Keep it separate from integration until #85 is verified; do not merge duplicate files blindly.
- **PR #83** record-bound scoring: draft, head aec558c366145d0455a3d416982e803355c03f3c; all five required workflows passed. Review its author/tenant checks, encrypted payload persistence, audit transaction rollback and retained Stage 2 API tests. Do not activate instruments or infer G05 approval.
- **PR #84** overlapping scoring rebase: draft, head 6a02d9c2efd3488e39979aab8491d4da9c6cd481; all five workflows passed. Its current diff replaces the existing Stage 2 assessment-creation test with the new scoring API test. A review comment records the coverage regression. Keep it open for reconciliation; do not merge both overlapping PRs.
- **PR #85** crisis-support navigation: draft, current head 1a04882111ea3dfd2decefaa9fa13ffd3096d04f. Static quality passed and Flutter web validation passed, including all 50 unit/widget tests and the web build. Android verification remains in progress. Earlier failures identified analyzer const issues, missing lib/api directory creation in the clinician API variant, and a widget test that assumed the MDD tile was already built in the viewport. Fixes are on the PR branch. Check the final verification result before calling it fully verified.
- **PR #86** is this documentation reconciliation. It changes status and evidence documentation only; required checks must pass on the latest documentation commit before merge.

## 3. Immediate engineering sequence

1. Complete PR #85 CI investigation on its latest head. Verify Flutter analysis, unit/widget tests, web build, default Android debug build and clinician API variant. Keep the crisis panel provisional; do not add service claims, escalation behaviour or live API configuration.
2. Prefer one reconciled record-bound scoring PR. PR #83 currently preserves the Stage 2 assessment-creation regression test while adding scoring coverage; resolve the overlap with #84 through review. Keep instrument activation empty and leave G05 to the authorised clinical owner.
3. Continue client portal implementation against docs/architecture/CLIENT-PORTAL-API.md. Verify every endpoint exists and is authorised before wiring UI; do not assume profile, document, questionnaire or care-plan routes exist.
4. Continue clinician and administrator web interfaces with role, MFA, organisation and record-level access controls. Admin access must not expose clinical content.
5. Implement identity-provider integration only after the owner supplies the approved Entra tenant/app registrations and chooses the signed event-relay or token-claim design.
6. Keep notification delivery disabled until provider, sender domain, approved roster, dispatch schedule, acknowledgement and fallback operations are authorised and tested.
7. Continue source-to-screen-to-rule-to-test-to-report traceability for the approved assessment version. Do not invent content, scoring, clinical thresholds or safety triggers.
8. Prepare non-production infrastructure only after owner authorisation; validate migrations, monitoring, backup/restore, audit export, key lifecycle and rollback using synthetic data.
9. Populate release/evidence/current.json only from real, attributable, version-specific evidence. Do not use synthetic CI, owner statements or documentation checkboxes as substitutes for clinical, privacy, security, operational or final-release approvals.

## 4. Human-owner and external dependencies

- Clinical lead and owner: map controlled CR-01 evidence to the exact candidate; resolve D-SAFE-01..05; approve instrument versions, permissions, scoring references and any activation decision.
- Clinical lead and privacy officer: resolve D-SAFE-06 and approve the record-disposal policy.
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
