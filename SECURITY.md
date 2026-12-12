# Security and clinical safety

## Rules for this repository

- Never use real identifiable client data in this repository, its tests, CI or any prototype. Synthetic data only.
- Do not store secrets in source control. Signing keys and deployment credentials live in GitHub environment secrets or Azure Key Vault.
- **Keep this repository private** while the content and clinical governance remain under review. Visibility is an owner setting (Settings → General → Danger Zone). The public website is a separate repository (`STN-Website`) and does not depend on this one.
- Prototype scoring and safety flags are demonstrative only and are not validated clinical rules. Server-side scoring is disabled until clinical approval (`STN_ACTIVE_INSTRUMENTS`).
- Licensed questionnaire wording must not be published without confirmed permission (see `docs/clinical/INSTRUMENT-REGISTER.md` once merged).
- Production deployment requires formal clinical governance, instrument licensing review, privacy/security assessment, penetration testing, backup/recovery planning and clinician-approved escalation procedures.

## Reporting a vulnerability

Please report security issues **privately**: either through GitHub's private vulnerability reporting for this repository (if enabled) or by email to privacy@supportivetherapy.network with "Security" in the subject. Do not open a public issue, and do not include real personal or health information in the report.

We will acknowledge reports as soon as practicable. This is a pre-release, non-live codebase: there is no production system holding client data.

## Repository visibility and historical exposure — 12 December 2026

- **Current verified repository visibility:** PUBLIC. The repository metadata was checked on 12 December 2026. This contradicts the private-repository requirement above and must be corrected by an owner with repository-settings access.
- The 1 December 2026 note incorrectly recorded the repository as private. It has been superseded by this current metadata check.
- Change the assessment repository to PRIVATE in GitHub Settings → General → Danger Zone → Change repository visibility. Confirm the effects before proceeding. The separate public STN website repository does not depend on this application repository.
- Changing visibility to private does not erase the period of public availability, remove prior Git history, or guarantee removal of third-party caches, forks, clones or downloaded copies. Public forks are not made private automatically.
- The historical note identified five files under `reference/source-html/` containing wording for ASRS-5, PCL-5, DAST-10 and C-SSRS. Their licensing/permission status must be checked against the controlled instrument register before any redistribution or restoration to a public repository.
- The historical 25 November automated scan reported no secrets, key files, real client identifiers, real email addresses or phone numbers on `main` or open PR branches at that time. This is a dated scan result, not a current security certification.
- Follow-up work: change visibility to private; review access and collaborator permissions; assess any prior forks/clones or public copies where technically possible; and obtain a current secret/dependency scan against the exact release candidate.

## Known exposure (25 November 2026) — historical

- The repository was reported **public**, contrary to the rule above. The repository is now private as recorded in the 1 December 2026 status above.
- `reference/source-html/` (5 files) contained question wording from instruments whose licences were not confirmed for STN (ASRS-5, PCL-5, DAST-10, C-SSRS). Making the repository private is a containment step; deleting the files now would not remove them from public history. Decide whether they stay in the repository once private and once licences are confirmed.
- Automated checks reported no secrets, key files, real client identifiers, real email addresses or phone numbers on `main` or the open PR branches on 25 November 2026. A fresh scan is still required for the current candidate.
