---
name: bugfix
description: Short-path workflow for bugs and small chores — reproduce with a failing test, fix, verify. Use for defects, not new features.
disable-model-invocation: true
argument-hint: "<work item ID | description>"
---

# /bugfix — the short path

Input: the text given with the command.

1. Restate the bug: expected vs actual, and where it happens. If the report is ambiguous, ask before coding.
2. Read the bug issue (repro steps, system info) with `gh issue view <n> --comments` if a number is given. Branch `fix/<work-item>-<slug>` from the latest integration branch (on the `- Branches:` line of `AGENTS.md`).
3. Write a failing test that reproduces the bug, one per stack the bug touches (the extension map in `docs/stacks/README.md`), named in that stack's style from `docs/stacks/<stack>.md`. If you cannot reproduce it, stop and report what you tried.
4. Find the root cause (not just the symptom); fix it minimally. Investigate systematically (reproduce, isolate, confirm the cause) and keep the red/green cycle. If three fixes in a row fail, stop and question the design instead of trying a fourth.
5. Run the full checks from `AGENTS.md` for every stack the fix touches (each stack's own tests, lint, type check, and coverage command). Delegate the diff to `code-reviewer` and `security-reviewer`, and tell them which stacks the diff touches.
6. Commit `fix(<scope>): <summary> #<work-item>`; draft a PR body with cause, fix and test, `Spec folder: bugfix`, and `Closes #<id>` in the body.
7. If the fix reveals a missing requirement or a design flaw, say so — it may need a `/spec`.
