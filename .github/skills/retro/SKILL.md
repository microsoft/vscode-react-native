---
name: retro
description: Turn review comments and corrections into durable improvements to AGENTS.md, rules and skills. Use after a PR merges or when the same agent mistake happened twice.
disable-model-invocation: true
argument-hint: "[PR number | spec folder]"
---

# /retro — make the next run better (stage 6)

Input: the text given with the command.

1. Gather evidence: the PR's comment threads (`gh pr view <n> --comments`, and `gh api repos/<owner>/<repo>/pulls/<n>/comments` for line comments), the AI-review thread, follow-up "fix" commits after the first review, and `verification.md` findings.
2. **Metrics.** Run `python .ainative/run.py pr_metrics --host github --repo <owner>/<name> --since <date of the last row in docs/metrics.md>` (omit `--since` on the first run) (owner/name is in `AGENTS.md`; the token, from `GH_TOKEN` or `gh auth token`, goes only to api.github.com). Append its rows to the PRs table in `docs/metrics.md`, and add its summary line with the date range under "Periods". Compare it with the previous period's line and say what moved. Rising rework pushes or human threads is evidence for the next step; read `docs/metrics.md` → "Reading it".
3. Group repeated issues. For each group decide the cheapest durable fix:
   - a one-line convention -> `AGENTS.md`,
   - a file-type rule -> `.github/instructions/*.instructions.md`,
   - a procedure change -> the relevant skill,
   - something that must never happen -> a hook in `.ainative/hooks/`.
4. Propose the changes as a diff with one sentence of evidence each. Keep `AGENTS.md` under ~200 lines — remove stale lines when adding new ones.
5. Do not apply until a human approves. Reply with the proposed diff.
