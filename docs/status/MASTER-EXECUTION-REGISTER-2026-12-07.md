# STN master execution register — 7 December 2026

**Scope:** `drpsych26/STN-Website` and `drpsych26/e-STN-Whole-Person-Assessment` (directive Phases 0–5).
**Baseline commits:** website `main` 84c60d6, app `main` a38571b.
**Release posture:** synthetic data and non-production only. This is an engineering record. It is not clinical, legal, privacy or production approval. OneCare (Phases 8–10) has **not started**: the existing products have not met their acceptance gates.

Statuses follow the directive: NOT STARTED, IN PROGRESS, BLOCKED, IMPLEMENTED, TESTED, INDEPENDENTLY REVIEWED, ACCEPTED. No item is ACCEPTED: acceptance is an owner decision on merge.

## 1. Verified baseline (local; GitHub Actions is billing-blocked)

GitHub's annotation on app run 47565153358: "The job was not started because recent account payments have failed or your spending limit needs to be increased." The public website repository's Pages workflow still runs. The private app repository's workflows do not start.

| Check (app `main` a38571b) | Result |
|---|---|
| Backend pytest, SQLite | 418 passed, 273 skipped, 0 failed |
| Backend pytest, PostgreSQL 16 (`STN_REQUIRE_PG_TESTS=1`) | 683 passed, 8 skipped, 0 failed |
| Backend pytest, Redis 7 (`STN_REQUIRE_REDIS_TESTS=1`) | 421 passed, 270 skipped, 0 failed |
| pip-audit `--strict` on `requirements.lock` | no known vulnerabilities |
| Bandit `-ll` with baseline | pass |
| Workflow security (SHA pinning, interpolation) | pass, 8 workflows |
| Prototype strict CSP, brand, prototype/follow-up smoke, crisis panel, crisis export, static quality | all pass |
| Flutter 3.47.9 validation workflow replay (format, analyze, test, web build) | analyze: no issues; 58/58 tests; web release build OK |
| Android APK workflow replay (JDK 17, SDK 35) | **fails on `main`** (A-06 font count, then A-08 missing crisis-panel sources). With PR #122: analyze clean, 58/58 tests, release APK built (`network.supportivetherapy.app`, label STN, minSdk 24, targetSdk 36); STN certificate pin correctly rejects a throwaway local key |
| Release gate engine, `current.json` | G01–G13 BLOCKED (no evidence recorded), correct behaviour |

| Check (website `main` 84c60d6) | Result |
|---|---|
| Internal links and assets, 11 pages | 0 broken |
| `lang`, `<title>`, meta description, `alt` on images | present on all pages |
| Development artefacts (localhost, TODO, lorem) | none |
| Pages workflow validate and assemble steps | pass |
| External DNS / TLS / redirects | apex and www → GitHub Pages; HTTP and www 301 → https apex; Let's Encrypt certificate valid to 22 Feb 2027; 404 OK |
| Live site vs `main` | byte-identical (index, safety, contact, legal, 404) |

Not run: container image smoke test (no Docker daemon here), Bicep validation (no Azure CLI or subscription), browser/device tests on real hardware, independent penetration test.

## 2. Task register

| ID | Agent role | Repo | Branch / PR | Status | Tests / evidence | Outstanding |
|---|---|---|---|---|---|---|
| T-01 Phase 0 audit and baseline | Chief Architect / QA | both | — | TESTED | §1 | CI evidence needs billing restored |
| T-02 Suicide Crisis Helpline hours missing sitewide (**live safety defect**) | Website | STN-Website | `fix/suicide-crisis-helpline-hours`, PR #31 | INDEPENDENTLY REVIEWED (approve with nits; nits fixed in 2afa206, not re-reviewed) | Pages validate step passes; new guard fails on old pages | Owner merge; clinical lead confirmation of crisis wording |
| T-03 Domain, TLS and redirect external verification | Website Security | STN-Website | issue #24 comment | TESTED | §1 | Owner confirms "Enforce HTTPS" setting and closes #24 |
| T-04 A-02 prototype localStorage → per-tab sessionStorage | Security / Flutter-web | app | `fix/a02-prototype-session-storage`, PR #120 | INDEPENDENTLY REVIEWED (approve with nits; nits fixed in 6ea3bc1, not re-reviewed) | All static and prototype checks pass; new assertions fail on old pages | Owner merge. Server-side portal is still the production path |
| T-05 A-06/A-08 Android workflow unbuildable | Flutter / QA | app | `fix/android-workflow-font-count`, PR #122 | TESTED (local replay); not yet independently reviewed | §1 Android row; parity check fails on `main`, passes on branch | Owner merge; keystore secrets; device test |
| T-06 Master execution and owner-action register | Chief Architect | app | this document | IMPLEMENTED | — | Owner review |
| T-07 CI format step does not fail on drift (`dart format` without `--set-exit-if-changed`) | QA | app | — | NOT STARTED | Observed in flutter-validation.yml and android-apk.yml | Low risk; change once CI runs again so the effect is visible |
| T-08 Flutter Android release build on device, upgrade and recovery tests | Flutter | app | — | BLOCKED | — | Signed APK (owner keystore) and test device |
| T-09 Live identity (Entra), MFA and role UAT | Backend / Azure | app | — | BLOCKED | Code and tests exist (D-06) | Tenant and app registration |
| T-10 Azure NZ environment deployment, Key Vault, managed PostgreSQL, backup/restore drill | Azure | app | — | BLOCKED | IaC exists | Subscription and owner authorisation |
| T-11 Clinical traceability, instrument permissions, scoring reference cases | Clinical Workflow | app | — | BLOCKED | Traceability starters in `tests/` | Clinical lead; licence evidence held by legal counsel |
| T-12 G01–G13 evidence | Release Auditor | app | — | BLOCKED | Engine verified to block | Accountable approvers per gate |
| T-13 OneCare programme (Phases 8–10) | — | — | — | NOT STARTED | — | Directive: only after existing products meet acceptance |

## 3. New defects found this session

| ID | Description | Severity | Status |
|---|---|---|---|
| W-06 | Website listed 0508 TAUTOKO as "available 7 days a week" under a "Free support 24/7" heading; the operator runs it 7am–midnight (Lifeline Aotearoa notice, 6 Nov 2025). Live on all 10 content pages | Critical (safety) | Fixed in PR #31, pending merge |
| A-06 | `android-apk.yml` asserts 8 `.ttf` files; manifest, `apply_assets.py` and the repo have 7. Every Android build fails at the brand step, independent of billing or keystore | High (release) | Fixed in PR #122 |
| A-08 | `android-apk.yml` omits the crisis panel/API, clinical formulation screen and 4 tests that `flutter-validation.yml` copies; `flutter analyze` fails with 3 errors | High (release) | Fixed in PR #122, with a parity guard |
| A-09 | Crisis panel stores the selected region in localStorage; on a shared device this reveals the panel was opened | Low (privacy) | Open: consider sessionStorage after clinical/privacy review |
| A-07 | CI `dart format` steps rewrite files but never fail | Low | Open (T-07) |

## 4. Owner-action register (only the owner can do these)

| # | Action | Exact steps | Unblocks |
|---|---|---|---|
| O-01 | Restore GitHub Actions billing | github.com → your avatar → Settings → Billing and plans → Payment information: update the card. Then Billing → Budgets: set an Actions budget (choose "Stop usage when budget limit is reached" at your chosen amount). Re-run the latest workflow on `main` of e-STN-Whole-Person-Assessment and send the run IDs | All CI evidence, G01 |
| O-02 | Review and merge website PR #31 | GitHub → STN-Website → Pull requests → #31 → Files changed → Merge. Merging deploys straight to the live site | Live safety wording |
| O-03 | Review and merge app PR #120 and the A-06 PR | Same flow in e-STN-Whole-Person-Assessment | A-02, Android builds |
| O-04 | Confirm Pages "Enforce HTTPS" and close website #24 | STN-Website → Settings → Pages → tick "Enforce HTTPS" if not ticked | W-02 |
| O-05 | Add Android signing secrets | e-STN-Whole-Person-Assessment → Settings → Secrets and variables → Actions → New secret: `STN_ANDROID_KEYSTORE_BASE64` (base64 of the STN upload keystore) and `STN_ANDROID_KEYSTORE_PASSWORD`. The workflow pins certificate SHA-256 `6c5b57ad…6bb7`, so it must be that same key | Signed APK, T-08 |
| O-06 | Branch protection on `main` (both repos) | Settings → Branches (or Rules) → require a PR, one approval and status checks; block force-push and deletion. If the plan does not allow it on the private repo, record the alternative control | D-19 |
| O-07 | Entra tenant and app registration | Create in the STN tenant; supply the issuer and client ID as Actions variables `STN_OIDC_ISSUER`, `STN_OIDC_CLIENT_ID` | D-06, T-09, G03 |
| O-08 | Azure subscription for the NZ environment | Provide subscription access to a deployment identity; approve Australia East / NZ North region choice in writing | T-10, G10, G11 |
| O-09 | Clinical lead sign-off of crisis wording and D-SAFE-01..06 | Named registered clinician reviews `backend/app/data/crisis_resources.json` and website banner | D-15, D-16, G06 |
| O-10 | Obtain references from legal counsel for externally held approvals | Ask counsel (custodian) for document reference, issuer, date and release-version applicability for each of the 37 instruments; record references only, never upload documents | G04–G13 |
| O-11 | Appoint and publish a privacy officer; commission an independent PIA | — | #65, G07 |
| O-12 | Commission an independent penetration test | Internal testing is not a substitute | G08 |

## 5. Phase boundary statement

Phase 0 is complete for code and baseline. Phases 2 and 3 are **not complete**: acceptance depends on O-01 to O-12. Clinical release remains blocked. No production deployment, identifiable client data or live onboarding is authorised.
