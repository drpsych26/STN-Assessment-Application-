# STN Production Go-Live Gate

**Status: NOT CLINICALLY SIGNED OFF · NOT CLIENT READY · PRODUCTION GO-LIVE NOT AUTHORISED**

The current audit records **0 of 37 governance, clinical, legal, privacy, security and operational instruments as fully signed and evidence-verified** in the repository-controlled evidence process. The Director has separately reconfirmed that the relevant external approval and sign-off documents are held confidentially and has instructed that development continue without publishing them. Record this as **Director-attested — confidential evidence held; controlled verification pending**. The repository has not inspected or independently verified the underlying documents. The 0/37 figure is a verification count, not a statement that the documents are absent. No confidential source document is to be uploaded to this repository. Before a production gate is passed, the authorised evidence custodian must complete controlled verification and record non-confidential references, issuer, approver credentials, scope, date, hash and exact release-candidate applicability.

Use synthetic data and non-production environments only. Do not process identifiable client health information or onboard live participants until all applicable release gates are passed for one exact candidate commit and formally authorised. This document is a control checklist, not a legal opinion or clinical approval.

## Verified engineering state (15 November 2026)

- Main verification workflow run 223 completed successfully: https://github.com/drpsych26/e-STN-Whole-Person-Assessment/actions/runs/43657621191
- Prototype JavaScript syntax and synthetic-data regression tests passed.
- Flutter source restoration, static analysis, automated tests and build completed successfully.
- Android APK build 4 was published as a controlled-testing asset: https://github.com/drpsych26/e-STN-Whole-Person-Assessment/releases/tag/stn-android-4
- APK asset: https://github.com/drpsych26/e-STN-Whole-Person-Assessment/releases/download/stn-android-4/app-release.apk
- APK release notes explicitly restrict this build to controlled testing. It is not the production-signed clinical release.
- Website Pages deployment completed successfully: https://github.com/drpsych26/STN-Website/actions/runs/43658020226

## Required release gates

### Android distribution
- [ ] Generate and protect the production Android signing keystore outside the repository.
- [ ] Configure GitHub Actions secrets for the keystore and signing credentials; never commit or send these secrets in chat.
- [ ] Add and verify a production-signing workflow and confirm the APK is signed with the intended release certificate.
- [ ] Verify package/application ID, version code/name, app icon, permissions, network security, backup policy and release build configuration.
- [ ] Test installation, upgrade, uninstall, offline behaviour and data handling on supported Android devices.
- [ ] Produce release checksum and retain the signed artifact and signing-certificate fingerprint in the controlled release record.

### Clinical service backend

> **Engineering evidence, 22–23 November 2026 (not gate approval).** PR #54 (`backend-clinician-review`, merged to `main` as `f706a9f` on 23 November 2026) implements server-side roles (clinician, reviewer, admin), MFA enforcement, encrypted assessment records, the human review and sign-off workflow with separation of duties, safety-flag acknowledgement gating, immutable signed-off records with versioned amendments, a hash-chained append-only audit, and a PostgreSQL store with migrations. CI on its merged head passed: API tests on SQLite and on a PostgreSQL 16 service container (130 passed, none skipped), static quality, verification and Flutter web validation.
>
> The hardening increment (branch `backend-hardening`, PR #55) adds organisation separation, consent records, a configurable retention policy with legal holds and two-person disposal, logged exports, a versioned keyring with re-encryption and a Key Vault provider stub, rate limiting, and a backup/restore drill that CI runs on synthetic data (206 API tests on SQLite and PostgreSQL locally before push; CI results are recorded on the PR).
>
> The review lifecycle increment (branch `backend-review-lifecycle`, PR #57, 24 November 2026) adds named reviewer assignment with a reassignment queue, a per-organisation clinician account registry (invited, active, suspended, deactivated; two-person reactivation; non-active subjects refused even with a valid token), an access-review report, client access and correction request tracking under information privacy principles 6 and 7 (configurable working-day due dates, access-response exports through the export log, amendments or encrypted statements of correction), and a Redis shared rate-limit store with its own CI job. The statutory response period is not set in code and has not been verified against the Act; the privacy officer must confirm it. CI results are recorded on the PR.
>
> The deploy kit increment (branch `deploy-kit`, PR #58, 24 November 2026) adds a hardened container image scanned in CI, `/healthz` and `/readyz` probes, a separate migration step with a least-privilege database role and Microsoft Entra-only database authentication, Bicep templates for the Azure environment in New Zealand North (private PostgreSQL, Key Vault, Azure Managed Redis, registry, App Service, VNet, Log Analytics), a manual staging workflow using OIDC federation, and `docs/operations/DEPLOYMENT-RUNBOOK.md`. The templates are compiled and linted in CI; nothing has been provisioned and the workflow has never been run. CI results are recorded on the PR.
>
> None of this is deployed or configured against an approved identity provider, managed database or key vault, so no box below is ticked. Each item still needs production configuration, independent verification and sign-off.

- [ ] Replace staging/demo authentication with an approved OIDC/JWT verifier. *(Verifier code exists; identity provider not yet selected or approved.)*
- [ ] Replace in-memory demo storage with managed PostgreSQL or an equivalent approved clinical record store. *(PostgreSQL support in PR #54; no managed database provisioned. Bicep for a private, Entra-only PostgreSQL Flexible Server and the migration step in the deploy kit; not deployed.)*
- [ ] Implement authenticated clinician access, MFA and role-based access control. *(Engineering in PR #54, CI green; unverified in production. Reviewer assignment, the account status registry and the access-review report in PR #57; production must set the registry and assignment requirements and keep the identity provider in step.)*
- [ ] Implement encrypted transport and storage, secure secret management and controlled backups. *(Encrypted storage, keyring rotation and an untested-live Key Vault provider in engineering; TLS, managed keys and backups need Azure. The deploy kit defines HTTPS-only ingress, TLS-required database connections, Key Vault with purge protection and private endpoint, and backup retention; none of it is deployed or verified.)*
- [ ] Implement client/assessment persistence, server-side validation and scoring.
- [ ] Implement immutable audit events for access, edits, exports and sign-off. *(Access, edit, transition and sign-off events in PR #54; export, consent, hold, disposal and re-encryption events in the hardening PR; assignment, account status, refused-access and privacy-request events in PR #57.)*
- [ ] Implement consent, privacy notice, access/correction, retention and secure disposal workflows. *(Consent records, legal holds and two-person disposal in the hardening PR; retention period unset pending legal advice; privacy notice not implemented. Access and correction request tracking, access-response exports and statements of correction in PR #57; response period unset pending the privacy officer's confirmation; identity checks, withholding decisions and secure release are procedures still to be written.)*
- [ ] Test backup restoration, failure recovery and data migration. *(Synthetic dump/restore/verify drill in CI from the hardening PR; production backup, point-in-time recovery and disaster-recovery exercises not done. Staging point-in-time restore drill written in the deployment runbook section 11; not run, and it needs an operator access path into the network.)*

### Safety, privacy and clinical operations
- [ ] Complete and approve the Privacy Impact Assessment and hosting/data-processing assessment.
- [ ] Confirm all instrument licences and written digital reproduction, scoring and reporting permissions.
- [ ] Document clinician scope, accountability, supervision and diagnostic sign-off.
- [ ] Implement human-owned crisis escalation, acknowledgement timeouts, fallback and incident recording.
- [ ] Complete security testing, vulnerability remediation and incident response procedures.
- [ ] Complete accessibility and UAT on phone, tablet and desktop.
- [ ] Approve operational support, monitoring, service continuity and change control.
- [ ] Obtain and independently verify all required clinical validation and approval evidence against the exact release version in the controlled evidence store. The 2 December 2026 master audit records 0/37 instruments fully verified.
- [ ] Obtain final authorised production release approval.

### Public website
- [ ] Open the published Pages URL on real devices and verify content, responsive layout, links and assets.
- [ ] Supply verified STN public contact details and privacy officer contact.
- [ ] Replace the privacy-notice draft with a reviewed and approved notice before collecting personal information.
- [ ] Confirm actual services, referral eligibility, operating regions and availability before advertising them.
- [ ] Review terms, accessibility and all public claims.
- [ ] Connect the registered custom domain only after the exact domain and DNS control are confirmed.

## Owner-only actions

These cannot be completed by engineering changes. Each needs the STN owner or an accountable third party.

1. **Android release signing:** generate the production keystore offline, store it under STN control, and add the `STN_ANDROID_KEYSTORE_BASE64` and `STN_ANDROID_KEYSTORE_PASSWORD` repository secrets. Never share them in chat or commit them.
2. **Website domain:** set `supportivetherapy.network` in the STN-Website Pages settings, add the GitHub Pages DNS records at the registrar, then enable Enforce HTTPS.
3. **Website content:** STN-Website PR #9 was merged and published on 23 November 2026 with the head office address and privacy officer shown as "To be confirmed". Confirm the public phone, email, head office address and privacy officer so the site can be updated.
4. **Azure:** create the STN-owned tenant and production subscription (New Zealand North), Azure Database for PostgreSQL, Key Vault and App Service, following `docs/infrastructure/AZURE-PRODUCTION-SUBSCRIPTION-AND-DEPLOYMENT.md`.
5. **Identity provider:** register the API and app in the STN tenant, define the app roles, and enforce MFA through Conditional Access.
6. **Privacy:** complete and approve the Privacy Impact Assessment, appoint a privacy officer, and publish an approved privacy notice.
7. **Instrument licences:** obtain written digital reproduction, scoring and reporting permissions for every instrument.
8. **Security:** commission an independent penetration test and remediate its findings.
9. **Clinical safety:** approve the clinical safety case, the hazard log, the safety-flag acknowledgement and escalation SOP, and clinician scope and sign-off authority.
10. **Insurance:** professional indemnity, cyber and public liability cover appropriate to the service.
11. **Repository visibility:** `drpsych26/e-STN-Whole-Person-Assessment` is **private** (verified from authenticated GitHub repository metadata on 2 December 2026). Historical public exposure remains a separate review item: changing visibility does not remove public history, forks, clones or cached copies. The `main` branch was reported unprotected at the same inspection; branch-protection/ruleset configuration remains outstanding.
12. **Retention period:** obtain legal advice on the minimum retention period and how it is counted (Health (Retention of Health Information) Regulations 1996 and any other obligation) before `STN_RETENTION_PERIOD_DAYS` is set or any record is disposed of.
13. **Organisation model:** decide how organisations are represented in the identity provider (claim `stn_org` or one tenant per organisation via `tid`) and the access-review process for membership.
14. **Final release approval:** formal go-live sign-off for the exact release version.

## Data-use restriction

Until all applicable gates are signed off, use synthetic test data only. Do not enter identifiable client information or use the APK/site as a live clinical record system. A successful workflow, deployed static website or installable APK is not evidence that a clinical backend, secure records system or operational crisis response exists.

## Release decision

**Current decision: controlled testing / public informational website only. No identifiable clinical production use.**

## Status update, 25 November 2026

This section records work completed on 25 November 2026. It does not tick any gate above. The gate checklist and release decision are unchanged.

- **Public contact channel (operational, not a gate item):** the published website addresses (info, help, partnership, investors, support, accounts, privacy at the STN domain) now forward through ImprovMX to the STN Gmail account. Delivery was confirmed from the ImprovMX delivery log, with the test message received in the inbox on 25 November 2026. Forwarding must be re-tested after any DNS or forwarding change.
- **Website:** contact-address change (website PR #12) was merged on 24 November 2026, before forwarding was verified. Website README status update merged as PR #13 on 25 November 2026.
- **Historical repository visibility note (superseded):** this 25 November entry recorded the assessment repository as public. Authenticated GitHub metadata on 2 December 2026 confirms it is now private.
- **Historical engineering snapshot:** main at `0337d87` and the PR #52 draft status were accurate only for the 25 November snapshot; do not use them as current repository state.

## Status update — 2 December 2026 (reconciled)

### Repository and engineering
- The assessment repository `drpsych26/e-STN-Whole-Person-Assessment` is private. Historical public exposure remains a separate risk requiring review; changing visibility does not remove forks, clones, cached copies or prior exposure.
- The assessment repository `main` branch is currently reported by GitHub as **unprotected**. Branch protection/ruleset enforcement remains an owner action. Required status checks and independent-review requirements must be configured before routine merges.
- Current observed assessment `main` commit after the latest merges: `f269a42aff74a97572889994dc5d53cd183d5c11`.
- PR #98 (Flutter visual identity) merged as `097e1e2403bb5b18e1a905505f29b2110ef81ac8`; recorded static quality, Flutter web validation and verification passed.
- PR #102 (execution status documentation) merged as `f2678c8056e754e81a7f929eca80e3deb66dc333`; recorded static quality, Flutter web validation and verification passed.
- Dependabot PR #91 (Gradle setup action security update) merged as `3826ca4e90fc88718ce79afc624e52940a461d52`; five recorded CI checks passed on its PR head before merge.
- Dependabot PR #92 (download-artifact action update) merged as `f269a42aff74a97572889994dc5d53cd183d5c11`; five recorded CI checks passed on its PR head before merge.
- PR #96 (screening persistence), #99 (safety escalation access/resolution), #100 (release evidence signatures) and #101 (Entra principal keying) remain open. Their inspected PR-head CI workflows passed, but independent human review is not recorded for #99–101. PR #96 has only a COMMENTED self-review by the author. These are not authorised to merge until independent review and applicable clinical/identity/security UAT are complete.
- PR #103 (post-merge execution status correction) is a documentation-only PR; its CI was still running at the last check. Do not treat it as merged until GitHub confirms it.
- The historical PR #90 statement above is obsolete; current screening persistence work is tracked in PR #96.
- No application PR merge in this update deployed a production service or authorised identifiable client use.

### Infrastructure and production deployment
- `.github/workflows/deploy-staging.yml` is a manual staging deployment workflow. It requires configured Azure environment variables, federated identity, provisioned infrastructure and secrets; no staging or production deployment was performed in this execution.
- `infra/azure/production.bicepparam` is a production parameter file for review. Its own comments state there is deliberately no production deployment workflow because the go-live gate is not signed.
- The deployment runbook records unresolved owner/engineering decisions: private VNet operator access for restore drills, trusted forwarded-client-IP handling, production registry/image-signing path, WAF/edge design, production SKU/availability confirmation for New Zealand North, DNS custom-domain binding, Azure budget approval and production deployment workflow.
- No STN production Azure subscription/resources, production PostgreSQL database, production Entra tenant, Key Vault trust anchors, immutable production audit store, production signing keys or production deployment workflow were created or verified in this execution.

### Corporate and public website
- A third-party Companies Register mirror currently reports NZBN 9429052750977 as Registered and records an annual return filed 24 June 2026. This is not an official Companies Office extract and does not establish separate IRD compliance or absence of enforcement flags.
- The official Companies Register extract and separate IRD status confirmation remain outstanding.
- Website Pages workflow run 46597512412 completed successfully on 1 December 2026. This is workflow evidence only. Live HTTPS certificate, HTTP-to-HTTPS redirect, active 404, custom-domain routing and browser/device rendering remain unverified.
- The owner-supplied 28 November email-alias retry audit reports zero bounces; it was not independently retested in this execution.

### External release evidence
- The 2 December owner-supplied master audit records 0/37 instruments fully signed and verified. No external authorisations or evidence have been fabricated or inferred.
- Registered NZ Clinical Lead appointment and registration verification, Privacy Officer appointment, legal opinions, executed DPAs, instrument licences, insurance, independent penetration test, live Entra UAT, restore drill, clinical UAT and board pilot authorisation remain open.

This status update supersedes inconsistent earlier approval claims and stale repository snapshots in this document. It does not change the release decision: **synthetic data only; no identifiable clinical production use; no live participant onboarding.**
