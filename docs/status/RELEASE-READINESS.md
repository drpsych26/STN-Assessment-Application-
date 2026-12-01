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
| G06 | Safety escalation verified | BLOCKED — implementation/operations evidence | Owner confirms D-SAFE-01..06 decisions are covered by the external approval package. Implement the approved crisis wording and escalation configuration; verify regional contacts; configure the approved live notification provider, roster, timeout/fallback and human-response drills in the target environment |
| G07 | Privacy review | BLOCKED — technical evidence mapping | Owner confirms the external privacy approval package, including D-SAFE-06, is complete. Index controlled NZ PIA/data-flow/hosting and processor records by reference and hash; verify implemented notices, consent, retention, access/correction and unresolved-escalation disposal controls against the approved scope |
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
- Main commit `9648dbe8bec2554b9a451c56be67ce1fe6f3c499` passed static quality, API foundation, Flutter web and verification. These synthetic engineering checks do not pass G01–G13.
- PR #85 crisis panel integration merged as `11d5347d12241c43b01e556504a2a3126faf080b` after all static, Flutter web, Android and clinician API CI checks passed. Crisis resources remain provisional; this merge did not enable alerting or dispatch.
- The single consolidated record-bound scoring change is PR #88, rebased onto that latest main. Head `9c23a19704a701bf6aaf74acb918e6cb02cc4ea9`; API foundation `46597774666`, static quality `46597774670`, and verification `46597774663` were running/queued at last inspection. It includes the ownership-before-scoring fix and synthetic regression test; no instrument is activated by default.

## Release evidence rules

1. Evidence must name the exact candidate commit and gate.
2. Repository artifacts must exist and match their recorded SHA-256.
3. External confidential evidence must be stored in an approved controlled evidence store and referenced by HTTPS URL plus document SHA-256.
4. Approvals must identify approver, role, organisation and signed artifact. Clinical approvals require a registration identifier checked by a human.
5. G08 must be performed by an organisation independent of STN.
6. Synthetic CI evidence cannot substitute for clinical UAT, live identity, privacy review, penetration testing, operational drills or signed approvals.
7. G13 cannot pass until G01–G12 pass.

## Approval status reconciliation — 1 December 2026

The owner confirms that all required external approvals—including clinical, governance, instrument, privacy, security and operational approvals—are complete and held in controlled external records (private reference CR-01). No confidential signed documents are copied into this repository. The remaining work is technical implementation, controlled evidence indexing by reference/hash, and mapping the approved scope and versions to the exact release candidate.

The CR-01 schedule and other external approval records remain in the controlled external store. G04 and G12 remain evidence-gated until references, hashes, scope and approved versions are mapped to the exact candidate. This is traceability and technical verification, not a request for new approval.

**No production gate is passed by this document.** Clinical approval does not replace privacy, security, identity, instrument permission, infrastructure, recovery, operational response or final release evidence.
