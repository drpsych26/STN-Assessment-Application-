"""Release gate engine G01-G13 with evidence validation and a readiness dashboard.

A gate passes only when the evidence for the exact release commit is complete and valid.
Status is derived from evidence every time; it is never stored or set by hand.

What the engine checks (and does not check):
- Each gate lists the evidence kinds it needs and the approvals it needs (by role).
- Every record must name the release commit, an artifact and an outcome (pass or fail).
- Every artifact must be a non-empty regular file under release/evidence/artifacts/ at the
  evaluated checkout and match the recorded SHA-256. External URLs are rejected: the engine
  cannot fetch or verify them.
- Approvals need an approver name, role and organisation, an approver who is not the person
  who recorded any evidence for the gate, and an Ed25519 signature from a key in protected
  runtime configuration. The signature covers the approval record and every other evidence
  record for that gate and commit (kind, artifact path, SHA-256, outcome, recorder), so any
  change to the gate's evidence after signing invalidates the approval. Clinical approvals
  also need a professional registration identifier. The engine cannot confirm anyone's
  identity or registration; those are verified by the people accountable for the gate.
- Separation of duties is checked on trusted signing identities (key ID, public key or trusted
  name): the G13 release authoriser cannot have approved any other gate, and one identity
  cannot approve gates assigned to different roles.
- G08 (penetration test) must come from an organisation other than STN.
- G13 (final release authorisation) is blocked until G01-G12 have all passed.
- A failing record for the commit fails the gate, whatever else is recorded.

Technical readiness never implies clinical readiness: the dashboard reports each domain
separately, and the release is allowed only when every gate has passed.

Usage:
  python -m app.release_gates --commit <sha> --evidence <file.json> [--repo-root DIR]
                              [--format text|markdown|json] [--output FILE]
Exit status 0 only when every gate passed; 1 when the release is blocked; 2 on bad input.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

STN_ORGANISATION = "Supportive Therapy Network Limited"
DOMAINS = ("technical", "security", "privacy", "clinical", "deployment", "release")

EVIDENCE_KINDS = frozenset({
    "ci_run", "test_report", "uat_record", "idp_integration_report", "scoring_verification_report",
    "instrument_licence_register", "privacy_impact_assessment", "pen_test_report", "defect_register",
    "restore_drill_report", "infrastructure_validation_report", "approval",
})
APPROVER_ROLES = frozenset({
    "clinical_lead", "privacy_officer", "security_lead", "independent_security_tester",
    "operations_lead", "release_authoriser",
})
CLINICAL_ROLES = frozenset({"clinical_lead"})


@dataclass(frozen=True)
class Gate:
    gate_id: str
    name: str
    domain: str
    purpose: str
    evidence: tuple[str, ...]
    approvals: tuple[str, ...] = ()
    external_approver: bool = False
    requires_all_prior: bool = False


GATES: tuple[Gate, ...] = (
    Gate("G01", "Backend implementation complete", "technical",
         "The API, database and migrations for this release build and pass their full test suite.",
         ("ci_run", "test_report")),
    Gate("G02", "Customer onboarding verified", "technical",
         "Client registration, identity verification, consent and activation work end to end.",
         ("test_report", "uat_record")),
    Gate("G03", "Authentication and permissions verified", "security",
         "Sign-in, MFA, roles, organisation separation and record-level access work against the real identity provider.",
         ("test_report", "idp_integration_report", "approval"), ("security_lead",)),
    Gate("G04", "Clinical workflows validated", "clinical",
         "Assessment, review, sign-off and care-planning workflows are validated by clinicians in user acceptance testing.",
         ("uat_record", "approval"), ("clinical_lead",)),
    Gate("G05", "Assessment scoring verified", "clinical",
         "Every active instrument is licensed and its server-side scoring matches authoritative worked examples.",
         ("scoring_verification_report", "instrument_licence_register", "approval"), ("clinical_lead",)),
    Gate("G06", "Safety escalation verified", "clinical",
         "The escalation matrix is clinically approved and the escalation pathways pass end-to-end tests.",
         ("test_report", "approval"), ("clinical_lead",)),
    Gate("G07", "Privacy and security review passed", "privacy",
         "Privacy impact assessment completed and approved under the Privacy Act 2020 and HIPC 2020.",
         ("privacy_impact_assessment", "approval"), ("privacy_officer",)),
    Gate("G08", "Independent penetration testing passed", "security",
         "An independent tester has tested the release and no critical or high finding remains open.",
         ("pen_test_report",), ("independent_security_tester",), external_approver=True),
    Gate("G09", "All critical/high defects resolved and retested", "security",
         "The defect register shows no open critical or high defect, each with retest evidence.",
         ("defect_register", "approval"), ("security_lead",)),
    Gate("G10", "Database backup and restoration verified", "deployment",
         "A real restore of the target environment's database has been performed and verified.",
         ("restore_drill_report", "approval"), ("operations_lead",)),
    Gate("G11", "Production infrastructure validated", "deployment",
         "Production infrastructure is provisioned as defined and validated (TLS, keys, network, monitoring).",
         ("infrastructure_validation_report", "approval"), ("operations_lead",)),
    Gate("G12", "Clinical governance approval obtained", "clinical",
         "The accountable clinical lead approves this release for its stated clinical scope.",
         ("approval",), ("clinical_lead",)),
    Gate("G13", "Final production release authorisation", "release",
         "The owner authorises production release of this exact commit.",
         ("approval",), ("release_authoriser",), requires_all_prior=True),
)
GATE_IDS = {g.gate_id for g in GATES}

PASSED, FAILED, BLOCKED = "PASSED", "FAILED", "BLOCKED"
_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
ARTIFACT_ROOT = PurePosixPath("release/evidence/artifacts")
_HONORIFICS = frozenset({"dr", "doctor", "prof", "professor", "mr", "mrs", "ms", "miss", "mx", "sir", "dame"})


class EvidenceError(ValueError):
    """The evidence file itself is malformed (exit status 2)."""


@dataclass(frozen=True)
class Evidence:
    gate_id: str
    kind: str
    commit: str
    artifact: str
    artifact_sha256: str
    outcome: str
    recorded_by: str
    recorded_on: str
    approver: dict[str, str] | None = None
    signing_key_id: str | None = None
    signature: str | None = None


@dataclass
class GateResult:
    gate: Gate
    status: str
    reasons: list[str] = field(default_factory=list)
    missing_evidence: list[str] = field(default_factory=list)
    missing_approvals: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class ReleaseDecision:
    commit: str
    results: list[GateResult]

    @property
    def allowed(self) -> bool:
        return all(r.status == PASSED for r in self.results)

    def domain_readiness(self) -> dict[str, str]:
        out = {}
        for domain in DOMAINS:
            statuses = [r.status for r in self.results if r.gate.domain == domain]
            out[domain] = "READY" if statuses and all(s == PASSED for s in statuses) else "NOT READY"
        return out


def parse_evidence(items: Any) -> list[Evidence]:
    if not isinstance(items, list):
        raise EvidenceError("Evidence file must contain a JSON list of records.")
    records = []
    required = ("gate_id", "kind", "commit", "artifact", "artifact_sha256", "outcome", "recorded_by", "recorded_on")
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise EvidenceError(f"Record {index} is not an object.")
        unknown = set(item) - set(required) - {"approver", "signing_key_id", "signature"}
        if unknown:
            raise EvidenceError(f"Record {index} has unknown fields: {', '.join(sorted(unknown))}.")
        missing = [k for k in required if not isinstance(item.get(k), str) or not item[k].strip()]
        if missing:
            raise EvidenceError(f"Record {index} is missing: {', '.join(missing)}.")
        approver = item.get("approver")
        if approver is not None and (not isinstance(approver, dict)
                                     or not all(isinstance(v, str) for v in approver.values())):
            raise EvidenceError(f"Record {index}: approver must be an object of strings.")
        for optional in ("signing_key_id", "signature"):
            if item.get(optional) is not None and (not isinstance(item[optional], str) or not item[optional].strip()):
                raise EvidenceError(f"Record {index}: {optional} must be a non-empty string when supplied.")
        records.append(Evidence(**{k: item[k].strip() for k in required}, approver=approver,
                                 signing_key_id=item.get("signing_key_id"), signature=item.get("signature")))
    return records


def load_evidence(path: Path) -> list[Evidence]:
    try:
        return parse_evidence(json.loads(path.read_text(encoding="utf-8")))
    except json.JSONDecodeError as exc:
        raise EvidenceError(f"{path} is not valid JSON: {exc}") from exc


def normalise_name(name: str) -> str:
    """Comparable form of a person's name: Unicode NFKC, case-folded, whitespace and punctuation
    collapsed, leading honorifics (Dr, Prof, ...) removed."""
    text = unicodedata.normalize("NFKC", name or "").casefold()
    text = re.sub(r"[^\w\s-]", " ", text)
    words = text.split()
    while words and words[0] in _HONORIFICS:
        words.pop(0)
    return " ".join(words)


def _evidence_digest_entry(e: Evidence) -> dict[str, str]:
    return {"gate_id": e.gate_id, "kind": e.kind, "commit": e.commit, "artifact": e.artifact,
            "artifact_sha256": e.artifact_sha256, "outcome": e.outcome, "recorded_by": e.recorded_by,
            "recorded_on": e.recorded_on}


def _bound_evidence(e: Evidence, gate_records: Iterable[Evidence]) -> list[Evidence]:
    """The other evidence records for the same gate and commit that an approval signature covers.

    Approval records are signed individually and are not part of another approval's payload."""
    return [r for r in gate_records
            if r is not e and r.gate_id == e.gate_id and r.commit == e.commit and r.kind != "approval"]


def approval_payload(e: Evidence, gate_records: Iterable[Evidence] = ()) -> bytes:
    """Canonical bytes signed by an authorised approver.

    Covers the approval record itself and every other non-approval evidence record for the same gate
    and commit, so repointing, re-hashing, adding or removing gate evidence invalidates the signature."""
    bound = sorted((_evidence_digest_entry(r) for r in _bound_evidence(e, gate_records)),
                   key=lambda v: json.dumps(v, sort_keys=True, ensure_ascii=False))
    value = {
        "gate_id": e.gate_id, "kind": e.kind, "commit": e.commit, "artifact": e.artifact,
        "artifact_sha256": e.artifact_sha256, "outcome": e.outcome, "recorded_by": e.recorded_by,
        "recorded_on": e.recorded_on, "approver": e.approver, "signing_key_id": e.signing_key_id,
        "gate_evidence": bound,
    }
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _trusted_approver_keys() -> dict[str, Any]:
    """Load trust anchors from protected runtime configuration, never from the candidate repository."""
    raw = os.getenv("STN_APPROVER_TRUSTED_KEYS_JSON", "").strip()
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def _verify_approver_signature(e: Evidence, gate_records: Iterable[Evidence] = ()) -> str | None:
    if not e.signing_key_id or not e.signature:
        return "approval requires signing_key_id and an Ed25519 signature"
    trusted = _trusted_approver_keys()
    key_record = trusted.get(e.signing_key_id)
    if not isinstance(key_record, dict):
        return "approver signing key is not present in protected STN_APPROVER_TRUSTED_KEYS_JSON"
    approver = e.approver or {}
    for field in ("name", "role", "organisation"):
        if key_record.get(field) != approver.get(field):
            return f"approver.{field} does not match the trusted signing-key identity"
    if approver.get("role") in CLINICAL_ROLES and key_record.get("registration_id") != approver.get("registration_id"):
        return "clinical registration identifier does not match the trusted signing-key identity"
    try:
        public_bytes = base64.b64decode(key_record.get("public_key", ""), validate=True)
        signature_bytes = base64.b64decode(e.signature, validate=True)
        public_key = Ed25519PublicKey.from_public_bytes(public_bytes)
        public_key.verify(signature_bytes, approval_payload(e, gate_records))
    except (ValueError, TypeError, binascii.Error, InvalidSignature):
        return "approver signature is invalid"
    return None


def _record_problems(e: Evidence, gate: Gate, repo_root: Path, today: date,
                     gate_records: Iterable[Evidence] = ()) -> tuple[list[str], list[str]]:
    """Return (problems, notes) for one record. Any problem makes the record invalid.

    gate_records are all records for this gate and commit; approvals must be signed over them."""
    gate_records = list(gate_records)
    problems: list[str] = []
    notes: list[str] = []
    label = f"{e.kind} record by {e.recorded_by}"
    if e.kind not in EVIDENCE_KINDS:
        problems.append(f"{label}: unknown evidence kind")
    elif e.kind not in gate.evidence:
        problems.append(f"{label}: kind is not used by {gate.gate_id}")
    if e.outcome not in {"pass", "fail"}:
        problems.append(f"{label}: outcome must be 'pass' or 'fail'")
    try:
        recorded = date.fromisoformat(e.recorded_on)
        if recorded > today:
            problems.append(f"{label}: recorded_on is in the future")
    except ValueError:
        problems.append(f"{label}: recorded_on must be YYYY-MM-DD")
    if not _SHA256.match(e.artifact_sha256):
        problems.append(f"{label}: artifact_sha256 must be 64 lowercase hex characters")
    elif e.artifact.startswith("https://"):
        problems.append(f"{label}: external artifact URLs are not accepted; the engine cannot fetch and verify their contents")
    elif e.artifact.startswith(("http://", "file:")) or "://" in e.artifact:
        problems.append(f"{label}: artifact must be a repository path or an https URL")
    else:
        rel = PurePosixPath(e.artifact)
        if rel.is_absolute() or ".." in rel.parts:
            problems.append(f"{label}: artifact path must be relative and inside the repository")
        elif rel.parts[:len(ARTIFACT_ROOT.parts)] != ARTIFACT_ROOT.parts or len(rel.parts) <= len(ARTIFACT_ROOT.parts):
            problems.append(f"{label}: artifact must be a file under {ARTIFACT_ROOT}/")
        else:
            target = repo_root / rel
            cursor = repo_root
            has_symlink = False
            for part in rel.parts:
                cursor = cursor / part
                if cursor.is_symlink():
                    has_symlink = True
                    break
            if has_symlink:
                problems.append(f"{label}: artifact paths cannot contain symlinks")
            elif not target.exists():
                problems.append(f"{label}: artifact {e.artifact} does not exist at this checkout")
            else:
                try:
                    resolved_root = (repo_root / ARTIFACT_ROOT).resolve(strict=True)
                    resolved_target = target.resolve(strict=True)
                except (OSError, RuntimeError):
                    problems.append(f"{label}: artifact path could not be resolved safely")
                else:
                    if not resolved_target.is_relative_to(resolved_root):
                        problems.append(f"{label}: artifact path resolves outside the repository evidence root")
                    elif not resolved_target.is_file():
                        problems.append(f"{label}: artifact {e.artifact} does not exist at this checkout")
                    elif resolved_target.stat().st_size == 0:
                        problems.append(f"{label}: artifact {e.artifact} is empty")
                    elif hashlib.sha256(resolved_target.read_bytes()).hexdigest() != e.artifact_sha256:
                        problems.append(f"{label}: artifact {e.artifact} does not match its recorded SHA-256")
    if e.kind == "approval" or gate.external_approver:
        a = e.approver or {}
        signature_problem = _verify_approver_signature(e, gate_records)
        if signature_problem:
            problems.append(f"{label}: {signature_problem}")
        for key in ("name", "role", "organisation"):
            if not a.get(key, "").strip():
                problems.append(f"{label}: approver.{key} is required")
        role = a.get("role", "")
        if role and role not in APPROVER_ROLES:
            problems.append(f"{label}: approver role '{role}' is not recognised")
        if role in CLINICAL_ROLES:
            if not a.get("registration_id", "").strip():
                problems.append(f"{label}: clinical approvals need approver.registration_id")
            else:
                notes.append(f"{label}: registration {a['registration_id']} must be checked on the public register; "
                             "the engine does not verify it")
        approver_names = {normalise_name(a.get("name", ""))} - {""}
        key_record = _trusted_approver_keys().get(e.signing_key_id or "")
        if isinstance(key_record, dict) and isinstance(key_record.get("name"), str):
            approver_names |= {normalise_name(key_record["name"])} - {""}
        recorders = {normalise_name(r.recorded_by) for r in gate_records + [e]}
        if approver_names & recorders:
            problems.append(f"{label}: the approver cannot be the person who recorded the evidence")
        if gate.external_approver and a.get("organisation", "").strip().lower() == STN_ORGANISATION.lower():
            problems.append(f"{label}: {gate.gate_id} must be carried out by an organisation independent of STN")
    return problems, notes


def _signing_identity_groups(approvals: list[Evidence]) -> list[list[Evidence]]:
    """Group approval records by trusted signing identity.

    Two approvals belong to the same identity when they share a signing key ID, the same trusted
    public key, or the same normalised trusted name. Grouping is transitive."""
    trusted = _trusted_approver_keys()
    parent = list(range(len(approvals)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen: dict[tuple[str, str], int] = {}
    for index, e in enumerate(approvals):
        record = trusted.get(e.signing_key_id or "")
        record = record if isinstance(record, dict) else {}
        markers = [("key_id", e.signing_key_id or "")]
        if isinstance(record.get("public_key"), str):
            markers.append(("public_key", record["public_key"].strip()))
        name = normalise_name(record["name"]) if isinstance(record.get("name"), str) else ""
        markers.append(("name", name or normalise_name((e.approver or {}).get("name", ""))))
        for marker in markers:
            if not marker[1]:
                continue
            if marker in seen:
                parent[find(index)] = find(seen[marker])
            else:
                seen[marker] = index
    groups: dict[int, list[Evidence]] = {}
    for index, e in enumerate(approvals):
        groups.setdefault(find(index), []).append(e)
    return list(groups.values())


def _separation_of_duties(approvals: list[Evidence]) -> dict[str, list[str]]:
    """Return gate_id -> reasons for approvals that break separation of duties."""
    final_gate = next(g.gate_id for g in GATES if g.requires_all_prior)
    violations: dict[str, list[str]] = {}
    for group in _signing_identity_groups(approvals):
        keys = ", ".join(sorted({e.signing_key_id or "?" for e in group}))
        gates = sorted({e.gate_id for e in group})
        roles = sorted({(e.approver or {}).get("role", "") for e in group})
        if final_gate in gates and len(gates) > 1:
            others = [g for g in gates if g != final_gate]
            reason = (f"separation of duties: the {final_gate} release authoriser (signing key {keys}) "
                      f"also approved {', '.join(others)}")
            for gate_id in gates:
                violations.setdefault(gate_id, []).append(reason)
        if len(roles) > 1:
            reason = (f"separation of duties: one signing identity (key {keys}) approved gates for "
                      f"different roles ({', '.join(roles)}: {', '.join(gates)})")
            for gate_id in gates:
                violations.setdefault(gate_id, []).append(reason)
    return violations


def evaluate(commit: str, evidence: Iterable[Evidence], repo_root: Path, today: date | None = None) -> ReleaseDecision:
    if not _SHA40.match(commit):
        raise EvidenceError("The release commit must be 40 lowercase hexadecimal characters.")
    today = today or date.today()
    records = list(evidence)
    for e in records:
        if e.gate_id not in GATE_IDS:
            raise EvidenceError(f"Unknown gate {e.gate_id!r} in evidence.")
    # Phase 1: validate each record against its gate.
    checked: dict[str, tuple[list[Evidence], list[Evidence], list[str], list[str]]] = {}
    for gate in GATES:
        mine = [e for e in records if e.gate_id == gate.gate_id]
        current = [e for e in mine if e.commit == commit]
        valid: list[Evidence] = []
        reasons: list[str] = []
        notes: list[str] = []
        if mine and not current:
            reasons.append("evidence exists only for other commits")
        for e in current:
            problems, record_notes = _record_problems(e, gate, repo_root, today, current)
            notes.extend(record_notes)
            if problems:
                reasons.extend(problems)
            else:
                valid.append(e)
        checked[gate.gate_id] = (mine, valid, reasons, notes)
    # Phase 2: separation of duties across every valid, signed approval in the release.
    signed = [e for gate in GATES for e in checked[gate.gate_id][1]
              if e.approver and e.signing_key_id and (e.kind == "approval" or gate.external_approver)]
    sod = _separation_of_duties(signed)
    # Phase 3: gate status.
    results: list[GateResult] = []
    for gate in GATES:
        mine, valid, reasons, notes = checked[gate.gate_id]
        current = [e for e in mine if e.commit == commit]
        result = GateResult(gate, BLOCKED, reasons=list(reasons), notes=list(notes))
        result.reasons.extend(sod.get(gate.gate_id, []))
        failing = [e for e in valid if e.outcome == "fail"]
        passing = [e for e in valid if e.outcome == "pass"]
        result.missing_evidence = [k for k in gate.evidence if not any(e.kind == k for e in passing)]
        approved_roles = {(e.approver or {}).get("role") for e in passing if e.approver}
        result.missing_approvals = [r for r in gate.approvals if r not in approved_roles]
        if gate.requires_all_prior:
            not_passed = [r.gate.gate_id for r in results if r.status != PASSED]
            if not_passed:
                result.reasons.append(f"blocked until {', '.join(not_passed)} pass")
        if failing:
            result.status = FAILED
            result.reasons.insert(0, f"{len(failing)} failing record(s) for this commit")
        elif not current and not mine:
            result.reasons.insert(0, "no evidence recorded")
        if result.status != FAILED and not result.missing_evidence and not result.missing_approvals \
                and not result.reasons:
            result.status = PASSED
        results.append(result)
    return ReleaseDecision(commit, results)


def render_text(d: ReleaseDecision) -> str:
    lines = []
    for r in d.results:
        why = "; ".join(r.reasons + [f"missing evidence: {', '.join(r.missing_evidence)}"] * bool(r.missing_evidence)
                        + [f"missing approval: {', '.join(r.missing_approvals)}"] * bool(r.missing_approvals))
        lines.append(f"{r.gate.gate_id} {r.status:8} {r.gate.name}{' - ' + why if why else ''}")
    lines.append(f"RELEASE {'ALLOWED' if d.allowed else 'BLOCKED'} for {d.commit}")
    return "\n".join(lines)


def render_markdown(d: ReleaseDecision) -> str:
    counts = {s: sum(r.status == s for r in d.results) for s in (PASSED, FAILED, BLOCKED)}
    out = [
        "# STN release readiness",
        "",
        f"**Release commit:** `{d.commit}`  ",
        f"**Decision:** {'RELEASE ALLOWED' if d.allowed else 'RELEASE BLOCKED'}  ",
        f"**Gates:** {counts[PASSED]} passed, {counts[FAILED]} failed, {counts[BLOCKED]} blocked",
        "",
        "Generated by `python -m app.release_gates` from committed evidence. Technical readiness does not "
        "imply clinical, privacy or release approval; each domain is reported separately.",
        "",
        "## Readiness by domain",
        "",
        "| Domain | Readiness | Gates |",
        "|---|---|---|",
    ]
    for domain, state in d.domain_readiness().items():
        gates = ", ".join(f"{r.gate.gate_id} {r.status.lower()}" for r in d.results if r.gate.domain == domain)
        out.append(f"| {domain.capitalize()} | {state} | {gates} |")
    out += ["", "## Gates", "", "| Gate | Domain | Status | Missing evidence | Missing approvals | Reasons |",
            "|---|---|---|---|---|---|"]
    for r in d.results:
        cell = lambda xs: "<br>".join(xs).replace("|", "\\|") if xs else "-"  # noqa: E731
        out.append(f"| {r.gate.gate_id} {r.gate.name} | {r.gate.domain} | **{r.status}** | {cell(r.missing_evidence)} "
                   f"| {cell(r.missing_approvals)} | {cell(r.reasons)} |")
    notes = [n for r in d.results for n in r.notes]
    if notes:
        out += ["", "## Items the engine could not verify", ""] + [f"- {n}" for n in notes]
    out += ["", "## Gate definitions", "", "| Gate | Purpose | Evidence | Approvals |", "|---|---|---|---|"]
    for g in GATES:
        extra = " (approver must be independent of STN)" if g.external_approver else ""
        extra += " (only after G01-G12 pass)" if g.requires_all_prior else ""
        out.append(f"| {g.gate_id} | {g.purpose} | {', '.join(g.evidence)} | {', '.join(g.approvals) or '-'}{extra} |")
    return "\n".join(out) + "\n"


def render_json(d: ReleaseDecision) -> str:
    return json.dumps({
        "commit": d.commit,
        "allowed": d.allowed,
        "domains": d.domain_readiness(),
        "gates": [{"gate_id": r.gate.gate_id, "name": r.gate.name, "domain": r.gate.domain, "status": r.status,
                   "missing_evidence": r.missing_evidence, "missing_approvals": r.missing_approvals,
                   "reasons": r.reasons, "notes": r.notes} for r in d.results],
    }, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.release_gates", description=__doc__.split("\n\n")[0])
    parser.add_argument("--commit", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--format", choices=("text", "markdown", "json"), default="text")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        decision = evaluate(args.commit, load_evidence(args.evidence), args.repo_root.resolve())
    except (EvidenceError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rendered = {"text": render_text, "markdown": render_markdown, "json": render_json}[args.format](decision)
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered if rendered.endswith("\n") else rendered + "\n")
    return 0 if decision.allowed else 1


if __name__ == "__main__":
    raise SystemExit(main())
