# Security register

**Updated:** 1 December 2026. Keep the clinical application repository private while governance and licensing remain under review. The repository is still public; this is an unresolved owner action, not a completed control.

## Controls present in mainline

| Area | Control | Evidence/location |
|---|---|---|
| Authentication | OIDC/JWT signature, issuer, audience and expiry validation; MFA enforcement | auth.py, rbac.py, tests |
| Authorisation | Server-derived roles, organisation scoping, client/staff role separation, registration enforcement | rbac.py, clinician_registry.py, tests |
| Clinician registration | Exact host allow-list; missing allow-list fails closed when enforcement is enabled or environment is staging/production | PR #63 merged; clinician_registry.py, onboarding_routes.py |
| Identity events | RS256, dedicated event audience, freshness and replay checks | identity_events.py; synthetic-key tests only |
| Client onboarding | One-time hashed invitation, provisional state, acknowledgements and clinician activation | client_accounts.py, onboarding_routes.py; synthetic tests |
| Tenant isolation | Organisation-scoped records and indistinguishable not-found responses | backend tests |
| Audit | Hash chain, append-only controls, export verification and tamper refusal | audit.py, audit_export.py |
| Observability | Request IDs, route-template logs, content-free server errors | observability.py |
| Browser security | Strict script CSP for prototypes and crisis panel; no inline handlers in controlled prototypes | tools/prototype_strict_csp.py, CI |
| Dependencies/static analysis | pip-audit strict scan and Bandit against reviewed baseline | .github/workflows/backend-api.yml |
| Supply chain | SHA-pinned GitHub Actions and workflow security checks | workflow files and CI |
| Android pipeline | Least-privilege build workflow; signing material introduced only after tests; bounded Maven 429 retry and Gradle cache | PR #62 changes incorporated in mainline; PR #74 merged |
| Notifications | Transactional outbox, retry/deduplication and metadata-only admin view; provider disabled by default | notifications.py, notification_routes.py |

These are code-level controls. They do not prove live identity-provider integration, deployed cloud controls or independent security assurance.

## Outstanding risks and actions

| ID | Severity | Current state | Required treatment |
|---|---|---|---|
| O-1 / D-17 | High | Application repository remains public, contrary to SECURITY.md | Owner must change repository visibility to private and review historical exposure. This connector session cannot change repository settings. |
| O-2 / W-02 | High | Custom-domain DNS, TLS certificate and HTTP-to-HTTPS redirect not independently verified | Owner to confirm GitHub Pages custom domain and Enforce HTTPS; verify registrar DNS and public TLS/redirect externally. |
| D-06 | High | No live Entra integration; identity events tested with synthetic keys only | Provision approved tenant/app registrations; choose event relay or token-claim architecture; run staging tests. |
| D-13 / D-18 | High | Immutable audit export and storage IaC exist; no live Azure sink or production restore | Owner-approved Azure resources, managed identity, storage policy/lock decision, export read-back and restore drill. |
| G08 | High | No independent penetration test evidenced | Engage independent tester; remediate findings and record accepted residual risk. |
| G07 | High | PIA, named privacy officer and final notice approval outstanding | Complete privacy review, data-flow/processor review, notices and lifecycle controls. |
| D-15 / D-16 | High | Crisis panel and escalation mechanisms are provisional | Registered clinical lead must approve tiers, hours, wording, regions, acknowledgement and fallback arrangements. |
| C-04 | High | Permissions for several third-party instruments not established | Obtain written digital reproduction/scoring/reporting permissions before use. |
| A-02 | Medium (mitigated) | Browser prototype used localStorage | 6 Dec 2026: moved to per-tab sessionStorage with legacy localStorage purge and regression tests. Synthetic UAT only; authenticated API-backed portal storage remains the required production path. |
| Style CSP | Low | Prototype style attributes still require style-src unsafe-inline | Remove style attributes when prototypes are replaced; keep script CSP strict. |

## Website security and privacy

- Website PR #14 corrected Lifeline and Suicide Crisis Helpline hours and is merged.
- Website PR #22 corrected the general-enquiry form disclosure and removed unconfirmed privacy-officer/address placeholders.
- Website PR #23 records a successful 28 November Pages deployment, but DNS/TLS/redirect/live-page verification remains open.
- The website privacy notice remains subject to named privacy-officer/legal review. The contact form uses a third-party processor and explicitly prohibits health/crisis information; verify processor terms and mailbox controls before operational use.

## Operational restrictions

- Synthetic data only until all applicable gates pass.
- No secrets or signing keys in source control.
- Do not activate clinical scoring, safety automation or notification dispatch without the relevant approval and live operational controls.
- Do not claim the platform is secure, compliant, clinically validated or production ready solely because CI passes.
