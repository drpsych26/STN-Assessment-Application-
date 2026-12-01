# Release readiness

**Updated:** 1 December 2026  
**Status:** EXTERNAL APPROVALS OWNER-REPORTED; PRODUCTION GO-LIVE NOT VERIFIED. G01–G13 remain evidence-gated for the exact production candidate. The owner reports that required external clinical, governance, instrument, privacy, security and operational approvals are complete and held in controlled external records, including clinical sign-off reference CR-01. Their signed artifacts, scope and exact-version applicability have not been independently verified in this repository.

The evidence-validated release-gate engine (PR #60) is merged to main. It derives gate status from evidence for an exact candidate commit; status must never be set manually. `release/evidence/current.json` is currently empty. The owner reports external approvals are complete; the remaining work includes technical implementation/verification and independent indexing of the controlled evidence against the exact candidate. This register does not independently verify the external approvals.

| Gate | Domain | State | Evidence/dependency still required |
|---|---|---|---|
| G01 | Backend complete | BLOCKED | Select release candidate; completed current-main CI/test report; end-to-end integration evidence; defect disposition |
| G02 | Customer onboarding verified | BLOCKED | Client portal UI; implemented endpoint contract; live IdP UAT; invitation/activation and access tests |
| G03 | Authentication and permissions verified | BLOCKED | Live Entra tenant/app registrations; MFA/role configuration; security-lead review and production-like tests |
| G04 | Clinical workflows validated | BLOCKED — evidence mapping | Clinical validation owner-confirmed complete (private record CR-01); map approved assessment version and validation scope to exact candidate commit; complete clinician UAT and version-specific traceability |
| G05 | Assessment scoring verified | BLOCKED | Owner confirms instrument approvals/permissions are held externally; verify exact approved versions and scoring reference cases. PHQ-9/GAD-7 are implemented; other listed instruments are not implemented. |
| G06 | Safety escalation verified | BLOCKED | D-SAFE-01..05 decisions; approved crisis wording and regional numbers; live notification provider; roster, timeout, fallback and human-response drills |
| G07 | Privacy review | BLOCKED | Index the externally approved NZ PIA/data-flow/hosting and processor records; obtain privacy-officer and clinical-lead confirmation of D-SAFE-06 (record disposal remains blocked during unresolved escalations); verify implemented notices, consent, retention, access/correction and disposal workflows against the approved scope |
| G08 | Independent penetration test | BLOCKED | Index the independent external test report and verify all critical/high findings, remediation and residual-risk disposition against this candidate |
| G09 | Critical/high defects closed | BLOCKED | Review historical repository exposure after visibility was changed to private; verify main-branch review/status-check protections; resolve website domain security, live identity/storage gaps and critical/high defect-register items |
| G10 | Backup and restore verified | BLOCKED | Deployed staging backup; real restore drill; recovery objectives and integrity evidence |
| G11 | Production infrastructure validated | BLOCKED | Owner-approved Azure subscription and environment; deploy, harden, monitor and verify; no live deployment currently evidenced |
| G12 | Clinical governance approval | BLOCKED — evidence mapping | Owner confirms clinical governance approval is complete under private reference CR-01; index the signed scope, approver/registration verification, intended use, instruments, workflow and safety case against the exact release version |
| G13 | Final release authorisation | BLOCKED | G01–G12 passed; owner-signed go/no-go for exact commit, build hashes, environment, scope and operating model |

## Verified engineering progress (not release approval)

- PR #59 and #60 are merged.
- PR #63 registration-host allow-list hardening is merged; eleven CI checks passed.
- PR #74 Android CI Maven 429 mitigation is merged; five CI checks passed.
- Security scanning (pip-audit and Bandit) is present in mainline history.
- Website Pages deployment succeeded on 1 December 2026 (run 46556836261, commit e23bf4b8f9b62e2c2beabd1af28e799bc4e72b9e); public DNS/TLS/redirect and live-page checks remain unverified.
- Main commit 9648dbe8bec2554b9a451c56be67ce1fe6f3c499 passed static quality (46563210032), API foundation (46563209938), Flutter web (46563210204) and verification (46563209934). These synthetic engineering checks do not pass G01–G13.

## Release evidence rules

1. Evidence must name the exact candidate commit and gate.
2. Repository artifacts must exist and match their recorded SHA-256.
3. External confidential evidence must be stored in an approved controlled evidence store and referenced by HTTPS URL plus document SHA-256.
4. Approvals must identify approver, role, organisation and signed artifact. Clinical approvals require a registration identifier checked by a human.
5. G08 must be performed by an organisation independent of STN.
6. Synthetic CI evidence cannot substitute for clinical UAT, live identity, privacy review, penetration testing, operational drills or signed approvals.
7. G13 cannot pass until G01–G12 pass.

## Approval status reconciliation — 1 December 2026

The owner reports that all required external approvals—including clinical, governance, instrument, privacy, security and operational approvals—are complete and held in controlled external records (private reference CR-01). This repository does not contain the signed artifacts or independently verify their signatories, scope or exact-version applicability. The clinical release dossier records validation as owner-confirmed complete. Earlier status text is reconciled as follows: the owner reports that approvals exist, while independent verification and exact-release evidence mapping remain outstanding.

The CR-01 schedule and other external approval records are not in this repository. G04 and G12 therefore remain evidence-gated until the controlled records are indexed against the exact candidate version and their scope, conditions and approver details are verified. This is evidence traceability, not a request for new approval and not a claim that approval was never given.

**No production gate is passed by this document.** Clinical approval does not replace privacy, security, identity, instrument permission, infrastructure, recovery, operational response or final release evidence.
