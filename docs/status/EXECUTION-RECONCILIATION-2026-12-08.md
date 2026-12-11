# STN execution reconciliation — 11 December 2026

**Scope:** `drpsych26/STN-Website` and `drpsych26/STN-Assessment-Application-`, plus the source files supplied for this session.  
**Purpose:** Update the engineering status from the 7 December register using GitHub repository state and follow-up checks completed on 11 December 2026.  
**Status:** Engineering work may continue in non-production branches. Synthetic data only. This record is not clinical, legal, privacy, security or production approval.

## 1. Current repository state

| Item | Verified state |
|---|---|
| Website repository | `drpsych26/STN-Website`, public, default branch `main` |
| Website main head inspected | `e190f71225d3066623c0216d4a56707bf4f29937` |
| App repository | `drpsych26/STN-Assessment-Application-`, public (renamed canonical repository; visibility intentionally changed by the Director), default branch `main` |
| App main head inspected | `65d878273035717a766906f0c2dd1dac7cd6e8ef` |
| Website safety-hours correction | PR #31 merged; current main contains the corrected wording |
| Website DNS/TLS tracking | Issue #24 is closed. The 7 December master register records DNS, TLS and redirects as tested; this session did not independently reproduce the external network check |
| App PRs merged since the previous owner-action register | #120, #121, #122 and #124 are merged; #123 is the 7 December execution register |
| App PRs currently open | #125, #126, #127, #128, #129, #130 and #131 at the time of this follow-up; #130 is this reconciliation document |
| GitHub Actions | Reruns on PRs #125, #126, #127, #129 and #131 were accepted but again failed before runner allocation with no recorded steps; see issue #115 |

## 2. Website checks completed in this session

The current `main` versions of all 11 public HTML pages were fetched from GitHub: home, about, approach, services, assessments, safety, legal, contact, support, partnerships and 404.

- All 10 content pages contain the corrected 0508 TAUTOKO operating window (7am to midnight, seven days a week) and direct people to 1737 outside those hours.
- The 404 page also states the 7am-to-midnight window and includes the 1737 fallback.
- The former wording that could imply the Suicide Crisis Helpline was available 24/7 was not found in the inspected pages.
- The Contact page form posts to FormSubmit for forwarding to `support@supportivetherapy.network`. No live test submission or delivery verification was performed.
- The contact page and legal notice state that the form is for general enquiries only and must not be used for clinical referrals, crisis information or health records.
- The privacy notice remains labelled as a draft. FormSubmit is a third-party processor; the public notice states its 30-day retention claim and that STN does not control its systems or international processing locations.
- The website continues to state that STN services are in development and are not accepting referrals.

**Website disposition:** The safety-hours source correction is merged. Do not treat the contact workflow as verified until a controlled test enquiry is sent and actual delivery is confirmed. Do not collect clinical or identifiable health information through this form.

## 3. App pull-request position

| PR | Scope | Current disposition / remaining evidence |
|---|---|---|
| #125 | Flutter formatting-drift guard | Open. A real GitHub Actions run is still required; current Actions billing block prevents it. |
| #126 | Crisis-panel region preference changed from persistent local storage to tab-scoped session storage | Open draft. Static/component checks are described in the PR, but the full regression suite has not run in CI. Crisis content remains provisional. |
| #127 | Clinician registration re-verification and adverse findings | Open. Human review required. PostgreSQL migration tests, Bandit and pip-audit were not run in the PR's recorded validation. The proposed 365-day re-verification interval is a governance choice requiring owner/clinical approval. |
| #128 | NZ/Australia jurisdiction-isolation design proposal | Open. Documentation only; not an approved architecture or deployment instruction. Australia service scope, region, recovery and legal/privacy decisions remain open. |
| #129 | Local CI runner to work around unavailable GitHub Actions | Open draft. Script syntax was inspected, but the PR itself states that end-to-end execution was not performed. Requires Git Bash, Node, Python 3 with PyYAML, Git and Flutter/Dart 3.47.9. |
| #131 | `actions/setup-node` update from 7.1.0 to 7.2.0 | Open. Both verification and static-quality reruns failed before runner allocation; no code test result is available. |

The app repository's current production gate remains **NOT CLINICALLY SIGNED OFF · NOT CLIENT READY · PRODUCTION GO-LIVE NOT AUTHORISED**. The repository records 0 of 37 governance, clinical, legal, privacy, security and operational instruments as fully signed and evidence-verified. The Director's separate statement that confidential approvals are held externally is recorded as owner-attested; the underlying documents have not been independently verified in the repository.

## 4. Engineering verification already recorded

The 7 December master execution register records local verification against app main `a38571b`: backend SQLite, PostgreSQL and Redis test suites; security/static checks; Flutter 3.47.9 analysis, 58 tests and web release build. It records Android APK validation failing on main for A-06/A-08 and passing on PR #122. PR #122 is now merged.

These are historical recorded results, not new test runs performed by this session. The current app main head includes the subsequent documentation/agent-instruction merges. GitHub Actions combined-status queries returned no status entries in this session; issue #115 explains that recent jobs fail before runner allocation. No CI pass is inferred from an empty status response.

## 5. Supplied source-file checks

The five supplied assessment HTML files were inspected locally. Four inline JavaScript blocks were extracted and parsed with Node.js; all four parsed successfully and no syntax failures were found.

This is a syntax-only check. It does not establish functional correctness, clinical validity, source fidelity, instrument permissions, privacy/security suitability or production readiness. The supplied Flutter MVP ZIP archives were inventoried; Flutter and Dart SDKs are not installed in this execution environment, so no Flutter build or test was run here.

## 6. Azure and AWS position

- The app repository contains Azure Bicep infrastructure and a production parameter file targeting New Zealand North. The production parameter file explicitly states that no production deployment workflow exists because the go-live gate is unsigned.
- The repository's deployment documentation says no Azure subscription/resources have been created by those repository changes. No Azure CLI, authenticated Azure session or subscription context was available in this session. No Azure resources were created or modified.
- AWS credits have not been verified. No AWS CLI or authenticated AWS session was available in this session. No AWS resources, model endpoints or billable services were created or invoked.
- Do not deploy the clinical backend, database, identity provider or any resource that could process real client information until the relevant privacy, security, clinical and operational gates are verified and signed.

## 7. Next engineering actions

1. Restore the GitHub Actions account billing/spending-limit condition, then rerun workflows on the current app main and open PR heads. Do not merge based on missing runner logs.
2. Review #125 and #126 after real CI runs; review #127 only after PostgreSQL migration tests and security scans are available and the 365-day policy is approved.
3. Keep #128 as a proposal until STN confirms the Australia service scope and the jurisdiction/privacy decisions.
4. Run #129's local validation on an authorised STN development machine with the documented toolchain; retain logs and artifacts. Do not treat script review as execution.
5. Complete Azure subscription/tenant ownership, budget, deployment identity and region decisions before running any infrastructure deployment.
6. Complete the controlled FormSubmit delivery test and retain evidence; keep the form general-enquiry-only.
7. Continue to block identifiable client data, live clinical onboarding and production clinical use until the exact release candidate has the required independent evidence and written approvals.

## 8. Release boundary

No production deployment, identifiable client health-information processing, live participant onboarding or clinical use is authorised by this reconciliation. Engineering progress, local test results and successful website deployment do not constitute clinical approval or a production go-live decision.


## 9. Follow-up verification — 11 December 2026

- The infrastructure repository PR #4 (owner-reported confidential external authorisation instruction) was squash-merged successfully. Infrastructure repository main now points to commit `3a81fca0785b24386a15872d075700eeaaf83b47`.
- Website repository main remains at `e190f71225d3066623c0216d4a56707bf4f29937`. The latest Pages deployment run inspected (run 47824765421) completed successfully. This confirms the GitHub Pages workflow, not live DNS, TLS, contact-form delivery or operational readiness.
- Assessment repository main remains at `65d878273035717a766906f0c2dd1dac7cd6e8ef`.
- GitHub Actions rerun requests were accepted for failed runs associated with PRs #125, #126, #127, #129 and #131. Replacement jobs again ended as failures without runner steps; the PR #131 verification and static-quality runs were also pre-runner failures and the dependent Flutter jobs were skipped. These are infrastructure/account-level execution failures, not test failures or passes.
- A follow-up was posted to issue #115 recording the rerun evidence and requesting resolution of the GitHub account billing/payment or Actions spending-limit restriction. The account owner must resolve this in GitHub billing/settings; this connector cannot change the account's payment method or spending limit.
- No application-code PR was merged. PR #125, #126, #127, #129 and #131 remain unverified until actual runner steps and logs are available. PR #128 remains an architecture proposal. The documentation-only PR #130 is updated by this follow-up; it does not authorise production use.
- The app's production gate remains unchanged: synthetic data and non-production environments only. Azure resources were not provisioned; no cloud credentials or subscription were available. No live clinical or client-data deployment was attempted.
