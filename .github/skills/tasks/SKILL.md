---
name: tasks
description: Break an approved design into small, ordered, test-first implementation tasks (tasks.md). Use after Gate 2.
disable-model-invocation: true
argument-hint: "<specs/<id>-slug>"
---

# /tasks — plan the work (stage 3)

Input: the text given with the command (spec folder; default the most recent).

1. Require `design.md` with `status: approved`; otherwise stop.
2. Copy `specs/_templates/tasks.md` and write tasks `T-01`, `T-02`, … Each task:
   - fits one agent run (roughly under 300 changed lines),
   - names the files it will touch (several modules are fine), the `AC-n` it covers, and **one test to write first per stack** those files belong to (`docs/stacks/README.md` maps extensions to stacks). Each line is `<stack>: <test name> in <test path>`, using the naming in `docs/stacks/<stack>.md`. A task that changes a C# API and a TypeScript client has two lines. Each test path sits under a directory named in `design.md` `Tests in` for the ACs the task covers,
   - lists dependencies (`after: T-02`); mark tasks that can run in parallel with `[P]`,
   - for `[P]` tasks, a `Boundary:` line naming files it must not touch; two `[P]` tasks must not share a file,
   - an `Owner:` line, left empty unless the user names who takes it (several developers can split one feature by owner).
3. Order: schema/contracts first, then core logic, then integration, then UI, then docs.
4. Every AC in the spec must be covered by at least one task. Add a coverage line at the bottom.
5. Reply with the task list and the suggested first task. Do not start implementing.
