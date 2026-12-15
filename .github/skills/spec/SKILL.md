---
name: spec
description: Draft a feature specification (spec.md) with testable acceptance criteria from a brief, issue or idea. Use when starting any new feature or when asked to "write a spec" or "specify".
disable-model-invocation: true
argument-hint: "<feature name | work item ID/URL | path to brief.md>"
---

# /spec — draft the specification (stage 1, ends at Gate 1)

Input: the text given with the command.

## Steps
1. Read `AGENTS.md`, `docs/architecture.md` (if present) and the brief. If the input is a GitHub issue (number or URL), fetch it — title, body, labels, comments, linked PRs — with `gh issue view <n> --comments`. If it is a file path (e.g. `docs/briefs/...md`), read that file.
2. Name the folder after the work item: `specs/<id>-slug/`, where `<id>` is the GitHub issue number (for a local demo brief, its number, e.g. `001`) and `slug` is short kebab-case. Never use "the next free number": developers on other branches would pick the same one. If the folder already exists, stop and ask — someone else owns that work item. Work on branch `feat/<id>-slug` from the start (`git fetch origin` then `git switch -c feat/<id>-slug origin/<integration>`, `<integration>` being the integration branch on the `- Branches:` line of `AGENTS.md`, or switch to it if it exists), so each developer's artifacts live on their own branch. Create the folder and copy `specs/_templates/spec.md` to `spec.md`.
3. Fill every section of the template:
   - **Problem and outcome** in business terms — who benefits and how success is measured.
   - **Scope / non-goals** — say explicitly what is out.
   - **User stories** as "As a …, I want …, so that …".
   - **Acceptance criteria** numbered `AC-1`, `AC-2`, … each in Given / When / Then form, each independently testable. Cover the unhappy paths (invalid input, permissions, timeouts, empty states).
   - **Non-functional requirements** — performance, security, privacy, accessibility, observability — with numbers where the brief gives them.
4. **Do not invent facts.** Anything the brief does not settle becomes a line under "Open questions" marked `[NEEDS CLARIFICATION]`, with your recommended default.
5. **Clarify loop** (after GitHub Spec Kit's `/clarify`): pick at most 5 open questions whose answers would change an AC or the scope. Ask them one at a time, each with your recommended default. Write each answer into the affected section and remove its `[NEEDS CLARIFICATION]` line. Leave the rest as open questions. Skip this step if the product owner says "no questions now".
6. Set `work_item:` to the issue number (or `local` for a demo brief). Keep front matter `status: draft`. **Never** set `status: approved`.
7. Stop. Reply with: the spec path, a 5-line summary, and the open questions as a numbered list for the product owner. Offer (do not do it unasked) to post the open questions as a comment on the issue (`gh issue comment <n> --body-file <file>`).

## Quality bar (self-check before replying)
- [ ] Every AC is observable from outside the code (no implementation details).
- [ ] No AC uses vague words ("fast", "user-friendly", "robust") without a number.
- [ ] Every user story maps to at least one AC.
- [ ] Nothing here describes *how* to build it — that belongs in `/design`.
