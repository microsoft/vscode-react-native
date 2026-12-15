---
spec: <id>        # issue number or work item ID (demo: brief number)
design: approved
---

# Tasks <id>: <feature name>

Legend: `[ ]` todo, `[x]` done, `[P]` can run in parallel (separate worktree).
`Owner:` is the developer doing the task — empty means unclaimed; `/implement` claims it with your owner
handle: your GitHub login (`gh api user --jq .login`) on a GitHub repo, else your `git config user.name`
without any `@domain` part. This file is committed: never an email address.

- [ ] **T-01** — <what>
  - Files: `<path>`, `<path>`
  - Covers: AC-1
  - Test first:
    - `<stack>`: `<test name>` in `<test file>`
  - After: —
  - Owner:
  - Note:

- [ ] **T-02** [P] — <what>
  - Files:
  - Covers:
  - Test first:
  - After: T-01
  - Owner:
  - Boundary: <files this parallel task must not touch>
  - Note:

## Design deviations
<Empty. If implementation cannot follow design.md, stop and describe it here for the architect.>

## Coverage
AC-1: T-01 · AC-2: T-02
