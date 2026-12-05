# STN execution reconciliation — 6 December 2026

**Repository:** `drpsych26/e-STN-Whole-Person-Assessment`
**Main after integration:** `594f199e7744437be7f06f25289742aa58f4b3cb` (merge of PR #117)
**Release posture:** synthetic data and non-production only. This is an engineering status record, not clinical, legal, privacy or production approval.

## Supersedes

This record replaces the engineering-PR and CI sections of the 2 December 2026 reconciliation drafts in PRs #109, #110, #112 and #114. The Director's confidential-evidence instruction is already recorded on main by PR #111. The release-readiness and go-live-gate wording from PR #114 is carried into this change.

## Director's confidential evidence instruction

Status: **Director-attested — confidential evidence held externally with legal counsel; controlled verification pending.** The repository has not inspected the underlying documents. The 0 of 37 count is a repository verification count, not a statement that documents are absent. No confidential document is to be uploaded here. Specific references are to be obtained from the legal custodian; none are recorded or invented here.

## Engineering integration completed

PR #117 merged on 6 December 2026. It combines:

| PR | Scope |
|---|---|
| #96 | Screening results persisted in encrypted assessment records |
| #99 | Safety escalation case access and resolution controls |
| #100 | Release gates hardened against unverifiable artifacts and self-declared approvals |
| #101 | Canonical Entra tenant/object principal keying |
| #107 | Synthetic API-backed Whole Person intake workflow |
| #108 | Synthetic client registration in the clinician workspace |
| #116 | HIPC Rule 3A indirect collection register (technical workflow) |

The #107/#108 overlap noted on 2 December is resolved in #117. The constituent PRs are closed as superseded.

## Verification (local, because GitHub Actions is blocked)

GitHub Actions jobs fail before a runner starts. The annotation reports that recent account payments failed or the spending limit must be increased. This is an account billing block, not a code failure. Each workflow was replayed locally against the #117 head `b4b8e41`:

| Check | Result |
|---|---|
| Backend pytest, default (SQLite) | 418 passed, 0 failed, 273 skipped |
| Backend pytest, PostgreSQL 16 (`STN_REQUIRE_PG_TESTS=1`) | 683 passed, 0 failed, 8 skipped |
| Backend pytest, Redis (`STN_REQUIRE_REDIS_TESTS=1`) | 421 passed, 0 failed, 270 skipped |
| Bandit (baseline) | pass |
| pip-audit (`requirements.lock`, strict) | no known vulnerabilities |
| Flutter 3.47.9 web validation: format, analyze, 58 tests, web release build | pass |
| Static quality (action pinning, CSP, brand, prototype regressions, crisis register) | pass |
| Prototype static checks | pass |
| Release gate engine tests and readiness report | pass |

Not run locally: Android APK builds (no Android SDK), Bicep validation (no Azure CLI), container image smoke test (no Docker daemon). `release-decision` is a manual dispatch workflow and correctly stays blocked without a candidate and evidence.

## Still required before CI counts as evidence

1. Owner restores GitHub billing (update payment method; budgets with "stop usage" at the chosen limit).
2. Re-run all workflows on main and record run IDs.
3. Add Android keystore secrets (`STN_ANDROID_KEYSTORE_BASE64`, `STN_ANDROID_KEYSTORE_PASSWORD`) if signed APKs are wanted.

## Production blockers (unchanged)

1. Clinical and governance sign-off tied to one exact release candidate; instrument permissions and scoring validation.
2. Live Entra tenant, app registration and MFA/role UAT.
3. Production Azure resources, managed PostgreSQL, Key Vault, audit store and secrets.
4. Privacy: Rule 3A exception logic needs privacy/legal review; appointed privacy officer; approved notices; independent PIA.
5. Independent penetration test and remediation acceptance.
6. Backup/restore drill, incident response, monitoring and human crisis-response roster.
7. Website custom-domain, TLS and device smoke tests evidenced.
8. G01–G13 evidence checks and exact-candidate release authorisation.

No production deployment, identifiable client data or live participant onboarding is authorised by this record.
