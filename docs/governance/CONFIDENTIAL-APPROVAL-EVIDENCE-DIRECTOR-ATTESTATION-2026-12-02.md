# Confidential approval evidence — Director attestation

**Attestation recorded:** 2 December 2026  
**Attesting party:** Director, Supportive Therapy Network Limited  
**Classification:** Confidential governance metadata — do not publish underlying approval documents, personal information, registration identifiers, signatures or confidential schedules in this repository.

## Director's confirmation

The Director confirms that STN holds confidential external approval and sign-off documents relevant to clinical, professional, operational and governance readiness. The Director instructs that these documents remain confidential and are not to be uploaded to the public website or committed to the source repository. The Director confirms that the relevant evidence can be made available through a controlled confidential review process when required for release verification.

This confirmation is recorded as an owner/director attestation. It is not a copy of the underlying documents, and it does not purport to independently authenticate an issuer, signature, professional registration, approval scope, date, expiry or applicability to a specific software release.

## How this affects development

1. Engineering, integration, testing, documentation and non-production remediation are to continue without waiting for confidential documents to be published or copied into GitHub.
2. The absence of public copies must not be described as proof that the Director does not hold approvals.
3. The underlying evidence is to be indexed using confidential reference identifiers and reviewed only by authorised people through an appropriately secure channel.
4. The evidence review must record, at minimum, document/reference identifier, issuer, approver authority or registration verification where applicable, approval scope, date, version/release applicability, expiry/review date and reviewer outcome.
5. No confidential document contents, signatures, client information, registration identifiers or security credentials are to be committed to this repository.
6. Release gates that depend on external approvals may be marked **Director-attested — confidential evidence held; controlled verification pending** while the controlled review is pending. They must not be represented as independently verified or formally passed until the designated reviewer records the evidence check.
7. This attestation does not itself authorise production deployment, identifiable client processing, clinical use, instrument activation or bypass of technical release controls.

## Evidence handling and release control

Maintain a separate restricted evidence index outside the public website and ordinary source history. The index should contain only the minimum metadata needed to locate and verify each instrument. Store the underlying documents in an access-controlled location with audit logging and an identified custodian.

When controlled review is completed, update the relevant gate record against the exact release candidate commit. If an approval has conditions, limitations or an expiry, preserve those conditions in the gate record.

## Status language

Use the following exact distinction in project reporting:

- **Director-attested:** the Director confirms that confidential approval evidence is held.
- **Controlled verification pending:** an authorised reviewer has not yet completed and recorded the evidence check for the relevant release.
- **Evidence verified:** the authorised reviewer has inspected the underlying evidence and recorded its authenticity, scope and exact release applicability.
- **Gate approved:** the named approval authority has formally approved the gate with the required technical and governance evidence.

This record is an administrative handling instruction and attestation record, not a clinical opinion, legal opinion, privacy certification, security certification or production release approval.
