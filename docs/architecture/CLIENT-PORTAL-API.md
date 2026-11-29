# Client portal API contract (Phase 3.1)

**Status:** contract for the web client portal (`frontend/client-portal/`). Synthetic data only. Not approved for clinical use.

All routes are under the API origin. The portal is served **from the same origin** at `/portal/`, so no CORS is configured. Every `/v1` call sends `Authorization: Bearer <access token>`. The browser never sends a client id, role, organisation, MFA flag or account status: the server derives all of them from the verified token.

## Errors (all routes)

| Status | Meaning | Portal behaviour |
|---|---|---|
| 401 | Token missing, invalid or expired | Discard the token; sign in again |
| 403 | Role, MFA or account status refuses the action (`detail` is a safe sentence) | Show the sentence; offer sign-out |
| 404 | Not found, or not yours (indistinguishable) | "Not found" |
| 409 | State conflict or stale `revision` | Reload the resource and tell the user |
| 410 | Record disposed | "No longer available" |
| 422 | Validation. `detail` is either a string, or `{"message": str, "errors": {field: str}}`, or `{"message": str, "missing": [str]}` | Show per-field errors |
| 429 | Rate limited (`Retry-After`) | Back off |
| 503 | Not configured or unavailable | "Service unavailable" |

## 1. Session and account

| Method and path | Account state needed | Response |
|---|---|---|
| `GET /v1/me/access` | any verified token | `{"subject", "roles", "organisation", "mfa"}` |
| `GET /v1/portal/config` | none (public) | `{"auth": {"mode": "msal" or "test", "authority", "client_id", "api_scope", "redirect_path", "acrs_claims_request"}, "environment", "session_idle_minutes"}`. `test` mode is served only when `STN_ENVIRONMENT` is `local` or `test` |
| `POST /v1/me/client-invitation/claim` `{"code"}` | client role, no account yet | account view (below). 404 invalid or expired; 409 already linked |
| `GET /v1/me/client-account` | provisional, active | account view |
| `POST /v1/me/client-acknowledgements` `{"kind", "version"}` | provisional, active | account view. `kind` ∈ `terms`, `privacy_notice`, `consent` |

Account view:
```json
{"status": "provisional|active",
 "outstanding_requirements": ["identity:email", "acknowledgement:consent", "configuration:email_evidence"],
 "current_versions": {"terms": "T-1", "privacy_notice": "P-1", "consent": "C-1"},
 "activation": "A clinician activates the account once every requirement is met." }
```
A signed-in client with no linked account gets 403 `"This sign-in is not linked to a client account."` from `GET /v1/me/client-account`: show the invitation-code form. Suspended and deactivated accounts get 403 `"This client account is not active."`.

## 2. Documents (terms, privacy notice, consent)

`GET /v1/client-documents/current` (provisional, active):
```json
{"documents": [{"kind": "consent", "version": "C-1", "title": "...", "approved": false,
                "body": "plain text or null", "notice": "Draft wording - not approved for use"}]}
```
- If `approved` is false, the portal must show the `notice` prominently and must not present the text as approved.
- In staging and production the API refuses acknowledgement of a version that isn't approved (422). In `local`/`test` a draft can be acknowledged for synthetic testing only.
- Withdrawal of consent: the API has no client-initiated withdrawal. The portal shows "To withdraw consent, contact your clinician" (wording pending approval).

## 3. Profile (active only)

`GET /v1/me/client-profile` → `{"preferred_name": str|null, "preferred_contact_method": "email"|"phone"|"none"|null, "accessibility_needs": str|null, "revision": int, "updated_at": str|null}`

`PUT /v1/me/client-profile` `{"preferred_name", "preferred_contact_method", "accessibility_needs", "revision"}` → profile. Rules: `preferred_name` 1–80 characters or null; `accessibility_needs` up to 500 characters or null; unknown fields → 422; stale `revision` → 409. Errors use `{"message", "errors": {field: str}}`. No email address, phone number, date of birth or address is held here; contact details live with the identity provider.

## 4. Questionnaires (active only)

The owning clinician assigns a questionnaire form to the client. **No clinically approved client form exists yet (C-06).** Only forms listed in `STN_CLIENT_FORMS` are assignable; the repository ships one synthetic form, `stn-synthetic-uat`, usable only in `local`/`test`.

| Method and path | Response |
|---|---|
| `GET /v1/me/client-questionnaires` | `[{"id", "form_id", "form_version", "title", "state", "revision", "updated_at", "submitted_at"}]`; `state` ∈ `assigned`, `in_progress`, `submitted` |
| `GET /v1/me/client-questionnaires/{id}` | `{"id", "state", "revision", "submitted_at", "form": {...}, "answers": {question_id: value}, "progress": {"required_total", "required_answered", "answered"}}` |
| `PUT /v1/me/client-questionnaires/{id}` `{"answers", "revision"}` | Save progress (partial answers allowed; each answer type-checked). Same body as GET. 409 if stale or already submitted |
| `POST /v1/me/client-questionnaires/{id}/submit` `{"revision", "submission_id"}` | `{"id", "state": "submitted", "submitted_at", "safety_response": {...}}`. 422 `{"message", "missing": [question_id], "errors": {question_id: str}}` if required answers are missing or invalid. A repeat with the same `submission_id` returns the same result (idempotent) |

Form definition:
```json
{"id": "stn-synthetic-uat", "version": "0.1", "title": "...", "instructions": "...", "synthetic": true,
 "sections": [{"id": "s1", "title": "...", "questions": [
   {"id": "q1", "type": "single_choice", "prompt": "...", "required": true, "options": [{"value": "a", "label": "..."}]},
   {"id": "q2", "type": "multi_choice", "prompt": "...", "required": false, "options": [...]},
   {"id": "q3", "type": "text", "prompt": "...", "required": false, "max_length": 1000},
   {"id": "q4", "type": "scale", "prompt": "...", "required": true, "min": 0, "max": 10, "min_label": "...", "max_label": "..."}]}]}
```
Answer values: `single_choice` → option value string; `multi_choice` → list of option values; `text` → string; `scale` → integer.

Safety response after submit (server-provided; **the browser computes nothing**):
```json
{"kind": "standard", "message": "Thank you. Your clinician will review your answers. This service is not monitored around the clock.",
 "show_crisis_panel": true, "provisional": true}
```
No answer triggers an automated risk response: which answers should prompt escalation is clinical decision D-SAFE-05. The portal always shows the crisis panel after submission and from the "Get help now" link.

## 5. Care plans (active only)

Only versions the owning clinician has explicitly **shared** are visible. Drafts, withdrawn versions and clinician notes are never returned.

| Method and path | Response |
|---|---|
| `GET /v1/me/care-plans` | `[{"id", "title", "version", "shared_at"}]` (latest shared version of each plan) |
| `GET /v1/me/care-plans/{id}` | `{"id", "title", "version", "shared_at", "sections": [{"heading", "body"}]}` |

## 6. Assessments metadata (existing)

`GET /v1/me/client-assessments` (active) → clinician-authored assessment metadata: `id, form_id, form_version, state, created_at, updated_at`. No answers or notes.

## 7. Crisis resources (existing, public)

`GET /v1/public/crisis-resources?region=` and the `<stn-crisis-panel>` component in `frontend/crisis-panel/`. **Provisional, not clinically approved (D-15, D-SAFE-01).**

## 8. Referrals and follow-ups

Not supported by the API. The portal shows nothing for them. See `docs/status/PORTAL-BACKLOG.md`.

## 9. Staff routes added for the portal (clinician = owning clinician)

| Method and path | Purpose |
|---|---|
| `POST /v1/clients/{id}/client-questionnaires` `{"form_id"}` | Assign |
| `GET /v1/clients/{id}/client-questionnaires` | List (metadata) |
| `GET /v1/clients/{id}/client-questionnaires/{qid}` | Read answers (submitted only) |
| `POST /v1/clients/{id}/care-plans` `{"title", "sections"}` | Create plan; version 1 is a draft |
| `GET /v1/clients/{id}/care-plans` | List plans and versions (metadata) |
| `GET /v1/clients/{id}/care-plans/{plan_id}` | Read latest version (owner) |
| `POST /v1/clients/{id}/care-plans/{plan_id}/versions` `{"title", "sections"}` | New draft version |
| `POST /v1/clients/{id}/care-plans/{plan_id}/versions/{n}/share` | Share a draft with the client |
| `POST /v1/clients/{id}/care-plans/{plan_id}/versions/{n}/withdraw` | Stop sharing |
