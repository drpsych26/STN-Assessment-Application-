# STN project status (authoritative)

**Updated:** 1 December 2026, NZDT  
**Current main:** 9648dbe8bec2554b9a451c56be67ce1fe6f3c499  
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
| #78 — Add native Flutter crisis resources panel and tests | Draft; head 47dfcd958b580bcf37f73270e3ce0881506e1b46; based on earlier main 05aa8ccebc3e19c490e0ad62d269abd135f94aae | Static, Flutter web and verification runs 46536916365, 46536916654 and 46536916513 passed on that head. GitHub currently reports mergeable=false, and the branch is based on an earlier main. Existing review note identifies that the panel/API are not wired into the host app. Treat as component work only; #85 is the current navigation integration attempt. |
| #83 — Persist screening results in encrypted assessment records | Draft; head aec558c366145d0455a3d416982e803355c03f3c | All five PR workflows passed: static 46563541748, infrastructure 46563541651, Flutter web 46563541936, API foundation 46563541800 and verification 46563541792. Adds record-bound persistence, audit-transaction rollback coverage and Flutter API coverage. It does not change scoring thresholds or activate instruments. Human review remains required. |
| #84 — Rebase atomic record-bound scoring onto current main | Draft; head 6a02d9c2efd3488e39979aab8491d4da9c6cd481 | All five PR workflows passed: static 46563814201, infrastructure 46563813975, API foundation 46563814254, Flutter web 46563814346 and verification 46563814446. It overlaps #83. Its Flutter test diff replaces the existing Stage 2 assessment-creation regression test instead of adding a separate scoring test; this loses coverage that #83 preserves. A review note records this issue. Reconcile the duplicate before either scoring PR is merged. |
| #85 — Integrate crisis support panel into Flutter navigation | Draft; current head 1a04882111ea3dfd2decefaa9fa13ffd3096d04f | Static quality passed (46571386429). Flutter web validation passed (46571387280), including format, analysis, all 50 unit/widget tests and web build. Verification run 46571386267 was still in progress at this snapshot. Earlier runs exposed const-lint failures and a missing lib/api directory in the clinician API variant; the branch now includes those fixes plus a widget-test scroll correction. Do not call the PR fully verified until Android verification finishes. |
| #86 — Reconcile STN status, handover and release evidence | Draft; this documentation-only reconciliation | No product behaviour changes. Required checks must pass on the latest documentation commit before merge. |

PR #83 and #84 both leave STN_ACTIVE_INSTRUMENTS empty by default. PHQ-9/GAD-7 activation, instrument permissions and clinical use remain subject to G05 and authorised human approval. Do not merge either PR solely because CI is green.

## 4. Public website and custom domain

- Latest GitHub Pages deployment succeeded on 1 December 2026: run 46556836261, commit e23bf4b8f9b62e2c2beabd1af28e799bc4e72b9e. Both build and deploy jobs passed.
- Website issue #24 remains open. The deployment result confirms the GitHub Pages deployment job, not public DNS, certificate validity, HTTP-to-HTTPS redirection or live-page availability.
- The website README records the intended apex A records 185.199.108.153, 185.199.109.153, 185.199.110.153 and 185.199.111.153, with www CNAME to drpsych26.github.io. The repository's custom Actions publishing workflow requires the custom domain to be checked in GitHub Pages settings; the root CNAME file alone is not proof.
- No independently captured DNS answers, certificate details, redirect chain or desktop/mobile external test evidence is attached. Do not change registrar records without confirming the authoritative DNS zone and current GitHub Pages settings.

## 5. Clinical, privacy, security and operational dependencies

- The owner reports that clinical validation and external clinical/governance/instrument/privacy/security/operational approvals are complete under controlled reference CR-01. The signed artifacts, approver credentials, scope, conditions and exact-release-version mapping are not independently verified in this repository. Record this as owner-reported, not independently evidenced.
- D-SAFE-01 through D-SAFE-06 remain open in the clinical dependency register. The out-of-hours pathway, escalation tiers/windows, resolution codes, independent resolution review, trigger mapping and disposal policy remain decisions for the authorised clinical/privacy owners.
- The crisis resources register and panel remain provisional pending clinical approval and human verification of regional contacts. Notification sending remains disabled; there is no approved live provider, roster or response drill.
- PHQ-9 and GAD-7 scoring code exists but is inactive by default. Other listed instruments remain unimplemented pending permissions and approved versions. No threshold, severity band, risk classification or escalation rule is changed by this status update.
- Remaining production evidence includes client onboarding UI and UAT; live Entra/MFA/RBAC; production database and tenant isolation; privacy impact assessment and approved notices; independent penetration testing and residual-risk disposition; deployed backup/restore; approved Azure infrastructure and monitoring; clinician UAT; accessibility/cultural-safety review; and an exact-commit signed go/no-go.

## 6. G01–G13 release decision

release/evidence/current.json is empty. The evidence engine derives status from valid evidence for one exact release commit; no gate is to be marked passed manually. **G01–G13 remain BLOCKED.** The release-readiness register is the detailed gate-by-gate source of truth.

**Boundary:** Engineering implementation and successful synthetic CI do not constitute clinical approval, legal compliance, production deployment or authority to process identifiable health information.
