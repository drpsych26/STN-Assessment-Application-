# Defect and dependency register

**Updated:** 1 December 2026. Status reflects current mainline and repository evidence. "Implemented" is not equivalent to deployed, independently verified or clinically approved.

| ID | Description | Severity | Status | Evidence / next action |
|---|---|---|---|---|
| D-01 | Workflow command injection | High | Verified absent in reviewed workflows | tools/check_workflow_security.py; keep CI gate |
| D-02 | Untrusted workflow interpolation | High | Verified absent in reviewed workflows | Same |
| D-03 | Unpinned third-party actions | High | Implemented | PR #59 and website PR #14 changes in mainline; keep SHA pinning |
| D-04 | Audit transaction integrity | High | Implemented/tested | Hash-chain and transaction tests; live storage still external |
| D-05 | Denial/refusal persistence | Medium | Implemented/tested | Audit refusals; review logs for data minimisation |
| D-06 | Live identity-provider integration | High | Blocked | Entra tenant and event-relay/token-claim decision required |
| D-07 | Client onboarding and verification | High | Implemented/tested with synthetic fixtures | PR #63 merged; client web UI and live IdP UAT remain |
| D-08 | Clinician registration attestation | High | Implemented/tested with synthetic fixtures | PR #63 merged; configure exact approved register hosts in staging/production and verify real register records |
| D-09 | PII in audit | High | Implemented/tested | Maintain content-free audit schema |
| D-10 | Shared rate limiting | Medium | Implemented/tested | Redis-backed hosted path; live environment not deployed |
| D-11 | Prototype script CSP | Medium | Implemented/tested for scripts | No inline handlers; hash-pinned scripts. Style attributes remain tracked as low risk |
| D-12 | Hosted database/TLS enforcement | High | Implemented in code/IaC | Verify in deployed staging |
| D-13 | Backup storage and real restore | High | Blocked for live verification | Azure subscription, storage deployment and real restore drill required |
| D-14 | Key rotation against Key Vault | Medium | Implemented in code; live blocked | Azure Key Vault configuration and staging test |
| D-15 | Client crisis panel | High | Implemented, provisional | Clinical lead approval and human verification of regional numbers required |
| D-16 | Safety escalation lifecycle | High | Implemented, provisional | Owner confirms D-SAFE-01..06 decisions are externally approved; implement and verify approved wording, live provider, roster, timeout/fallback and response drills in target environment |
| D-17 / O-1 | Application repository historical public exposure | High | Repository is now private; historical review remains open | GitHub repository metadata verified private on 1 Dec 2026. Review historical public content/copies and record disposition; visibility change does not erase public history |
| D-18 | External immutable audit retention | High | Implemented in code/IaC; live blocked | Azure deployment, retention policy decision, lock and read-back verification |
| D-19 | Main branch protection and review controls | Medium | Owner verification/configuration required | GitHub reports protected=false for main in both repositories; website rulesets list is empty. Private app ruleset inspection was unavailable. Owner to verify plan eligibility and configure required PR reviews/checks and block force-push/deletion, or document an alternative control, then verify settings |
| A-02 | Prototype localStorage | Medium | Mitigated 6 Dec 2026 (fix/a02-prototype-session-storage); synthetic UAT only | Prototype pages now hold state in per-tab sessionStorage (cleared when the tab closes), purge legacy localStorage records on load, and are tested never to write localStorage. Browser storage is still not secure clinical storage: the authenticated server-side portal remains the only acceptable path for real records |
| A-03 | Android workflow excessive write permission | Medium | Implemented in mainline | Least-privilege Android workflow; PR #74 CI fix merged |
| A-04 | Stale development branches | Low | Open | Review and approve branch cleanup; do not delete without owner approval |
| A-05 | Disposal during unresolved escalation | Medium | Technical block implemented | Owner confirms D-SAFE-06 is covered by external approval; verify implemented disposal hold and release controls against the approved policy |
| W-01 | Incorrect helpline hours | Critical safety | Corrected in website mainline | Website PR #14 merged; periodically reverify source hours |
| W-02 | Website custom-domain TLS/redirect | High | External verification outstanding | Check DNS, certificate and HTTPS enforcement |
| W-03 | Website privacy disclosure and processor | Medium | Disclosure improved; approval outstanding | Named privacy officer, legal review, processor and mailbox controls |
| W-04 | Website accessibility/SEO/404 | Low | Implementation merged | Complete real-device review and independent checks |
| W-05 | Website PR/deployment validation | Low | Implemented | Website CI/deployment workflow; verify future runs |

## Superseded pull requests

PRs #52, #62, #64, #66, #67, #68, #69, #70, #71 and #72 were closed after their relevant code was reconciled as already present in the integration/phase-3.1 history on main. PR #63 was separately retargeted, reviewed and merged. PR #74 was merged after all five checks passed. Do not treat these closures as missing implementations or merge them again.

## Release boundary

No defect-register status authorises clinical use. G01–G13 remain blocked until evidence and accountable approvals are recorded for the exact release candidate.
