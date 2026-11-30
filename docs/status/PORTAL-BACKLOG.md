# Portal implementation backlog

**Updated:** 1 December 2026. Engineering backlog only; not clinical approval.

The API contract in docs/architecture/CLIENT-PORTAL-API.md describes the intended client portal. Do not assume every documented endpoint exists merely because it appears in the contract.

## Client portal

### Present in current backend route modules
- GET /v1/me/access
- POST /v1/me/client-invitation/claim
- GET /v1/me/client-account
- POST /v1/me/client-acknowledgements
- GET /v1/me/client-assessments
- GET /v1/public/crisis-resources

### Not found in current route modules; implement and test before UI integration
- Public GET /v1/portal/config with safe, non-secret OIDC configuration and environment disclosure.
- GET /v1/client-documents/current with approved/draft status and version controls.
- GET/PUT /v1/me/client-profile.
- Client questionnaire assignment/list/read/save/submit endpoints and persistence.
- Care-plan list/read endpoints restricted to explicitly shared versions.
- Corresponding clinician assignment, response-review and care-plan authoring/sharing endpoints.
- Idempotency, revision conflict, access-control, tenant-isolation, retention and audit tests for every new route.

## Web application surfaces
- Create a same-origin client portal under /portal/ only after the authentication architecture is selected and tested. Do not create a mock login or store tokens in localStorage.
- Create clinician web UI for client records, assessments, safety escalations, review/sign-off and shared care plans.
- Create administrator web UI for accounts, registration attestation, notification outbox and privacy lifecycle. Admin must not access clinical content.
- Add strict CSP, accessible responsive layouts, session timeout, safe error handling and automated browser tests.
- Serve only through the authenticated application/API origin; do not put clinical portal code or configuration on the public marketing website.

## Flutter
- Port the crisis-resource component to a native Flutter widget.
- Integrate client onboarding only after client role and API endpoints are available.
- Verify offline/demo mode remains the default and no identifiable records are persisted locally as the authoritative record.

## External dependencies
- Owner-selected Entra tenant/app registrations and event-relay or token-claim design.
- Approved email/SMS notification provider, sender domain, operational escalation roster and dispatch schedule.
- Azure subscription, staging resources, Key Vault, managed database and immutable evidence storage.
- Clinical lead decisions D-SAFE-01..06, approved assessment content and instrument permissions.
- Privacy officer, approved PIA/notices and legal review.

## Acceptance
Each backlog item requires implementation, tests, code review, evidence and an explicit external approval marker where applicable. A UI shell, mocked API or synthetic test is not production functionality.
