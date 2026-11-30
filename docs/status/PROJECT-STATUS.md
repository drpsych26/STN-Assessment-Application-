# STN project status (authoritative)

**Updated:** 1 December 2026, NZDT  
**Current main:** 8ac1efd48bc54a80e35d640808bb8fe4051085c2  
**Release status:** NOT clinically signed off · NOT client ready · production clinical release NOT AUTHORISED.

This supersedes the 25 November snapshot. It records repository evidence inspected on 1 December; it does not claim live cloud, identity-provider, domain, clinical or privacy verification.

## 1. Verified changes since the previous snapshot

| Change | State | Evidence |
|---|---|---|
| Stage 1 security/audit remediation | Merged | PR #59 |
| G01–G13 evidence-based release gate engine | Merged | PR #60 |
| Android Gradle cache and bounded HTTP 429 retry | Merged | PR #74; five CI checks passed |
| Clinician registration allow-list hardening | Merged | PR #63; eleven CI checks passed |
| Security reporting policy | Merged | PR #73 |
| Website helpline correction | Merged | Website PR #14 |
| Website disclosure/deployment-readiness corrections | Merged | Website PR #22 |
| Website Pages deployment record | Merged | Website PR #23 |

PRs #52, #62, #64, #66–#72 were closed as superseded after their relevant changes were found in the integration/phase-3.1 history on main. PR #63 was retargeted to main, its five remaining changes reviewed, all eleven checks passed, and it was merged. No application PRs were open at the time of this snapshot.

## 2. Platform surfaces

| Surface | Evidence-based state | Remaining work |
|---|---|---|
| Public website | Website repository reports successful Pages deployment on 28 Nov 2026, deployed commit e52843b45dd0dd5147bb2abbf114adeb25eedacd | Independently verify public DNS, TLS certificate, HTTP-to-HTTPS redirect and live pages. Privacy officer and final privacy notice approval remain outstanding. |
| Application repository | PUBLIC, contrary to SECURITY.md | Owner must change visibility to private. Historical public exposure cannot be undone merely by changing visibility. |
| Backend | FastAPI routes/services for clinician records, assessments, review, audit, identity events, client invitation/onboarding, notifications, crisis resources, scoring and observability are present on main | Latest post-merge verification/API foundation workflows were still running when checked. Live services are not deployed. |
| Client portal | Backend supports invitation claim, account status, acknowledgements and own assessment metadata. API contract exists. | No frontend/client-portal implementation or same-origin portal mount found. Profile, client documents, questionnaires and care-plan routes in the contract are not all present in current route modules. |
| Clinician portal | API and Flutter clinician sign-in/review screens exist in implementation patches; default app remains offline/demo unless explicitly configured | No complete web clinician portal. Real IdP integration and live clinician UAT are absent. |
| Administrator portal | Administrative APIs exist for account/registration oversight, privacy lifecycle and notification metadata | No complete web administrator portal. |
| Assessment engine | Browser prototypes and Flutter source/patches exist; Stage 1 and scoring foundations are present. PHQ-9/GAD-7 scoring remains inactive by default. | Complete two-stage end-to-end workflow, source-to-screen-to-rule-to-test-to-report traceability, approved content and clinician UAT. |
| Crisis resources | Public crisis register and web component exist; content remains provisional | Clinical approval and human verification of regional numbers required. |
| Notifications | Transactional outbox, retries and provider abstraction exist; sending remains disabled without an approved provider | Provider, sender domain, operational roster, dispatch schedule and delivery tests. |
| Infrastructure | Azure Bicep and deployment workflows exist; evidence storage is opt-in/off by default | No confirmed Azure subscription, Entra tenant, deployed staging environment or live restore evidence. |

## 3. Current CI evidence

- PR #74: five checks passed before merge.
- PR #63: eleven checks passed before merge.
- Main commit 8ac1efd48bc54a80e35d640808bb8fe4051085c2: infrastructure validation and static quality passed; verification, API foundation and Flutter web validation were still running when inspected.
- Historical suite result at the previous development stack: 500 passed, 4 skipped. Do not present that as the completed post-1-December main run.

## 4. Release gates

The G01–G13 engine is merged. release/evidence/current.json remains empty; all gates therefore remain BLOCKED. See RELEASE-READINESS.md.

## 5. Highest-priority remaining work

1. Owner action: make the application repository private.
2. Complete and test the client portal, including only endpoints that are implemented and approved.
3. Build clinician and administrator web interfaces.
4. Complete Flutter integration and full device UAT.
5. Implement and verify identity-provider integration, notification delivery and staging infrastructure when owner credentials/resources are available.
6. Complete privacy, security, clinical and operational evidence.
7. Independently verify website DNS/TLS/redirect and complete privacy-officer/notice actions.
8. Populate release evidence only from real, attributable, version-specific evidence; do not self-approve gates.

**Boundary:** Engineering implementation and CI success do not constitute clinical validation, legal compliance, deployment, or authority to process identifiable health information.
