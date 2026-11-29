# ADR-0001: Client identity mapping and account activation evidence

**Status:** Accepted for engineering (Phase 3.1, 28 Nov 2026). Not verified against a live Entra tenant.
**Supersedes:** the "verification events only" activation rule in `IDENTITY-AND-ONBOARDING.md` §2–3 (25 Nov 2026).
**Security-critical:** yes. Changes need a second reviewer.

## 1. Problem

Client accounts could not be activated. `client_accounts.activate` required `identity_verification_events` rows of kind `email` and `mfa`. Those rows arrive only through `POST /v1/identity/events`, a signed webhook. Microsoft Entra External ID doesn't post signed verification events to an external endpoint. The webhook could only be fed by a relay that hasn't been built or approved, so `identity:email` and `identity:mfa` stayed outstanding for ever.

Two more weaknesses were found while confirming the defect in code:

1. **Subject keying.** Every account table is keyed on the token's `sub`. In the Microsoft identity platform `sub` is pairwise: it's unique to the application, so the same person has a different `sub` in a different app registration. Microsoft recommends `tid` + `oid` as the combined key for application data.
2. **Issuer-blind evidence.** `identity_events.verified_kinds(subject)` matched on `subject` alone, ignoring the issuer. A row recorded under one issuer could satisfy a requirement for a same-named subject from another issuer.

## 2. Facts relied on (checked 28 Nov 2026 against Microsoft Learn)

| Fact | Source |
|---|---|
| `sub` is a pairwise identifier unique to an application ID; `oid` stays the same across applications in a tenant | Access token and ID token claims references |
| Use `tid` and `oid` as a combined key for application data; never authorise on `email`, `preferred_username` or `unique_name` | "Secure applications and APIs by validating claims" |
| In an external tenant, email-with-password and email-OTP sign-up verify the email address with a one-time passcode during sign-up | External ID authentication methods concept page |
| The `email` claim isn't emitted by default in External ID tokens. There is no native `email_verified` claim in Entra-issued tokens (`email_verified` appears only in inbound claim mapping from a federated OIDC provider) | External ID OIDC claims-mapping reference; Microsoft Q&A answers |
| MFA in an external tenant is enforced by Conditional Access; Conditional Access authentication context (step-up) is supported, and surfaces in access tokens as `acrs` | External ID MFA concept page; access token claims reference |
| `amr` may be absent from v2.0 tokens | Microsoft Q&A answer (moderator; **not** primary documentation) — treat as unverified |

**Unverified until a live tenant exists:** which of `amr` / `acrs` the STN external tenant actually emits in API access tokens, and the exact issuer string. Synthetic tokens prove the code, not the tenant.

## 3. Decisions

### D1. Application subject

New setting `STN_OIDC_SUBJECT_MODE`:

| Mode | Application subject | Use |
|---|---|---|
| `sub` (default, unchanged behaviour) | the token `sub` | Generic OIDC providers; existing tests and data |
| `tid_oid` | `entra:<tid>:<oid>` (both lower-case GUIDs) | **Required for Entra (workforce and External ID)** |

In `tid_oid` mode a token is refused (401) unless:
- signature, issuer, audience and expiry pass (unchanged);
- `tid` and `oid` are both present and are GUIDs;
- `tid` is in `STN_OIDC_ALLOWED_TENANT_IDS`. An empty list means no tenant is trusted, and protected routes return 503 (fail closed);
- `sub` is present and non-empty. It is still validated and kept as `token_sub`, but it isn't the key.

The application subject replaces `sub` everywhere the API stores an actor or owner, so every existing ownership check continues to work unchanged. `tid` is part of the key, so two tenants can never collide, even if an `oid` repeated.

Each time a client links or proves assurance, the mapping (`application subject`, issuer, tenant, object id, last `token_sub`) is upserted into `identity_principals`. A change of `token_sub` for the same `oid` (for example, after a new app registration) is audited as `identity.token_subject_changed`.

**Switching an existing deployment from `sub` to `tid_oid`** changes every subject. Do it before any live account exists. For client accounts, `python -m app.identity_mapping relink` re-keys a client account, its acknowledgements and its assurance records in one audited transaction, and refuses if the target subject is already linked. Staff records (owner/author columns) aren't re-keyed by that tool. Nothing is deployed today, so that is a documented constraint, not a data migration.

### D2. Account linking

Linking stays **invitation-only**. A client record is linked to a sign-in only by a single-use, expiring, organisation-bound invitation code issued by the owning clinician (unchanged). Email addresses are never stored, compared or used to find a record. A self-service sign-up without a code creates nothing: the sign-in reaches the portal, which reports "not linked".

### D3. Activation evidence (fixes the defect)

Activation still needs the owning clinician to act, and needs every requirement in `STN_CLIENT_REQUIRED_VERIFICATIONS` (default `email,mfa`) plus current acknowledgements. What changes is **where the evidence comes from**. Each kind has a configured source:

| Kind | Setting | Values | Default |
|---|---|---|---|
| `mfa` | `STN_CLIENT_MFA_EVIDENCE` | `access_token` — the client's own verified access token met the MFA rule (`amr`/`acr`/`acrs`, same rule as every protected route) when the client claimed the invitation or later used the portal; `event` — legacy signed event | `access_token` |
| `email` | `STN_CLIENT_EMAIL_EVIDENCE` | `tenant_policy` — the owner records that the external tenant's user flow verifies email by one-time passcode at sign-up; `claim` — a boolean claim (name in `STN_CLIENT_EMAIL_VERIFIED_CLAIM`, default `email_verified`) is literally `true`; `event` — legacy signed event | **none: must be set** |

Rules:
- Evidence is **recorded server-side** in an append-only `client_identity_assurances` table (org, subject, kind, source, issuer, evidence reference, time). It is recorded only from a verified token or a verified event. Nothing in a request body can create it.
- `access_token` MFA evidence is recorded only when the token's MFA check actually passed. It is refused when `STN_REQUIRE_MFA` is off, because then a token without MFA could reach the routes.
- `tenant_policy` email evidence needs `STN_CLIENT_EMAIL_POLICY_REF` (a short reference to the documented tenant configuration, for example `external-tenant:userflow:SignUpSignIn:email-otp`) and `STN_OIDC_SUBJECT_MODE=tid_oid`. It is recorded only for **local accounts**: if the token carries an `idp` claim that differs from the issuer (a federated social or enterprise sign-in), the email was verified by someone else and evidence is refused unless that `idp` is listed in `STN_CLIENT_EMAIL_TRUSTED_IDPS`.
- An unset `STN_CLIENT_EMAIL_EVIDENCE` (while `email` is required) is reported as the outstanding requirement `configuration:email_evidence`, and activation fails closed (503). The owner must choose the source; engineering doesn't choose it silently.
- Presence of an `email` claim is never treated as verification.
- Legacy event evidence is now matched on **issuer and subject**.

### D4. Idempotency and races

- Activating an account that is already active by the same path returns 200 with the current view (audited `ok_duplicate`), so a repeated click or retried request is harmless.
- A claim that races another claim for the same code loses cleanly: the state change is conditional (`WHERE status = 'invited'`), its row count is checked, and the loser gets 404 "invalid or expired".
- Assurance rows are de-duplicated per (org, subject, kind, source, evidence reference).

### D5. What stays the same

Roles only from verified claims; a client token can't hold a staff role; client routes never take a client id; staff routes return 404 for other-organisation records; every refusal is audited; clinician activation is never self-service.

## 4. Consequences

- Activation works with a standard External ID configuration: Conditional Access MFA (surfaced through `acrs` or `amr`) plus an email-OTP sign-up user flow recorded as `tenant_policy`.
- The relay (Option A) is no longer needed. Its endpoint remains for providers that can post signed events.
- `tenant_policy` evidence is an organisational attestation about tenant configuration, not a per-user cryptographic proof. That is recorded honestly in each assurance row (`source = tenant_policy`, with the policy reference), and the owner must keep the user flow configured as attested. This is the main residual risk; see `docs/security/PHASE-3.1-SECURITY-REVIEW.md`.

## 5. Not decided here

Entra tenant creation, data location (Go-Local is offered for Australia and Japan only; there is no New Zealand option), user-flow settings, Conditional Access policy and authentication-context id. These are owner actions; see `docs/architecture/ENTRA-EXTERNAL-ID-SETUP.md`.
