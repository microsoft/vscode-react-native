# AGENTS.md

> Single source of truth for every coding agent. Keep it under ~200 lines. Multi-step procedures are skills (run as
> `/spec`, `/verify`, …); file-type rules load per file type.
> **GitHub Copilot:** skills in `.github/skills/`, rules in `.github/instructions/`, reviewer custom agents in
> `.github/agents/`, hooks in `.github/hooks/ainative.json`. The hooks block only where the client runs them
> (VS Code with `chat.useHooks`, the Copilot CLI, the cloud agent); elsewhere they are advisory.
> The kit's files (`.ainative/` and the folders above) come from `ainative.py init`; update them with
> `ainative.py init --upgrade`, not by hand.

## Project

- Product: React Native Tools VS Code extension
- Stack: typescript. Change with `/adopt-stack`.
- Branches: integration branch `AINative_Develop` (all feature and bugfix PRs target it); release branch `master` (PRs only from `AINative_Develop`).
- Platform: GitHub — code, issues and PRs in microsoft/vscode-react-native, CI in GitHub Actions (`.github/workflows/ai-native.yml`, calling the shared, protected `ainative-pipelines`).

## Commands (agents must use these exact commands)

One block per stack in this repo, filled by `/adopt-stack` from `docs/stacks/<stack>.md` (python, csharp,
typescript, java, go, rust, cpp, php, swift). A change that touches several of these blocks runs each of
them; CI runs the python and typescript jobs of the shared, protected `ainative-pipelines` workflow, with their
own fixed commands (other stacks have no GitHub job yet: `/verify` runs their commands locally).

### typescript

- Install: `npm ci`
- Build: `npm run build --if-present`
- Unit tests: `npm test`
- Single test: `npm test -- -t "<name>"` (Jest/Vitest; for node:test use `npm test -- --test-name-pattern "<name>"`)
- Lint / format: `npm run lint`
- Type check: `npx tsc --noEmit`
- Coverage: `npm test && python .ainative/run.py coverage_gate --min 80 coverage/lcov.info`

## How we work (AI-native lifecycle)

Every change follows: brief -> `/spec` -> **Gate 1** -> `/design` -> **Gate 2** -> `/tasks` -> `/implement` -> `/verify` -> **Gate 3 (PR)** -> `/retro`.

- Feature artifacts live in `specs/<id>-slug/` (`spec.md`, `design.md`, `tasks.md`, `verification.md`). Each spec names its GitHub issue in `work_item:` (use `local` when there is none).
- Read issues, PRs and workflow runs with the `gh` CLI (`gh issue view`, `gh pr view`, `gh pr checks`).
- Bugs and chores use the short path: `/bugfix`.
- Humans approve gates by setting `status: approved` in the artifact's front matter. **Agents never set `status: approved`, and never edit an approved spec or design** (a hook enforces this). If an approved artifact is wrong, stop and ask.
- If implementation needs to deviate from the approved design, stop and record it under "Design deviations" in `tasks.md`.
  Record every deviation known at that point with a proposed decision and ask once for all of them; a human reopens
  `design.md` so they are folded in together, and the architect re-approves once, before the PR opens: folded in and
  re-approved after the PR has opened, the deviation stays a finding through later review rounds.

## Checks, PRs and reviews

- Never pipe a check (tests, type check) into `tail` or `head`: the pipe's exit code hides a failure. Run it in one shell
  call that writes a log and prints the exit code at once (`<check> > <log> 2>&1; echo "exit=$?"`), then read the log.
- Compare a branch with `origin/AINative_Develop` after `git fetch origin`, not with the local branch: a stale base
  shows files that are not part of the change.
- The PR build runs gitleaks on `origin/AINative_Develop..HEAD`; run the same scan locally before opening or pushing to
  a PR. Allowlist only a confirmed non-secret, as the whole detected value; a real credential is removed from the
  history, never allowlisted.
- Write the PR description to a file and pass it with `gh pr create --draft --body-file <file>`; keep it short (the
  AC matrix stays in `verification.md`). A person publishes and merges the PR.
- After the PR opens, a push that changes tasks, design, its approval or checks carries the updated `verification.md`,
  and the PR description is updated before that push: the AI review reads both when the push starts the build.
- Before you call a PR ready or report it merged, re-read its AI review thread and triage the newest verdict: the
  review runs again on every push.

## Coding conventions

- Language-specific rules (error idiom, typing, test naming) load per file type:
  `.github/instructions/<stack>.instructions.md` (Copilot).
- Fail with specific errors and a clear message; never swallow an error silently.
- Prefer small, pure functions; inject time, I/O and randomness so logic is testable.
- No dead code; no commented-out code.
- Do not add a dependency unless `design.md` lists it.
- Public functions and APIs get doc comments.

## Testing

- Write the failing test first, then the code (red -> green -> refactor).
- Every acceptance criterion `AC-n` has at least one test whose name contains its ID, in the style from `docs/stacks/<stack>.md`. When `design.md` lists several directories under `Tests in`, each directory needs its own test. One task may change several modules and languages; they land in one PR, and each of those stacks is checked on its own. Check with `python .ainative/run.py ac_trace specs/<id>-slug`; CI enforces it.
- Never delete, skip or weaken an existing test to make a build pass. Ask instead.

## Boundaries

- The hooks in `.ainative/hooks/` are guardrails against mistakes, not a sandbox; the CI spec gate, protected pipeline and branch policies are the enforcement.
- Never read or print secrets (`.env*`, `*.pem`, `*.key`, `secrets/`). Use environment variables.
- Never run destructive commands against shared environments (prod/stage DBs, cloud resources, force-push to `master` or `AINative_Develop`).
- Never commit or push directly to `master` or `AINative_Develop`. Create `feat/<id>-slug` or `fix/<work-item>-<slug>` from the latest `AINative_Develop`.
- Commit messages: `<type>(<scope>): <summary> #<issue> [T-nn][AC-n]` — `#123` links the commit to the issue; omit it when `work_item: local`.
- Open PRs against `AINative_Develop` as **draft** with `Closes #<id>` in the body (`gh pr create --draft --base AINative_Develop`); checks and the AI review run on drafts, so triage the review before a human publishes and approves.

## Where things are

- Specs and templates: `specs/`, `specs/_templates/`
- Architecture decisions: `docs/adr/`
- PR quality metrics over time: `docs/metrics.md` (filled by `/retro` via `.ainative/tools/pr_metrics.py`)
- Stack presets (commands, AC naming, CI template per language): `docs/stacks/`
- Copilot: language rules `.github/instructions/`; reviewer custom agents `.github/agents/`; short rules for every client `.github/copilot-instructions.md`
