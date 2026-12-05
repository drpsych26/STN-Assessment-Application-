> **CONTROLLING EVIDENCE STATUS — 2 DECEMBER 2026:** The Director has reconfirmed that relevant external approval and sign-off documents are held confidentially outside GitHub and has instructed that development continue without publishing those documents. Record this as **Director-attested — confidential evidence held; controlled verification pending**. The repository has not inspected or independently verified the underlying documents. The current audit records **0 of 37** required governance, clinical, legal, privacy, security and operational instruments as fully signed and evidence-verified. That count describes repository-controlled verification status; it must not be misrepresented as proof that the documents are absent or not held. No confidential source document is to be uploaded to this repository. Any verification must be performed through the authorised confidential evidence custodian and recorded by non-confidential reference, custodian, issuer, scope, date, hash and exact release-candidate applicability.
>
> **RELEASE RESTRICTION:** Synthetic data and non-production environments only. Do not process identifiable client health information, onboard live participants or authorise production clinical use until all applicable gates are independently verified and formally signed for one exact release candidate.

# Release readiness

**Updated:** 2 December 2026  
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

## Execution evidence update — 2 December 2026

This update supplements the 1 December record. It does not pass any release gate.

### Repository and review evidence

- The current assessment repository `main` commit after the execution reconciliation merge is `1f51358c067f12712e387193ef49adce2de2555b`.
- PR #93 (execution reconciliation) was merged as commit `1f51358c067f12712e387193ef49adce2de2555b`. It records the 2 December evidence snapshot and is available at https://github.com/drpsych26/e-STN-Whole-Person-Assessment/pull/93.
- The current PR #90 head is `eb5f8b273466b1530646bffbcd96d77523cc23ad`. Five latest-head CI workflows passed: Flutter web validation (run 46598148488), infrastructure validation (46598148467), API foundation checks (46598148527), static quality checks (46598148442), and verification (46598148454).
- PR #90 remains open and was draft at inspection; no independent review submissions were recorded. It is not merged and is not part of main. Its record-bound scoring implementation must receive independent code review before merge.
- PR #90 keeps `STN_ACTIVE_INSTRUMENTS` empty by default and explicitly leaves activation subject to G05 evidence. This is the correct fail-closed posture; CI passing does not authorise instrument activation.
- The current main branch protection check returned `protected: false`; required status-check enforcement was off. This is an outstanding repository governance risk. The issue was recorded against production tracking issue #45. Do not infer that PR review protections are active.

### Website reconciliation

- The website main branch at inspection was `46804828508cd7b8c030d892029f700cb7f9618a`. The previously identified helpline branch `fix/helpline-hours-explicit-2026-12-01` had diverged (12 commits ahead, 2 behind). It was not merged.
- A direct comparison of the published `index.html`, `support.html` and `safety.html` showed the 7am–midnight Lifeline hours wording already present on main and the branch. The branch therefore must not be merged blindly; remaining differences are broader page/README edits and require separate review.
- The website repository `main` branch was reported unprotected. No settings change was made.
- The Pages deployment on 1 December remains the latest deployment evidence located. The public DNS, certificate served for the custom domain, HTTPS enforcement/redirect, contact form delivery and device-level smoke test have not been independently verified in this execution.

### Source-of-truth clarification

The uploaded `PRODUCTION-NZ-REQUIREMENTS.md` and `DEPLOYMENT-CHECKLIST.md` both distinguish a browser demonstration/staging build from a production clinical record system. The uploaded Flutter MVP v4 README describes v4 as an MVP scaffold and explicitly lists authentication, role-based access, audit trails, consent capture and instrument validation as production additions. Those source documents do not support classifying the Flutter v4 pack or static HTML build as a production clinical platform.

### Updated release decision

**Release classification remains Level 1/2 for the complete ecosystem, not Level 4 or Level 5.** Existing engineering components and CI checks are real, but production identity, managed database, live secrets/key management, deployed backend, end-to-end real-environment verification, production backup/restore, independent security test, clinician UAT and exact-candidate gate evidence are not demonstrated by the evidence inspected on 2 December. No production deployment was performed in this session.
