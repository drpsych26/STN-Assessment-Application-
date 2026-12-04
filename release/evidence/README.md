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
- Every artifact must be a non-empty file under `release/evidence/artifacts/` and match `artifact_sha256`. Other repository paths, empty files, symlinks and external URLs are rejected (the engine does not fetch remote payloads and cannot verify their checksums).
- Every approval and independent pen-test attestation must carry an Ed25519 signature over the canonical evidence record **and every other non-approval evidence record for the same gate and commit** (`gate_evidence`: gate, kind, commit, artifact, SHA-256, outcome, recorder, date). Record all of a gate's evidence first, then sign the approval; any later change, addition or removal of that gate's evidence invalidates the approval and it must be re-signed. The signing key ID must resolve to a trusted identity in protected runtime configuration `STN_APPROVER_TRUSTED_KEYS_JSON`; the public key, name, role, organisation and (for clinical approvers) registration identifier must match that trusted record. Missing trust configuration or invalid signatures block the gate. Clinical registration still requires a separate authoritative register check by the accountable reviewer.
- G08 must be performed by an organisation independent of STN. G13 stays blocked until G01–G12 pass.
- Separation of duties is enforced on trusted signing identities (same key ID, same public key, or same trusted name after Unicode NFKC, case and whitespace normalisation and removal of titles such as "Dr"): the G13 release authoriser must not approve any other gate, and one identity must not approve gates assigned to different roles. An approver must not be the recorder of any evidence record for the gate they approve.
- A `fail` record for the commit fails the gate.
- Synthetic CI runs and self-declared "done" statements are not release evidence for G04–G13. Evidence for those gates comes from the accountable people and environments named in each gate.

Do not put identifiable client information in artifacts. Store confidential documents in the controlled evidence store; create a non-identifying, signed evidence attestation artifact in the restricted release evidence checkout and record its SHA-256. Keep the approver trust-key JSON in protected runtime configuration, not in the repository. The organisation must establish and audit each trust anchor before accepting its signatures.

Run: `cd backend && python -m app.release_gates --commit <sha> --evidence ../release/evidence/current.json --format markdown`

## Trust anchor setup (owner, one-off)

The release-decision workflow job runs in the GitHub environment `production-release` and reads the trust anchors only from that environment's secret. Until this is done, every approval fails closed and no release can pass.

1. Repository Settings → Environments → New environment `production-release`. Add required reviewers (the release authoriser plus at least one other person), and restrict deployment branches to `main`.
2. Each approver generates their own Ed25519 key pair on a device they control and sends only the base64 raw public key. Verify each key out of band (in person or by video call) and check clinical registration on the public register before accepting it.
3. In that environment add the secret `STN_APPROVER_TRUSTED_KEYS_JSON`: a JSON object keyed by signing key ID, for example `{"<key id>": {"name": "...", "role": "clinical_lead", "organisation": "...", "registration_id": "...", "public_key": "<base64>"}}`. Give each person a different role; the engine refuses releases where one person holds keys for different roles or the release authoriser approves another gate.
4. Do not add it as a repository-level or organisation-level secret, and never commit it. Record who changed it and why; rotate a key by replacing its entry and re-signing affected approvals.
