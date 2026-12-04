> **CONTROLLING EVIDENCE STATUS — 2 DECEMBER 2026:** The current STN Master Status, Evidence Audit & Continuation Plan records **0 of 37** required governance, clinical, legal, privacy, security and operational instruments as fully signed and evidence-verified. This status supersedes any earlier owner-reported statements in this document that clinical validation, CR-01, D-SAFE decisions, instrument permissions or other external approvals are complete. Such statements are retained only as historical reports; they are not verified approvals and must not be used to pass a release gate. An item can be marked verified only after the underlying source, issuer, signature, approver credentials, scope, date and exact release-version applicability have been checked and recorded.
>
> **RELEASE RESTRICTION:** Synthetic data and non-production environments only. Do not process identifiable client health information, onboard live participants or authorise production clinical use until all applicable gates are independently verified and formally signed for one exact release candidate.

# Clinical dependencies (decisions engineering must not make)

**Updated:** 1 December 2026. The owner reports that clinical validation is complete and that clinical approval has been made (controlled reference CR-01, held privately); the signed artifact and exact-version scope have not been independently verified in this repository. This register tracks the remaining decision-level and release-version mapping. Items below must not be described as rejected or as proof that no approval exists; where the CR-01 schedule has not been mapped, the status is **approval evidence mapping pending**. Engineering must not invent or alter clinical policy.

| ID | Decision | Where the placeholder lives | Default until decided |
|---|---|---|---|
| D-SAFE-01 | Out-of-hours pathway; who is notified of escalations and how quickly; client-facing crisis wording | SAFETY-ESCALATION-MATRIX.md, crisis_resources.json, notification configuration | Owning clinician and approved roster; crisis panel remains provisional |
| D-SAFE-02 | Escalation tiers and acknowledgement windows | STN_SAFETY_ACK_MINUTES | Existing values are placeholders only |
| D-SAFE-03 | Approved escalation resolution codes | safety_escalations.py | Draft codes only |
| D-SAFE-04 | Whether the opener may resolve an urgent/emergency escalation alone | Safety escalation workflow | Existing default is not a clinical approval |
| D-SAFE-05 | Which assessment answers trigger escalation and at which tier | Assessment/safety workflow | No automated answer-based escalation; clinician judgement only |
| D-SAFE-06 | Disposal blocked during unresolved escalation and required privacy approval | governance.py | Disposal remains blocked pending policy confirmation |
| D-SAFE-07 | What documentation may resolve a safety escalation without an independent (second-clinician) sign-off | safety_escalations.py `resolve()`, SAFETY-ESCALATION-MATRIX.md | Only an assessment of the client signed off by another clinician at or after the escalation was opened; cases without one stay open |
| C-01 | Activate PHQ-9/GAD-7 scoring for clinical use (G05) | STN_ACTIVE_INSTRUMENTS | None active |
| C-02 | Missing-item rule for scored instruments | scoring.py | No total if any item is missing |
| C-03 | PHQ-9 item 9 handling beyond clinician-review flag | scoring.py | Flag only; no automated risk classification |
| C-04 | Permissions for PCL-5, ASRS-5, AUDIT-C, DAST-10, K10, WHODAS 2.0 and C-SSRS | Instrument register | Not implemented/activated until written permissions are evidenced |
| C-05 | Human verification of regional crisis-team numbers against the authoritative directory, including ambiguous regions | crisis_resources.json | Unconfirmed numbers must not be relied on or published as verified |
| C-06 | Approve Whole Person Initial Assessment content version and paper-pilot outcome | Clinical source and paper-pilot records | Prototype only |
| C-07 | Clinical governance approval for any release (G04, G05, G06, G12) | release/evidence/ | Blocked |

## Required approval record

For each decision retain: exact decision text, rationale, source evidence, risk/limitations, applicable assessment and software versions, approver full name, NZ registration identifier and scope, date, signature, reviewer (where required), and controlled evidence reference.

A developer or AI system may prepare the decision pack and implement an approved decision. It must not sign, impersonate a registered clinician, or mark a clinical dependency complete.
