# Copilot instructions

Read `AGENTS.md` at the repo root first: it holds the commands, the lifecycle, the conventions and the
boundaries for every agent in this repo. This file repeats only the rules that must hold in a client that does
not read `AGENTS.md`.

- **People approve the gates.** Never set `status: approved` in a spec, design or tasks file, and never edit an
  approved `spec.md` or `design.md`. If one is wrong, stop and ask.
- **Branches.** Never commit or push to `master` or `AINative_Develop`, and never force-push them. Work on
  `feat/<id>-slug` or `fix/<work-item>-<slug>`, cut from the latest `AINative_Develop`.
- **Pull requests are drafts.** Open them with `gh pr create --draft`. A person marks the PR ready, approves and
  merges it.
- **Secrets.** Never read or print `.env*`, `*.pem`, `*.key` or `secrets/`.

The hooks in `.github/hooks/ainative.json` block these locally only where the Copilot client runs hooks (VS Code
with `chat.useHooks`, the Copilot CLI, the cloud agent). Elsewhere they are advisory:
the workflow's spec gate, `CODEOWNERS` and branch protection are the gates.

- Procedures (`.github/skills/`): `/adopt-stack`, `/bugfix`, `/design`, `/implement`, `/retro`, `/spec`, `/tasks`, `/verify`.
- Custom agents (`.github/agents/`): `code-reviewer`, `security-reviewer`, `test-writer`.
