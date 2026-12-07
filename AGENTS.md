# STN repository agent instructions

These instructions apply to all AI coding agents and automated contributors working in this repository.

## Operating rules

1. Work only on the explicitly assigned task and on a dedicated branch. Do not push directly to `main`.
2. Before editing, inspect the relevant code, tests, documentation, open issues and current branch state. Report assumptions and likely impact.
3. Keep changes minimal, reversible and scoped. Do not refactor unrelated code.
4. Never merge pull requests, deploy, publish releases, alter repository visibility, change access controls, or modify production infrastructure.
5. Never access, create, copy, log or commit identifiable client information, health information, credentials, tokens, signing keys or production data. Use synthetic fixtures only.
6. Do not add or reproduce licensed assessment instrument wording unless the repository's controlled instrument register explicitly confirms permission for the intended use.
7. Do not enable clinical scoring, diagnosis, risk stratification, safety escalation or treatment recommendations by inference. Preserve existing disabled-by-default controls.
8. Treat clinical safety rules, thresholds, instrument selection, skip logic, escalation timing and care recommendations as clinician-governed. Flag uncertainty; do not invent a clinical decision.
9. Do not represent the application as clinically validated, client-ready or approved for production.
10. Do not change hosting, residency, privacy, retention, backup, identity, authentication or data-processing settings without an explicit approved task.

## Required task workflow

- State the issue/task, files expected to change and acceptance criteria before editing.
- Create or use a task-specific branch from the current approved base.
- Run the narrowest relevant tests, then broader available checks where practical.
- Record exact commands, results, skipped tests and environmental limitations. Never claim a test passed if it was not run.
- Review the final diff for secrets, personal data, unrelated changes, licence concerns and unsafe clinical behaviour.
- Open a pull request with a concise summary, risk assessment, test evidence and unresolved questions.
- Request human review. Do not self-approve or merge.

## Clinical and security release gate

Code changes are not clinical approval. Production release remains prohibited until the required registered-clinician sign-off, instrument licensing evidence, privacy/security review, penetration-test remediation, backup/recovery evidence and approved escalation procedures are recorded by the responsible humans.

## Agent handover format

For every task, report:
- Task and branch
- Files changed
- Behaviour changed (or explicitly none)
- Tests run and exact results
- Security/privacy/licensing review
- Clinical implications and required clinician decisions
- Remaining blockers
- Pull request link, if created
