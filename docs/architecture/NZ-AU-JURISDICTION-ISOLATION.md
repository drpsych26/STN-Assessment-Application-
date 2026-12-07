# NZ and Australian environments: jurisdiction isolation design

**Status:** proposal for owner, privacy-officer and legal review. Nothing here is deployed. Not legal advice.
**Date:** 8 December 2026
**Scope:** directive sections 7 and 9 (`STN_NZ_PRODUCTION`, `STN_AU_PRODUCTION`, data residency, cross-border transfer controls).

## 1. Current state (verified 8 December 2026)

| Area | State |
|---|---|
| IaC (`infra/azure`) | One stack, NZ only. `location` defaults to `newzealandnorth`. Names hard-code `-nzn` (workspace, VNet, plan). Globally unique names use `uniqueString(resourceGroup().id)`, so a second resource group gets distinct Key Vault, registry, Postgres and app names |
| Database | One logical database named `stn` per stack |
| Backend | No jurisdiction concept. Privacy-request timing is NZ-shaped (working days; optional 25 Dec–15 Jan exclusion, `privacy_requests.py`) |
| Crisis resources | NZ regions only, `approval.status = provisional`, not clinically approved (D-SAFE-01) |
| Clinician registry | Authority is a free code (e.g. `nz_psychologists_board`); no jurisdiction field |
| Azure subscription | "Azure subscription 1": one storage account in New Zealand North, a portal dashboard in Australia Central. No budget set |

## 2. Recommended model: one full stack per jurisdiction

Deploy the existing template **twice**, into separate resource groups, with **nothing shared that holds or decrypts client data**.

| Resource | NZ stack | AU stack | Shared? |
|---|---|---|---|
| Resource group | `rg-stn-nz-<env>` | `rg-stn-au-<env>` | No |
| Region | New Zealand North | Australia East (recommended, see §4) | — |
| VNet, subnets, private endpoints | own | own; no peering to NZ | No |
| PostgreSQL Flexible Server | own; database `stn_nz_production` | own; database `stn_au_production` | No |
| Key Vault and data-encryption keys | own keys | own keys, never copied from NZ | No |
| Redis (rate limits) | own | own | No |
| App Service API | own hostname | own hostname | No |
| Log Analytics | own workspace in-region | own workspace in-region | No |
| Evidence storage (audit/dump WORM) | own | own | No |
| Container registry | — | — | **May be shared**: images hold code, not client data |
| Entra tenant | same STN tenant | same tenant, separate app registration per stack | Identity only |
| GitHub deploy identity | federated credential per environment | federated credential per environment | Separate credentials |

Why separate stacks and not one database with a `jurisdiction` column:
- A row-level filter is one bug away from a cross-border disclosure. Separate servers and keys make that impossible by construction.
- Each country's privacy regulator, retention rule and breach process can be evidenced per stack.
- Restore drills, key rotation and incident containment stay jurisdiction-scoped.

Directive names: the logical databases would be `stn_nz_production` / `stn_au_production`. PostgreSQL folds unquoted identifiers to lower case, so the upper-case names in the directive would need quoting everywhere. Recommend lower case.

## 3. Cross-border transfer controls

| Control | How |
|---|---|
| No replication between stacks | No VNet peering, no database replication, no shared storage. Geo-redundant backup stays `Disabled` (New Zealand North is non-paired; AU geo-backup would leave the chosen region's pair, so treat it as a privacy decision) |
| Each API refuses foreign-jurisdiction data | New `STN_JURISDICTION` (`nz`/`au`) app setting, required in hosted environments. The API refuses to start if it's missing, or if it doesn't match a value stamped into the database at migration time (`schema_meta.jurisdiction`) |
| Client moves between countries | Treated as an export under the source country's rules, plus a new registration in the destination. Requires a documented legal basis (NZ IPP 12; AU APP 8). No automated transfer path |
| Clinicians practising in both | Separate accounts per stack and separate registrations (NZ authorities vs AHPRA) |
| Analytics / reporting across both | Only aggregated, de-identified figures, produced inside each stack. No raw-data export path |
| Operators | Separate Azure RBAC groups per stack; break-glass access logged per stack |

## 4. Region choice for Australia (owner decision)

| Region | For | Against |
|---|---|---|
| **Australia East (Sydney)** | Widest service availability incl. zone-redundant PostgreSQL HA; paired with Australia Southeast | — |
| Australia Southeast (Melbourne) | Paired with East | Fewer services/zones |
| Australia Central (Canberra) | Government-focused | Restricted availability, higher cost; not needed for a private provider |

Recommendation: Australia East, geo-redundant backup off unless the privacy officer approves pairing to Australia Southeast (both onshore).

## 5. Backend changes needed for AU (not started)

| # | Change | Why | Needs clinical/legal input? |
|---|---|---|---|
| J-1 | `STN_JURISDICTION` setting + start-up check + `schema_meta.jurisdiction` stamp | §3 control | No |
| J-2 | Privacy-request clock per jurisdiction: NZ 20 working days; AU APP 12 "within 30 days" (calendar) for organisations | Statutory timing differs | Legal confirmation of AU rule and any state health-records Acts (e.g. Vic HRA, NSW HRIPA, ACT) |
| J-3 | Australian crisis-resource directory (national + state/territory) | Safety: NZ numbers are wrong in Australia | **Yes:** clinical lead approval, D-SAFE-01 equivalent for AU |
| J-4 | Registry authorities per jurisdiction (NZ Psychologists Board, Nursing Council, Medical Council / AHPRA national boards) with approved register hosts per stack | Directive §8 | Owner confirms the list |
| J-5 | Jurisdiction, discipline, service locations, state/territory fields on clinician and client records | Directive §7, §8 | Privacy review (data minimisation) |
| J-6 | Consent, privacy-notice and terms versions per jurisdiction | Different notices | Legal |
| J-7 | Breach-notification workflow per regulator (NZ OPC under Privacy Act 2020 Part 6; AU OAIC Notifiable Data Breaches) | Different thresholds and timing | Legal / privacy officer |

## 6. IaC changes needed (not started; Bicep CLI not yet installed locally)

1. Add `jurisdiction` param (`nz` | `au`); derive the region short code from `location` instead of hard-coding `-nzn`.
2. Add `australia-staging.bicepparam` / `australia-production.bicepparam` with `location = 'australiaeast'`.
3. Pass `STN_JURISDICTION` to the API app settings; tag every resource `jurisdiction`.
4. Database name from parameters (`stn_nz_production` / `stn_au_production`).
5. A GitHub environment per jurisdiction, each with its own federated credential and variables.
6. Validate with `az bicep build` and `az deployment group what-if` against an empty resource group before any deployment.

## 7. Owner decisions required

1. Approve the separate-stack model (§2).
2. Choose the Australian region (§4) and geo-backup policy.
3. Set an Azure monthly budget and alert before anything is provisioned. Two full production stacks roughly double the NZ estimate.
4. Confirm whether STN will actually deliver services in Australia before AU build work starts. AU adds legal, clinical (crisis directory) and registration obligations, not just infrastructure.
5. Engage legal counsel for J-2, J-6 and J-7, and the clinical lead for J-3.
