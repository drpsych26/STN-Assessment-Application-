# Identity, onboarding and attestation

**Status (25 Nov 2026): IMPLEMENTED and tested with synthetic keys only.** No live identity-provider integration has been performed. Nothing here is approved for clinical use.

Code: `backend/app/identity_events.py`, `client_accounts.py`, `clinician_registry.py`, `onboarding_routes.py`, `rbac.py`; schema `migrations/*/005_identity_onboarding.sql`; tests `test_identity_events.py` (38), `test_client_accounts.py` (18), `test_clinician_registry.py` (14), each run on SQLite and PostgreSQL 16.

## 1. Roles

| Role | Who | Notes |
|---|---|---|
| `clinician` | Treating clinicians | Clinical routes need a **verified registration** when enforcement is on |
| `reviewer` | Clinical reviewers | Same registration rule |
| `admin` | Operations | No clinical authority: cannot activate clients, open escalations or read clinical content |
| `client` | Clients | Can't be combined with any staff role in one token (403). Never reaches staff routes |

Roles come only from the verified token (`STN_OIDC_ROLE_MAP`). Nothing a browser or app sends can grant a role.

## 1A. Canonical Entra principal keying (IDP-001)

The API supports two explicit subject-key modes:

- `STN_OIDC_SUBJECT_MODE=sub` (default): retain the provider's verified `sub` claim as the application subject.
- `STN_OIDC_SUBJECT_MODE=tid_oid`: require valid GUID `tid` and `oid` claims, require `tid` to appear in `STN_OIDC_ALLOWED_TENANT_IDS`, and use the stable application subject `entra:<tid>:<oid>`. Missing tenant allowlist fails closed (503); an untrusted tenant is refused (403); malformed GUID claims are refused (401).

In `tid_oid` mode, the API records the pairwise provider `sub` separately in `identity_principals`. If that provider subject changes across app registrations, the canonical STN principal remains unchanged and the change is written to an append-only `identity_principal_events` record and the audit chain. Signed verification events are mapped to the same canonical principal when they carry valid `tid` and `oid` claims.

There is deliberately **no email-based matching and no automatic relinking** of existing accounts. Switching modes changes every subject, so `tid_oid` mode fails closed:

- **Registry required.** In `tid_oid` mode an unregistered staff subject is refused (403) whatever `STN_ACCOUNT_REGISTRY_REQUIRED` says, so a re-keyed subject is never admitted as a fresh, unrestricted account.
- **Relink gate.** Every authenticated request returns 503 until a `principal_relink_runs` row exists. It is written by the audited relink below, or automatically on first request when no legacy-format subject (anything not `entra:`, `operator:` or `system:`) is stored in any subject column.
- **Issuer bound to tenant; no app-only tokens.** The token's `iss` must equal `https://login.microsoftonline.com/<tid>/v2.0` for its own `tid` (override the template with `STN_OIDC_TENANT_ISSUER_TEMPLATE`, exactly one `{tid}`, e.g. for an External ID `ciamlogin.com` issuer), and `idtyp=app` tokens are refused (403).

**Relink procedure (operator, maintenance window):**

1. Export from the identity provider (never by email) a CSV `legacy_sub,tid,oid` for every subject currently stored: the provider's `sub` for this app registration and the user's tenant and object GUIDs.
2. Stop the API (or keep it in `sub` mode), take a backup, and with the migration (table-owner) database role and the data key available run `python -m app.relink_principals --mapping map.csv --operator <ticket> --dry-run`; review `unmapped`, `mapped_absent` and the per-column counts.
3. Run without `--dry-run`. In one transaction it rewrites every subject column listed in `identity_principals.SUBJECT_COLUMNS` (status such as suspended/deactivated, client ownership, assignments, registrations, attestations, escalation ownership, notifications), re-encrypts client and assessment payloads whose AES-GCM associated data includes the owner/author, writes append-only `principal_links` rows and audit events, and records the run. The hash-chained audit trail keeps its original actors. Unmapped legacy subjects make it refuse unless `--accept-unmapped` is given; any collision (for example the canonical subject already registered in the organisation) aborts everything.
4. Set `STN_OIDC_SUBJECT_MODE=tid_oid` and `STN_OIDC_ALLOWED_TENANT_IDS`, start the API, and verify a suspended test account stays suspended.

No live Entra External ID tenant has been tested by this code change; rehearse the relink in UAT first.

MFA is already evaluated from verified `amr`, `acr` and `acrs` claims on every protected request; a database `mfa_enrolled` flag is not used as the request-time authority. The live Entra Conditional Access policy and claim delivery still require UAT.

## 2. Identity-provider verification events (D-07)

`POST /v1/identity/events` with body `{"event": "<JWT>"}`. Authenticated only by the signature. Accepted only if every check passes:

| Check | Rule |
|---|---|
| Signature | RS256 against `STN_IDP_EVENT_JWKS_URL` (default `STN_OIDC_JWKS_URL`). `none` and HS256 refused |
| Issuer | `STN_IDP_EVENT_ISSUER` (default `STN_OIDC_ISSUER`) |
| Audience | `STN_IDP_EVENT_AUDIENCE`, which **must differ** from the API audience, so an access token can't be replayed as an event and an event can't be used as an access token. Missing or equal: 503 |
| Times | `exp` future; `iat` required, ≤60 s in the future, ≤`STN_IDP_EVENT_MAX_AGE_SECONDS` old (default 600); `nbf` honoured |
| Subject / event id | `sub` and `jti` required and well formed |
| Kind | `event` ∈ `email_verified`, `phone_verified`, `mfa_enrolled`, with `verified: true` (boolean) |
| Replay | `(issuer, jti)` unique; a repeat is refused and audited |

Only identifiers and codes are stored. Email addresses and phone numbers are never stored. Rows are append-only (database triggers).

## 3. Client onboarding

```
invited --claim--> provisional --activate (owning clinician)--> active <--suspend / reactivate (admin)--> suspended
any state except deactivated --deactivate (admin)--> deactivated (final)
```

1. The owning clinician calls `POST /v1/clients/{id}/client-account/invitation`. A one-time code is returned **once**; only its SHA-256 is stored. Reissuing invalidates the earlier code. Expiry is `STN_CLIENT_INVITE_HOURS` (default 168).
2. The client signs in (role `client`) and calls `POST /v1/me/client-invitation/claim`. The code is single use and bound to the issuing organisation. One client account per sign-in per organisation.
3. While **provisional**, the client can only read their onboarding status (`GET /v1/me/client-account`) and record acknowledgements (`POST /v1/me/client-acknowledgements`) for the **current** versions of the terms, privacy notice and consent (`STN_TERMS_VERSION`, `STN_PRIVACY_NOTICE_VERSION`, `STN_CONSENT_VERSION`). No clinical information is visible.
4. The owning clinician activates the account. That works only when the IdP has recorded every kind in `STN_CLIENT_REQUIRED_VERIFICATIONS` (default `email,mfa`) and every current version is acknowledged. Missing version configuration fails closed (503). A new terms version means the client must acknowledge again.
5. Active clients read **their own** assessment metadata (`GET /v1/me/client-assessments`): no answers, no notes. No client route takes a client id; the client is resolved from the token subject and organisation, so identifier manipulation has nothing to work with. Tests confirm that every id-bearing staff route returns 403 to the client role.

## 4. Clinician registration and attestation (D-08)

- The clinician submits their own registration details (`POST /v1/me/clinician-registration`): authority code, number, scope code and expiry. **A submission grants nothing.**
- An admin who is **not** that clinician attests that they checked it against the public register (`POST /v1/admin/clinician-registrations/{id}/attest`). The attestation's reference is validated: the record must exist, be in the same organisation, be the clinician's latest submission, be unexpired and not already attested. `source_url` must be https and its host must **exactly** match an entry in `STN_REGISTER_HOSTS`. When registration enforcement is on, or in staging/production, an empty list **fails closed** (503); it is optional only for local development. `checked_on` must be in the last `STN_ATTESTATION_MAX_AGE_DAYS` (default 30) and not in the future. Self-attestation is refused by the code and by a database `CHECK`.
- Verified = latest registration + unrevoked attestation checked within `STN_REVERIFY_INTERVAL_DAYS` (default 365) + no later adverse finding + unexpired. Revocation (`POST /v1/admin/attestations/{id}/revoke`), expiry and a due re-verification remove clinical access straight away. A fresh attestation may replace one that is due for re-verification; a current one still blocks a duplicate.
- Adverse findings (`POST /v1/admin/clinician-registrations/{id}/findings`): an admin who is not the clinician records `suspended`, `cancelled` or `unable_to_verify` against the latest registration, citing the register entry under the same `source_url` and `checked_on` rules as an attestation. The current attestation is revoked in the same transaction; access returns only with a later attestation. Findings are append-only (`registration_findings`, schema v11) and refused for self by code and a database `CHECK`.
- Every status response carries `status`: `verified`, `pending_verification`, `reverification_due`, `expired`, `suspended`, `cancelled` or `unable_to_verify`. `GET /v1/admin/clinicians/{subject}/registration-history` returns every registration, attestation and finding for one clinician (audited).
- The platform records what an admin says they checked. It does not query any authority (Psychologists Board, AHPRA and others) itself; an automated register adapter would need each authority's terms of use reviewed first.
- Enforcement: `STN_REQUIRE_VERIFIED_REGISTRATION` (Bicep sets `true` for staging and production; the default is true whenever `STN_ENVIRONMENT` is staging or production, and false locally). It applies to every route reached through the clinician or reviewer role, except the clinician's own registration routes.
- **Limitation:** the platform records what an admin says they checked. It does not query any register itself.

## 5. Live configuration still required (owner/IT: blocked on the Entra tenant)

| Item | What to configure | Setting |
|---|---|---|
| API app registration | Expose an API; access tokens v2 | `STN_OIDC_AUDIENCE`, `STN_OIDC_ISSUER`, `STN_OIDC_JWKS_URL` |
| Canonical principal | For Entra External ID, enable only after tenant allowlist and account-relink UAT are complete | `STN_OIDC_SUBJECT_MODE=tid_oid`, `STN_OIDC_ALLOWED_TENANT_IDS` |
| App roles | `STN.Clinician`, `STN.Reviewer`, `STN.Admin`, `STN.Client`; assign staff and client users | `STN_OIDC_ROLE_MAP=STN.Clinician=clinician,STN.Reviewer=reviewer,STN.Admin=admin,STN.Client=client` |
| Organisation claim | Custom claim (directory extension or claims-mapping policy) carrying the STN organisation id, or `tid` for one org per tenant | `STN_OIDC_ORG_CLAIM` |
| MFA | Conditional Access requiring MFA for both audiences, with an authentication context | `STN_MFA_ACRS_VALUES` (or `amr` `mfa`) |
| Client sign-up | External ID user flow with email verification and MFA enrolment | — |
| **Verification events** | **Decision needed:** Entra doesn't natively post signed verification events to an external webhook. Options: **(A)** a small relay (for example an Azure Function behind an Entra custom authentication extension) that signs events with its own key and publishes a JWKS; or **(B)** change `identity_events` to accept verification facts from verified token claims. A is implemented against this contract; B would be a small code change | `STN_IDP_EVENT_AUDIENCE`, optionally `STN_IDP_EVENT_ISSUER` / `STN_IDP_EVENT_JWKS_URL` |
| Document versions | Publish the approved terms, privacy notice and consent; set their version ids | `STN_TERMS_VERSION`, `STN_PRIVACY_NOTICE_VERSION`, `STN_CONSENT_VERSION` |
| Registers | Exact host names of the public registers admins check (**required**; attestations are refused until set) | `STN_REGISTER_HOSTS` |

All of these are wired from GitHub `staging` environment variables through `deploy-staging.yml` into App Service settings (`infra/azure/main.bicep`).

## 6. Not built yet

- Client-facing screens (the portal UI). The API is ready for them.
- Invitation delivery by email or SMS. This waits on the notification service and an approved provider; until then the clinician hands the code over directly.
- Password recovery and session-expiry policy are the identity provider's job (Entra). The API validates `exp` on every request.
- Client data-access and correction requests through the client role. The staff-side Privacy Act IPP 6/7 workflow exists (`privacy_requests.py`).
