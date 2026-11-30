# Development handover

**Updated:** 1 December 2026 (NZDT)  
**Current main:** 8ac1efd48bc54a80e35d640808bb8fe4051085c2  
**Release boundary:** private/non-production engineering only; no identifiable client data; no clinical production release.

## 1. Reconciled GitHub state

- Merged: #59 (Stage 1 security remediation), #60 (G01–G13 release gates), #63 (clinician registration host allow-list fail-closed hardening), #73 (security policy), #74 (Android CI Maven 429 remediation).
- Superseded PRs closed: #52, #62, #64, #66, #67, #68, #69, #70, #71, #72. Their relevant code is present in the integration/phase-3.1 history on main; closure comments explain this.
- No open application PRs were found at the time of this handover.
- Website Pages deployment succeeded on 28 November. Website PRs #14, #22 and #23 are merged. External DNS/TLS/redirect verification remains open.

Do not reopen or merge superseded PRs. Start new work from current main and create a focused branch/PR.

## 2. CI and test checkpoint

- PR #74: five checks passed before merge.
- PR #63: eleven checks passed before merge.
- On main 8ac1efd..., infrastructure validation and static quality passed; verification, API foundation and Flutter web validation were still running at the time checked. Recheck latest workflow runs before relying on them.
- Previous development stack reported 500 passed, 4 skipped; this is historical evidence, not a substitute for the latest main run.

Expected repository checks:
- Backend pytest with PostgreSQL 16 and Redis enabled.
- node tests/*.test.js
- python tools/static_quality_check.py
- python tools/check_workflow_security.py
- python tools/prototype_strict_csp.py --check
- python tools/export_crisis_resources.py --check
- Bicep build and lint.

## 3. Immediate engineering sequence

1. Client portal: implement same-origin web UI and missing API routes. Existing contract: docs/architecture/CLIENT-PORTAL-API.md. Existing routes include invitation claim, account status, acknowledgements and own assessment metadata. Do not assume profile, client-document, questionnaire or care-plan endpoints exist; verify and implement with tests before UI calls them.
2. Clinician portal: web UI for client records, assessment review, safety flags/escalations, registration status, care plans and sign-off, respecting existing role/MFA/tenant checks.
3. Administrator portal: web UI for account status, clinician registration attestation, privacy lifecycle and notification outbox metadata. Admin must not access clinical content.
4. Flutter: port crisis resources to a native widget, wire client sign-in only after client identity flows are verified, and run Android/device UAT. Default build remains offline/demo.
5. Identity: choose and implement Entra event-relay or approved token-claim design. Live Entra integration is not verified. Identity-event endpoint requires signed provider events and a dedicated audience.
6. Notifications: implement approved provider adapter only after sender domain/provider/roster are authorised; keep disabled by default.
7. Assessment persistence and scoring: persist only approved/versioned content and results. Keep PHQ-9/GAD-7 inactive until clinical approval. Do not invent or reproduce unlicensed instruments.
8. Operations: deploy non-production staging only after owner authorisation; test migration, monitoring, backup/restore, audit export and rollback.
9. Release dossier: gather version-specific evidence for G01–G13. Do not populate evidence with assertions or synthetic test results for clinical/operational gates.

## 4. Owner/external dependencies

- Application repository visibility: still public; owner must change it to private.
- Azure subscription, Entra tenant/app registrations, managed database, Key Vault and sender/provider credentials: not confirmed available or deployed.
- DNS/registrar and GitHub Pages settings: independent verification required.
- Named privacy officer and approved privacy notice/PIA: outstanding.
- Registered NZ clinical lead decisions D-SAFE-01..06, instrument permissions and clinical approvals: outstanding.
- Independent penetration tester and operational restore drill: outstanding.

## 5. Safety and release constraints

- Synthetic data only. Never put real client data in repository, tests, CI or prototypes.
- No production secrets, signing keys or credentials in source control or chat.
- Do not activate instrument scoring or crisis rules without required clinical approval.
- Do not describe STN as an emergency service or imply 24/7 monitoring.
- Do not deploy, publish a clinical portal or enable identifiable-client processing without mandatory gates and owner authorisation.
- Keep the public website repository separate from the clinical application repository.

## 6. Session reporting

For each implementation batch record changed files, commit, PR, exact tests executed and outcomes, known limitations, owner/clinical dependencies and next highest-priority task. Do not repeat repository-wide discovery when this handover and current GitHub state are sufficient.
