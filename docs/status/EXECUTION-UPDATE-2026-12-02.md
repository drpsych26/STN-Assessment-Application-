# STN execution update — 2 December 2026

**Purpose:** reconcile the 2 December owner-supplied master status audit against the live GitHub repositories and record work undertaken in this execution session.

**Release posture remains unchanged: NOT CLINICALLY SIGNED OFF · NOT CLIENT READY · PRODUCTION GO-LIVE NOT AUTHORISED.** Synthetic data and non-production environments only.

## 1. Live repository facts

| Item | Live verification | Status |
|---|---|---|
| Application repository | `drpsych26/e-STN-Whole-Person-Assessment` | **Private** |
| Application default branch | `main`, current PR base `e721998253f479bb51c5559f9218ece13c84ebf3` | Verified |
| Website repository | `drpsych26/STN-Website` | Public |
| Website custom-domain file | `CNAME` contains `supportivetherapy.network` | Verified in main |
| Website Pages workflow | Latest observed main deployment run 46597512412 completed successfully on 1 December 2026, commit `46804828508cd7b8c030d892029f700cb7f9618a` | Workflow success only; not proof of live TLS |
| Live website HTTPS / redirect / 404 | External website endpoint could not be independently loaded by the verification client | **Unverified** |
| App branch protection | Earlier repository inspection showed branch protection disabled; current integration cannot change or retrieve protection settings | Owner action required |

## 2. Reconciliation of the historical PR stack

The owner-supplied audit describes PRs #52–73 as open. That is no longer the live GitHub state.

| PR | Live state | Result |
|---|---|---|
| #52 | Closed, draft | Not merged; superseded |
| #59 | Closed | Merged |
| #60 | Closed | Merged |
| #62 | Closed | Not merged |
| #63 | Closed | Merged |
| #64–72 | Closed | Not merged |
| #73 | Closed | Merged |

The current open application PR set at the time of the initial audit was #96 and #98–101; this status record is proposed as documentation PR #102. No open PRs were returned for the website repository. The old PR stack must not be blindly merged or treated as current work.

## 3. Current application PRs

| PR | Workstream | CI / review posture at update | Merge decision |
|---|---|---|---|
| #96 | Persist screening results in encrypted, owner-scoped assessment records | All five observed CI workflows completed successfully | Do not merge until independent human code review; no clinical threshold or instrument activation change |
| #98 | Apply website visual identity to Flutter UI | Static checks passed; Flutter widget validation still running after test corrections | UI-only; merge only after all checks pass |
| #99 | DEV-F01 / DEV-F02 safety escalation access and resolution controls | SQLite, Redis, PostgreSQL, container and security-scan jobs passed; Flutter / verification checks still running | Independent security and clinical workflow review required |
| #100 | DEV-F04 / DEV-F05 release-gate evidence and approver verification | Release-gate tests, API foundation and Flutter build jobs passed; verification workflow still running | Independent security review and protected trust-key provisioning required |
| #101 | Entra canonical principal keying | SQLite, Redis, PostgreSQL, container, security-scan and Flutter validation jobs passed; verification workflow still running | Independent identity review and live Entra UAT required |

### Engineering findings addressed in proposed code

- **DEV-F01:** PR #99 scopes escalation access to the owning clinician or the reviewer assigned to the linked assessment. The clinical queue is case-filtered; admins retain a metadata-only monitoring queue.
- **DEV-F02:** PR #99 requires the current escalation owner to resolve and a signed-off assessment for the same client and organisation as supporting documentation. Signed-off assessment immutability remains enforced by database triggers.
- **DEV-F03:** the current main branch already persists the acknowledgement deadline at escalation creation and has migration support for existing records. The deadline is not recalculated when configuration changes.
- **DEV-F04:** PR #100 rejects external URLs as proof artifacts because the engine cannot fetch and verify their contents. A digest typed beside an external URL cannot pass a gate.
- **DEV-F05:** PR #100 requires Ed25519 signatures bound to the release commit, evidence digest, outcome, recorder and approver identity, with the key identity resolved from protected runtime configuration. No trust anchors have yet been provisioned.
- **IDP-001:** PR #101 adds opt-in `entra:<tid>:<oid>` canonical principal keying, a tenant allowlist, pairwise-subject history and audit events. The default remains provider-`sub` mode. No email-based linking or automatic account relinking is introduced.
- **MFA:** request-time checks of verified `amr`, `acr` and `acrs` claims are already implemented in the current RBAC layer. Live Entra claim delivery remains untested.

These PRs are proposed changes, not merged or deployed changes. CI success is engineering evidence only.

## 4. Source and history reconciliation

The owner-referenced Phase 3 commit `56b15b0` and branch `d3a9593` were not found in the remote branch search. The uploaded files available in this execution include Flutter MVP source packs v2–v4 and the coding pack, but no Git bundle, patch, pack file or embedded `.git` history. The original Phase 3 history cannot be reconstructed or certified from these materials.

**Required input:** the original Git bundle or a verified repository export containing the missing commit ancestry. Do not synthesize or recreate commit history and present it as recovered source.

## 5. Website and corporate verification

- Website main contains the custom-domain CNAME and its latest observed Pages deployment workflow completed successfully. The external endpoint could not be independently verified for HTTPS enforcement, redirect behaviour, active 404 response, or browser/device rendering.
- The owner-supplied audit reports that a Companies Register mirror showed Supportive Therapy Network Limited (NZBN 9429052750977) as Registered and recorded the 24 June 2026 annual return. This session did not independently retrieve that mirror record or the official extract. Neither a mirror result nor the Companies Register extract clears separate IRD tax or regulatory flags.
- The official Companies Register extract has not been downloaded or attached to the CORP-001 evidence folder.

## 6. Mandatory external gates still open

The owner-supplied audit records 0 of 37 instruments as fully signed and evidence-verified. This session has not created or fabricated signatures, clinical registrations, legal opinions, penetration-test certificates, insurance evidence, DPAs, board resolutions or pilot authorisations.

Outstanding external requirements include:

1. Official Companies Register extract and separate IRD status confirmation.
2. Registered NZ Clinical Lead appointment, registration verification and signed decisions D-FORM-01, D-SAFE-01–08, D-ROUTE-01 and D-PLAN-01.
3. Formal Privacy Officer appointment and acceptance.
4. NZ legal opinions for REG-002, REG-003 and CHILD-001, plus signed scope-of-service determination.
5. Executed DPAs, hosting/subprocessor assessment, instrument licences and insurance evidence.
6. Independent penetration test and security review.
7. STN-controlled Azure subscription, Entra tenant, Key Vault, PostgreSQL, immutable audit storage and completed restore drill.
8. Clinical UAT, operational readiness, controlled pilot approval and board/director release certificate.

## 7. Final control

No application PR in this update is a production release. No live participant onboarding is permitted. The production release gate must be evaluated against the exact candidate commit after every required technical, legal, privacy, clinical and operational evidence item has been verified.
