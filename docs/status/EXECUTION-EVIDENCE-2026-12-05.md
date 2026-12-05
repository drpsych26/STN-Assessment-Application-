# STN execution evidence — integration of open PRs, 5 December 2026

**Release posture: NOT CLINICALLY SIGNED OFF · NOT CLIENT READY · PRODUCTION GO-LIVE NOT AUTHORISED.** Synthetic data and non-production environments only. Passing tests are software evidence only; they are not clinical validation, a privacy assessment, a penetration test or production approval.

**External approval evidence:** DIRECTOR-DECLARED — EXISTING APPROVAL EVIDENCE HELD EXTERNALLY WITH LEGAL COUNSEL. Not inspected in this session. No document identifiers, dates, signatures or credentials are recorded here. `release/evidence/current.json` holds no verified evidence, so the release-gate engine reports every gate BLOCKED.

## 1. CI infrastructure finding (issue #115)

Every GitHub Actions job since 3 December 2026 fails before a runner is allocated. The check-run annotation reads: *"The job was not started because recent account payments have failed or your spending limit needs to be increased."* This is a GitHub billing block on the account, not a code defect. **Owner action:** GitHub → Settings → Billing & plans: fix the payment method or raise the Actions spending limit. Then re-run CI on this PR.

## 2. Local verification method

CI could not run, so the workflows were replayed locally step by step from `.github/workflows/*.yml`:

- Python 3.13, dependencies from `backend/pyproject.toml` extras `test,postgres,redis`
- PostgreSQL 16 (local cluster) via `STN_TEST_DATABASE_URL`; Redis via `STN_TEST_REDIS_URL`
- Flutter 3.47.9 stable (the version pinned in `flutter-validation.yml`)
- `pip-audit==2.10.1`, `bandit==1.9.4` (pinned as in `backend-api.yml`)

## 3. Results

| Tree | Backend tests (PostgreSQL + Redis) | Notes |
|---|---|---|
| `main` @ b3689cd | 527 passed, 0 failed, 4 skipped | Flutter web validation passes |
| PR #96 alone | 549 passed, 0 failed, 4 skipped | Bandit: 1 new B608 (false positive) |
| PR #99 alone | 543 passed, 0 failed, 4 skipped | |
| PR #100 alone | 549 passed, 0 failed, 4 skipped | |
| PR #101 alone | 573 passed, 0 failed, 5 skipped | |
| PR #107 alone | 527 passed, 0 failed, 4 skipped | Flutter: test does not compile (missing import) |
| PR #108 alone | 550 passed, 0 failed, 4 skipped | Flutter: breaks existing reviewer sign-off widget test |
| PR #116 alone | 557 passed, 0 failed, 4 skipped | Bandit: new B608 findings (false positives) |
| **Integration branch (all seven + fixes)** | **686 passed, 0 failed, 5 skipped; 93% line coverage** | See section 4 |

Integration branch, other workflow jobs replayed:

| Workflow / job | Result |
|---|---|
| `flutter-validation` / flutter-web-validation (format, analyze, 58 unit/widget tests, web release build) | PASS |
| `verification` / prototype-static-checks | PASS |
| `verification` / flutter-clinician-api-variant: analyze + tests | PASS |
| `verification` / flutter-clinician-api-variant: debug APK build | NOT RUN — no Android SDK in the verification environment |
| `backend-api` / security-scan: pip-audit (locked runtime deps) | PASS |
| `backend-api` / security-scan: Bandit (no new medium/high) | PASS after section 4 fix |
| `static-quality` (action SHA pinning, CSP, brand, regression, crisis-panel drift, JS syntax, ZIP integrity) | PASS |
| `release-gates` / readiness-report: gate engine tests + dashboard | PASS (dashboard: every gate BLOCKED, no evidence) |
| `release-gates` / release-decision | NOT APPLICABLE — manual dispatch with a named commit |
| `infra-validate` / deploy-workflow-guard | PASS |
| `infra-validate` / bicep, `backend-api` / container-image | NOT RUN — Azure CLI / Docker not available here |

The remaining 5 skips are environment-conditional tests (for example, tests that need a live identity provider).

## 4. Defects found and fixed on the integration branch

| # | Source | Defect | Fix |
|---|---|---|---|
| 1 | #107 × #108 | Merge conflict in `api_client.dart` and `clinician_api_test.dart` (both PRs append at the same point) | Kept both: #108's `createSyntheticUatClientRecord` and #107's `createClient` / `updateAssessment`, and both sets of tests |
| 2 | #107 | `clinician_screens_test.dart` uses `SyntheticInitialIntakeScreen` without importing it (static analysis error) | Added the import |
| 3 | #107 | Intake widget test never signs in, so every API write correctly fails with "Sign in again" | Test signs in through `AuthService.signIn()` before opening the screen |
| 4 | #107 | After the first (rejected) save, the rejection SnackBar covers the Save button and swallows the second tap | Test waits for the SnackBar to close |
| 5 | #107 | Test reaches fields that the lazy `ListView` has disposed off-screen (`ensureVisible` on an unbuilt widget) | `scrollUntilVisible` with an explicit scrollable, in both directions |
| 6 | #108 | Added a second `Scrollable` to the home screen, so the existing reviewer test's untargeted `scrollUntilVisible` became ambiguous ("Too many elements") | Targets `find.byType(Scrollable).first` |
| 7 | #96, #116 | Six Bandit B608 findings fail the security gate | Reviewed: all interpolate fixed module constants or `?` placeholder lists; every value is a bound parameter. Annotated `# nosec B608` with the reason, matching the existing convention in `relink_principals.py` |

No application logic, clinical content, thresholds, scoring, routing or safety behaviour was changed. Fixes 2–6 are test-harness corrections; fix 7 is annotation only.

## 5. Open design decision for the owner

#107 and #108 both add a way to create a synthetic client from Flutter:

- #108: `POST /v1/clients/synthetic-uat` — server enforces the fixed synthetic payload, marks the record synthetic, refuses later updates, and hides the route in production.
- #107: generic `POST /v1/clients` with a `SYNTH-` display code — the synthetic restriction is enforced in the Flutter UI only.

Both now work. #108's route is the stronger control because the server enforces it. Recommendation: move the #107 intake screen onto #108's route before any non-synthetic environment exists.

## 6. Still required before merge to `main`

- Fix the GitHub billing block and let CI run on this PR.
- Independent human code and security review of #96, #99, #100, #101, #108, #116 (as already recorded in `EXECUTION-UPDATE-2026-12-02.md`); registered-clinician review of #99's escalation workflow.
