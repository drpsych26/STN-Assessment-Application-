# STN execution update — post-merge reconciliation, 2 December 2026

**Purpose:** update the earlier 2 December status record after the latest GitHub changes and identify the remaining engineering and external release blockers.

**Release posture: NOT CLINICALLY SIGNED OFF · NOT CLIENT READY · PRODUCTION GO-LIVE NOT AUTHORISED.** Synthetic data and non-production environments only. This status is not a release certificate.

## 1. Changes completed in this continuation

| PR | Workstream | Result |
|---|---|---|
| #98 | Apply STN visual identity to Flutter UI | **Merged** by squash; merge commit `097e1e2403bb5b18e1a905505f29b2110ef81ac8`. Recorded static-quality, Flutter web validation and verification workflows passed on the reviewed head. |
| #102 | Execution and release-readiness documentation | **Merged** by squash; merge commit `f2678c8056e754e81a7f929eca80e3deb66dc333`. Recorded static-quality, Flutter web validation and verification workflows passed on the reviewed head. |

These merges are source-control changes only. They do not represent deployment to Azure, a client-ready clinical service, or approval to process identifiable health information.

## 2. Current engineering PRs — do not blind-merge

The following PRs remain open and have successful recorded CI at the inspected heads:

| PR | Workstream | Recorded CI | Review / release condition |
|---|---|---|---|
| #96 | Encrypted, owner-scoped screening result persistence and audit transaction | 5/5 observed workflows passed: infrastructure, static quality, API foundation, Flutter web validation and verification | Only review recorded is a COMMENTED review by the PR author. Independent human code/security review remains mandatory. Keep all instruments inactive pending G05 evidence. |
| #99 | DEV-F01 / DEV-F02 safety escalation access and resolution | 4/4 observed workflows passed: static quality, API foundation, Flutter web validation and verification | No independent review recorded. Requires independent security review and registered-clinician review of the escalation workflow. |
| #100 | DEV-F04 / DEV-F05 release evidence and approver verification | 5/5 observed workflows passed: static quality, release gates G01–G13, API foundation, Flutter web validation and verification | No independent review recorded. Requires independent security review and protected trust-anchor provisioning. Cryptographic signatures do not independently establish professional registration. |
| #101 | Entra tenant/object canonical identity | 4/4 observed workflows passed: static quality, API foundation, Flutter web validation and verification | No independent review recorded. Requires identity/security review and live Entra External ID UAT before enabling Entra mode. |

CI results are attached to the exact inspected PR heads. They are not evidence of live Azure integration, production configuration, clinical validation, legal compliance or penetration testing. Do not merge these changes until the stated independent reviews and any resulting remediation are complete.

## 3. Engineering remediation status

- **DEV-F01:** candidate fix in PR #99 restricts escalation access to the owning clinician or assigned reviewer for the linked assessment; admin access is metadata-only.
- **DEV-F02:** candidate fix in PR #99 requires the current escalation owner and a signed-off assessment for the same client and organisation to resolve an escalation.
- **DEV-F03:** migration 008 on main persists the acknowledgement deadline at escalation creation. Historical values backfilled from configured defaults cannot reconstruct unknown historical environment settings.
- **DEV-F04:** candidate fix in PR #100 rejects external URLs as evidence and verifies signed evidence records against configured trusted keys.
- **DEV-F05:** candidate fix in PR #100 requires Ed25519 signatures and trusted key metadata. No production trust anchors are provisioned; registration must still be checked against the authoritative professional register.
- **IDP-001:** candidate fix in PR #101 adds opt-in `entra:<tid>:<oid>` canonical identity, validates tenant allowlists and retains pairwise `sub` for token validation/audit. Default mode remains `sub`; no email-based linking or automatic account relinking.
- **MFA:** request-time checks of verified `amr`, `acr` and `acrs` are implemented in the RBAC layer. Real Entra claim delivery and policy behaviour remain untested in a live tenant.
- **Screening persistence:** PR #96 proposes encrypted, owner-scoped draft persistence and atomic audit logging. This is not a substitute for production database, key management, backup, retention and access-control UAT.

## 4. Infrastructure and deployment runbook findings

The current `docs/operations/DEPLOYMENT-RUNBOOK.md` is an engineering runbook, not evidence that production infrastructure exists or has been deployed.

The runbook describes a **staging** deployment path and explicitly records unresolved items:
- No production deployment workflow is provided.
- Production registry pushes from inside the network, image signing, WAF/edge architecture, production SKU/availability decisions and go-live gates remain open.
- No operator access path into the private VNet is provisioned for restore drills and maintenance.
- Forwarded-client-IP trust is intentionally disabled pending verification of App Service proxy behaviour.
- Staging restore verification requires an operator path into the VNet that is not currently in the kit.
- DNS custom-domain binding requires owner-side DNS changes and certificate binding.
- Azure pricing, budget owner approval and budget alerts must be confirmed before provisioning chargeable resources.

The supplied deployment checklist also says the browser demonstration is not a clinical record system until approved OIDC/JWT authentication, managed PostgreSQL persistence, privacy/consent, audit, safety escalation, retention, security testing and clinical governance are implemented and approved.

**No Azure subscription, production resources, production database, Entra tenant, Key Vault trust anchors or production deployment were created by this execution.**

## 5. Website and corporate status

- App repository `drpsych26/e-STN-Whole-Person-Assessment` is private.
- Website repository `drpsych26/STN-Website` remains public.
- Website Pages deployment run 46597512412 completed successfully on 1 December 2026. This confirms the workflow run only; live TLS, HTTP-to-HTTPS redirect, 404 behaviour and browser/device rendering remain unverified.
- A third-party Companies Register mirror search result currently reports NZBN 9429052750977 as Registered and records the 24 June 2026 annual return. This is not an official Companies Office extract and does not resolve the Gazette notice or independently establish IRD tax compliance.
- The official Companies Register extract and separate IRD status confirmation remain outstanding.
- The owner-supplied seven-alias mail test from 28 November recorded no bounces; this was not re-tested in this execution.

## 6. Source-history reconciliation

The owner-referenced Phase 3 commit `56b15b0` and branch `d3a9593` were not found in the remote branch search. The supplied Flutter MVP ZIP packs contain source scaffolds but no Git bundle or embedded repository history. The original Phase 3 ancestry cannot be reconstructed or certified from these files.

**Required input:** the original Git bundle or a verified repository export containing the missing commit ancestry. Do not fabricate or synthesize history and describe it as recovered.

## 7. External clinical, legal, privacy and security gates

The owner-supplied master audit records **0 of 37 instruments fully signed and evidence-verified**. No external signatures or certificates have been fabricated.

Outstanding evidence includes:
1. Official Companies Register extract and separate IRD compliance confirmation.
2. Director governance and delegations executed by authorised parties.
3. Registered NZ Clinical Lead appointment, written acceptance and authoritative registration verification.
4. Privacy Officer appointment and written acceptance.
5. Written NZ legal opinions for HDSS Act coverage, SaMD classification, Children's Act applicability and scope-of-service boundaries.
6. Completed privacy impact and overseas-processing assessments, executed DPAs and tested rights/breach workflows.
7. Commercial permissions/licences and approved scoring references for every instrument to be activated.
8. Signed clinical workflows and decisions D-FORM-01, D-SAFE-01–08, D-ROUTE-01 and D-PLAN-01.
9. Independent penetration test, remediation evidence and security acceptance.
10. Production Entra UAT, MFA/role testing and approved administrator-led legacy account relinking.
11. Production backup/restore drill, immutable audit storage verification, incident response and continuity exercises.
12. Clinical UAT, controlled pilot protocol, release gate certificate and board/director pilot authorisation tied to an exact commit SHA.

## 8. Required continuation sequence

1. Close owner-controlled Phase A tasks: official corporate extract, DNS/HTTPS verification, website settings, repository branch protection and source bundle recovery.
2. Obtain independent reviews of PRs #96, #99, #100 and #101; remediate findings; re-run all checks; merge only after review.
3. Complete the staging deployment using synthetic data and record the exact Azure workflow, resource configuration, test evidence and costs.
4. Resolve the runbook's VNet operator access, restore-drill, trusted proxy, DNS, budget and production architecture decisions.
5. Provision production identity, infrastructure, secrets, database, audit storage and deployment controls only after the owner and security approvals.
6. Complete all corporate, clinical, privacy, legal, licensing, vendor and insurance instruments.
7. Conduct external penetration testing, live Entra UAT, restore drills, desktop/tablet/mobile UAT and clinical workflow validation.
8. Evaluate G01–G13 against the exact release candidate and signed evidence. Obtain the required board/director pilot certificate before any live participant onboarding.

## 9. Release control

No live participant onboarding or identifiable clinical data processing is authorised by this status update. Keep all instruments inactive unless and until the exact instrument version, licence, scoring validation and clinical activation decision are evidenced for the release candidate. A successful CI run, merged PR, staging deployment or working website is not a clinical release approval.


## 8. Final post-merge reconciliation — 2 December 2026

The following changes were merged after the earlier sections above were prepared:

| PR | Workstream | Result |
|---|---|---|
| #91 | Gradle setup action dependency/security update | Merged; commit 3826ca4e90fc88718ce79afc624e52940a461d52. |
| #92 | download-artifact action dependency update | Merged; commit f269a42aff74a97572889994dc5d53cd183d5c11. |
| #104 | Correct production go-live gate against the 2 December audit | Merged; commit d3380e34158458857b4533d4e92853440274c505. The controlling gate now states 0/37 evidence-verified and prohibits identifiable client data/live onboarding until applicable gates pass. |
| #103 | Reconcile STN execution status after latest merges | Merged; commit fd816febee8b5d106488ff39ddfa8faec2c2830a. |

The latest observed main commit at the time of this update is fd816febee8b5d106488ff39ddfa8faec2c2830a. The merge operations confirm source-control integration only. The GitHub Actions integration did not return pull-request workflow runs for the merge commits, so no post-merge main-branch CI pass is asserted here. CI results recorded above relate to exact PR heads, not necessarily the resulting main commit.

### Current open engineering PRs

PRs #96, #99, #100 and #101 remain open. Their inspected PR-head workflows all completed successfully (5/5, 4/4, 5/5 and 4/4 respectively), but they still lack required independent human review and, where specified, clinical or live identity-provider UAT. They must not be merged solely because CI is green.

### Additional release-control finding

The assessment repository main branch was previously reported unprotected. This continuation did not change branch protection because the available GitHub integration exposes no branch-protection/ruleset write operation. An owner or GitHub administrator must configure required pull-request review, required CI checks, stale-review dismissal and restricted direct pushes. Until then, this repository control remains open.

### Clinical feature scope reminder

The current server-side scoring implementation covers PHQ-9 and GAD-7 only, and STN_ACTIVE_INSTRUMENTS remains empty by default. PCL-5, ASRS-5, AUDIT-C, DAST-10, K10, WHODAS 2.0 and C-SSRS are not implemented/activated. PHQ-9 item 9 currently raises a clinician-review flag only; it is not a risk classification or emergency triage rule. Legacy HTML/browser prototypes use local browser storage and are synthetic demonstration assets, not a clinical system of record. Do not represent the complete Whole Person battery or diagnostic pathway as implemented in the production app.

**Release posture remains unchanged: NOT CLINICALLY SIGNED OFF · NOT CLIENT READY · PRODUCTION GO-LIVE NOT AUTHORISED. Synthetic data only.**