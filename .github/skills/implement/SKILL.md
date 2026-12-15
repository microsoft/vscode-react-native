---
name: implement
description: Implement one task from tasks.md test-first, run checks and commit. Use when asked to implement, build or code a planned task.
disable-model-invocation: true
argument-hint: "<T-nn | next> [specs/<id>-slug]"
---

# /implement — build one task (stage 4)

Input: the text given with the command. `next` = the first unchecked task whose dependencies are done and whose `Owner:` is empty or you (your owner handle, defined in the claim step, or your full `git config user.name` on a task claimed before kit 1.1.4).

## Rules
- One task per run. Do not start the next task.
- Stay inside the approved design. If the task cannot be done as designed, **stop**, add a note under "Design deviations" in `tasks.md`, and ask.
- Use only the commands listed in `AGENTS.md`. A task may change several modules and languages; run each of those stacks, and leave the others alone.

## Steps
1. Confirm you are on a feature branch (`feat/<id>-slug`). If not, create it from the latest integration branch (see `AGENTS.md`): `git fetch origin` then `git switch -c feat/<id>-slug origin/<integration>`, or the local `<integration>` if there is no remote, where `<integration>` is the integration branch on the `- Branches:` line of `AGENTS.md`. Never work on the integration or release branch. For a `[P]` task run alongside others, use a separate git worktree and respect its `Boundary:` line.
2. Claim the task: if `Owner:` is empty, set it to your owner handle (your GitHub login from `gh api user --jq .login` on a GitHub repo, else `git config user.name` without any `@domain` part; never an email address, as `tasks.md` is committed), commit `tasks.md` and push the branch so teammates see it. If it names someone other than you (your owner handle, or your full `git config user.name` on a task claimed before kit 1.1.4), stop and ask. Then read the task, the ACs it covers, and the relevant parts of `design.md`.
Steps 3–5 are TDD (red → green → refactor).
3. **Red:** for each `Test first` line, write that test in that stack's style (the rules in `.github/agents/test-writer.agent.md` and `docs/stacks/<stack>.md`). One test file per line. Run that stack's single-test command from `AGENTS.md` and confirm the new test fails for the right reason (missing behaviour, not a typo or import error).
4. **Green:** write the minimum code to pass. Run the task's tests, then for every stack those files belong to (the extension map in `docs/stacks/README.md`) run that stack's unit tests, lint, and type check from its `AGENTS.md` block. Skip commands marked `n/a`.
5. **Refactor:** clean up with tests green. No unrelated changes.
6. Tick the task in `tasks.md` and add a one-line note (what changed, any follow-ups).
7. Commit: `feat(<scope>): <summary> #<work-item> [T-nn][AC-n]`, with `#<work-item>` taken from `spec.md` `work_item:` (omit it when that is `local`).
8. Reply with: files changed, tests added, check results, and the next task id.

If any check fails three times in a row, stop and report what you tried instead of looping.
