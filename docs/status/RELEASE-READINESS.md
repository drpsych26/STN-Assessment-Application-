# Release readiness

**Updated:** 1 December 2026  
**Status:** NOT APPROVED FOR IDENTIFIABLE CLIENT USE. All G01–G13 remain BLOCKED.

The evidence-validated release-gate engine (PR #60) is merged to main. It derives gate status from evidence for an exact candidate commit; status must never be set manually. release/evidence/current.json is currently empty, so every gate is correctly blocked.

| Gate | Domain | State | Evidence/dependency still required |
|---|---|---|---|
| G01 | Backend complete | BLOCKED | Select release candidate; completed current-main CI/test report; end-to-end integration evidence; defect disposition |
| G02 | Customer onboarding verified | BLOCKED | Client portal UI; implemented endpoint contract; live IdP UAT; invitation/activation and access tests |
| G03 | Authentication and permissions verified | BLOCKED | Live Entra tenant/app registrations; MFA/role configuration; security-lead review and production-like tests |
| G04 | Clinical workflows validated | BLOCKED | Approved assessment version; clinician UAT; clinical-lead approval tied to exact commit |
| G05 | Assessment scoring verified | BLOCKED | Instrument permissions, approved scoring reference cases and clinical activation decision; PHQ-9/GAD-7 remain inactive |
| G06 | Safety escalation verified | BLOCKED | D-SAFE-01..05 decisions; approved crisis wording and regional numbers; live notification provider; roster, timeout, fallback and human-response drills |
| G07 | Privacy review | BLOCKED | NZ-specific PIA/data-flow/hosting review; named privacy officer; approved notices, consent, retention and processor arrangements |
| G08 | Independent penetration test | BLOCKED | Independent external test, report, remediation and residual-risk acceptance |
| G09 | Critical/high defects closed | BLOCKED | Resolve repository exposure, website domain security, live identity/storage gaps and critical/high defect-register items |
| G10 | Backup and restore verified | BLOCKED | Deployed staging backup; real restore drill; recovery objectives and integrity evidence |
| G11 | Production infrastructure validated | BLOCKED | Owner-approved Azure subscription and environment; deploy, harden, monitor and verify; no live deployment currently evidenced |
| G12 | Clinical governance approval | BLOCKED | Registered NZ clinical lead approval for intended use, instruments, workflow, safety case and exact release version |
| G13 | Final release authorisation | BLOCKED | G01–G12 passed; owner-signed go/no-go for exact commit, build hashes, environment, scope and operating model |

## Verified engineering progress (not release approval)

- PR #59 and #60 are merged.
- PR #63 registration-host allow-list hardening is merged; eleven CI checks passed.
- PR #74 Android CI Maven 429 mitigation is merged; five CI checks passed.
- Security scanning (pip-audit and Bandit) is present in mainline history.
- Website Pages deployment succeeded on 28 November 2026; public DNS/TLS/redirect and live-page checks remain unverified.

## Release evidence rules

1. Evidence must name the exact candidate commit and gate.
2. Repository artifacts must exist and match their recorded SHA-256.
3. External confidential evidence must be stored in an approved controlled evidence store and referenced by HTTPS URL plus document SHA-256.
4. Approvals must identify approver, role, organisation and signed artifact. Clinical approvals require a registration identifier checked by a human.
5. G08 must be performed by an organisation independent of STN.
6. Synthetic CI evidence cannot substitute for clinical UAT, live identity, privacy review, penetration testing, operational drills or signed approvals.
7. G13 cannot pass until G01–G12 pass.

**No gate is approved by this document.** Technical readiness is not clinical readiness, legal compliance or permission to process identifiable health information.
