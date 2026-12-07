# GitHub Copilot instructions for STN

Follow the repository-wide rules in `/AGENTS.md`. These additional instructions apply when using GitHub Copilot or Copilot coding agent.

- Work only on the assigned issue and a dedicated feature branch; never commit directly to `main`.
- Do not merge, deploy, publish, alter repository settings or change secrets.
- Use synthetic data only. Never place client or health information in prompts, code, tests, logs or commits.
- Do not reproduce proprietary/licensed questionnaire wording without documented permission in the controlled instrument register.
- Preserve disabled-by-default clinical scoring and safety features. Do not invent diagnostic thresholds, clinical rules, crisis pathways or escalation timings.
- Treat all clinical logic as requiring registered-clinician review and sign-off.
- Do not claim clinical validation, regulatory compliance, production readiness or passing tests without evidence.
- Keep changes small and include tests where appropriate.
- In the pull request, list files changed, exact tests run/results, security/privacy/licensing considerations, clinical implications and outstanding human decisions.
- If the task requires a clinical, privacy, security, licensing or infrastructure decision that is not documented, stop and ask rather than guessing.
