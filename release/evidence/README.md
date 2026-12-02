# Release gate evidence (G01–G13)

`current.json` holds the evidence for the next release candidate. It is a JSON list; each record is one piece of evidence for one gate and one exact commit:

```json
{
  "gate_id": "G10",
  "kind": "restore_drill_report",
  "commit": "<40-character release commit SHA>",
  "artifact": "release/evidence/artifacts/2026-12-01-staging-restore.pdf",
  "artifact_sha256": "<sha256 of that file>",
  "outcome": "pass",
  "recorded_by": "<person who recorded it>",
  "recorded_on": "YYYY-MM-DD",
  "approver": {"name": "...", "role": "operations_lead", "organisation": "...", "registration_id": "clinical approvals only"}
}
```

Rules the engine enforces (`backend/app/release_gates.py`):

- Each gate needs specific evidence kinds and approval roles; see the gate table in the generated dashboard.
- Evidence lives on `main`, never in the candidate commit (a commit cannot name its own hash). The candidate must already be on `main`.
- Every artifact must be a repository-relative file in the controlled evidence checkout and match `artifact_sha256`. External URLs are rejected because the engine does not fetch their payloads and cannot verify their checksums.
- Every approval and independent pen-test attestation must carry an Ed25519 signature over the canonical evidence record. The signing key ID must resolve to a trusted identity in protected runtime configuration `STN_APPROVER_TRUSTED_KEYS_JSON`; the public key, name, role, organisation and (for clinical approvers) registration identifier must match that trusted record. Missing trust configuration or invalid signatures block the gate. Clinical registration still requires a separate authoritative register check by the accountable reviewer.
- G08 must be performed by an organisation independent of STN. G13 stays blocked until G01–G12 pass.
- A `fail` record for the commit fails the gate.
- Synthetic CI runs and self-declared "done" statements are not release evidence for G04–G13. Evidence for those gates comes from the accountable people and environments named in each gate.

Do not put identifiable client information in artifacts. Store confidential documents in the controlled evidence store; create a non-identifying, signed evidence attestation artifact in the restricted release evidence checkout and record its SHA-256. Keep the approver trust-key JSON in protected runtime configuration, not in the repository. The organisation must establish and audit each trust anchor before accepting its signatures.

Run: `cd backend && python -m app.release_gates --commit <sha> --evidence ../release/evidence/current.json --format markdown`
