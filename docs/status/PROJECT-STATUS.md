> **CONTROLLING EVIDENCE STATUS — 2 DECEMBER 2026:** The current STN Master Status, Evidence Audit & Continuation Plan records **0 of 37** required governance, clinical, legal, privacy, security and operational instruments as fully signed and evidence-verified. This status supersedes any earlier owner-reported statements in this document that clinical validation, CR-01, D-SAFE decisions, instrument permissions or other external approvals are complete. Such statements are retained only as historical reports; they are not verified approvals and must not be used to pass a release gate. An item can be marked verified only after the underlying source, issuer, signature, approver credentials, scope, date and exact release-version applicability have been checked and recorded.
>
> **RELEASE RESTRICTION:** Synthetic data and non-production environments only. Do not process identifiable client health information, onboard live participants or authorise production clinical use until all applicable gates are independently verified and formally signed for one exact release candidate.

# STN project status (authoritative)

**Updated:** 1 December 2026, NZDT  
**Current main at reconciliation:** `11d5347d12241c43b01e556504a2a3126faf080b`  
**Development:** ACTIVE — engineering, testing and documentation may continue.  
**Release:** NOT AUTHORISED for identifiable client data, clinical production use, pilot use or production deployment. Synthetic data only.

This snapshot reconciles GitHub repository metadata, current mainline CI, open pull requests, the release-readiness register and the website deployment record. It does not claim live Azure, identity-provider, DNS, TLS, privacy or external clinical-evidence verification.

## 1. Repository and environment state

- The assessment repository is **PRIVATE** in current GitHub repository metadata as checked on 1 December 2026. Earlier public exposure remains a separate review item; changing visibility does not remove public history or copies.
- The STN-Website repository remains the separate public website repository.
- GitHub reports protected=false for main in both repositories. The website repository's rulesets endpoint returned an empty list; private assessment-repository ruleset inspection was unavailable on the current GitHub plan. Treat branch protection as an owner verification/configuration task; no repository settings were changed.
- No production clinical environment, live identity provider, production database or approved notification service is evidenced as deployed.
- Use synthetic data only. Do not place identifiable client or health information, production credentials, signing keys or confidential approval records in source control, issues, CI or chat.

## 2. Current mainline CI evidence

Current main is 9648dbe8bec2554b9a451c56be67ce1fe6f3c499. The four latest push-triggered workflows for this exact commit completed successfully:

| Workflow | Run | Result | Scope |
|---|---:|---|---|
| Static quality | 46563210032 | PASS | Workflow/action security, strict CSP, browser and follow-up regression tests, crisis-register drift, source syntax and synthetic UAT packaging |
| API foundation | 46563209938 | PASS | SQLite, Redis and PostgreSQL API tests; synthetic container/runtime checks; dependency/security scan; synthetic backup/restore test |
| Flutter web validation | 46563210204 | PASS | Source archive integrity, format, analysis, unit/widget tests and web build |
| Verification | 46563209934 | PASS | Prototype regression, default Android debug build and clinician API debug variant using synthetic configuration |

These are engineering checks. The synthetic CI backup/restore test is not a restore drill against a deployed target environment. Green CI does not pass any clinical, privacy, security, operational or production release gate.

## 3. Open application pull requests

All listed PRs are draft and unmerged.

| PR | Current state | Verification and review notes |
|---|---|---|
| #78 — Native Flutter crisis panel | Closed as superseded by merged PR #85. |
| #83 — Persist screening results in encrypted assessment records | Closed as stale-base; changes rebased into #88. |
| #84 — Duplicate scoring rebase | Closed; overlapping implementation and Stage 2 coverage regression not carried forward. |
| #85 — Integrate crisis support panel into Flutter navigation | Merged as `11d5347d12241c43b01e556504a2a3126faf080b`. | Static quality, Flutter web, prototype checks, Android debug build and clinician API variant all passed. Crisis register remains provisional; no automated risk classification, alerting or emergency dispatch was introduced. |
| #88 — Record-bound scoring and ownership check | Draft; latest-main rebase, head `9c23a19704a701bf6aaf74acb918e6cb02cc4ea9`. | API, static and verification workflows running; full CI required before merge. |
| #86 — Reconcile STN status, handover and release evidence | Draft; this documentation-only reconciliation | Updates the current PR/merge state and owner-confirmed external approval position. Required checks must pass on the latest documentation commit before merge. |

PR #88 leaves `STN_ACTIVE_INSTRUMENTS` empty by default. The owner confirms the instrument approvals are held externally; exact approved versions, permissions and scoring reference cases still need mapping to G05 for the release candidate. Do not activate instruments merely because CI is green.

## 4. Public website and custom domain

- Latest GitHub Pages deployment succeeded on 1 December 2026: run 46556836261, commit e23bf4b8f9b62e2c2beabd1af28e799bc4e72b9e. Both build and deploy jobs passed.
- Website issue #24 remains open. The deployment result confirms the GitHub Pages deployment job, not public DNS, certificate validity, HTTP-to-HTTPS redirection or live-page availability.
- The website README records the intended apex A records 185.199.108.153, 185.199.109.153, 185.199.110.153 and 185.199.111.153, with www CNAME to drpsych26.github.io. The repository's custom Actions publishing workflow requires the custom domain to be checked in GitHub Pages settings; the root CNAME file alone is not proof.
- No independently captured DNS answers, certificate details, redirect chain or desktop/mobile external test evidence is attached. Do not change registrar records without confirming the authoritative DNS zone and current GitHub Pages settings.

## 5. Clinical, privacy, security and operational dependencies

- The owner confirms that clinical validation and external clinical/governance/instrument/privacy/security/operational approvals are complete under controlled reference CR-01. This is recorded as owner-confirmed; the external signed artifacts are not copied into this repository. Technical implementation and exact-release-version evidence mapping remain.
- D-SAFE-01 through D-SAFE-06 are owner-reported as covered by the external approval package. The remaining tasks are to implement the approved decisions and verify out-of-hours handling, notification delivery, escalation timing, human response and disposal controls in the intended environment.
- The crisis resources register and panel remain provisional pending clinical approval and human verification of regional contacts. Notification sending remains disabled; there is no approved live provider, roster or response drill.
- PHQ-9 and GAD-7 scoring code exists but is inactive by default. Other listed instruments remain unimplemented pending permissions and approved versions. No threshold, severity band, risk classification or escalation rule is changed by this status update.
- Remaining production evidence includes client onboarding UI and UAT; live Entra/MFA/RBAC; production database and tenant isolation; privacy impact assessment and approved notices; independent penetration testing and residual-risk disposition; deployed backup/restore; approved Azure infrastructure and monitoring; clinician UAT; accessibility/cultural-safety review; and an exact-commit signed go/no-go.

## 6. G01–G13 release decision

release/evidence/current.json is empty. The evidence engine derives status from valid evidence for one exact release commit; no gate is to be marked passed manually. **G01–G13 remain BLOCKED.** The release-readiness register is the detailed gate-by-gate source of truth.

**Boundary:** Engineering implementation and successful synthetic CI do not constitute clinical approval, legal compliance, production deployment or authority to process identifiable health information.
