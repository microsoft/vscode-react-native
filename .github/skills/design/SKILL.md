---
name: design
description: Produce a technical design (design.md) and ADRs for an approved spec. Use after Gate 1 when a spec has status approved.
disable-model-invocation: true
argument-hint: "<specs/<id>-slug>"
---

# /design — technical design (stage 2, ends at Gate 2)

Input: the text given with the command (the spec folder; if empty, use the most recent folder in `specs/`).

## Preconditions
- `spec.md` front matter must say `status: approved`. If not, stop and say Gate 1 is still open.

## Steps
1. Read `spec.md`, `AGENTS.md`, `docs/architecture.md`, existing ADRs in `docs/adr/`, and the code areas the feature touches. Search the code broadly first.
2. Copy `specs/_templates/design.md` into the spec folder and fill it:
   - Approach in 3–5 sentences, then components touched or added and their responsibilities.
   - Data model changes and migrations; API / interface contracts (request, response, errors), with the contract
     errors table filled (malformed request, bounds, unknown id: code and fixed text each).
   - **Screens**: for each screen or panel the feature adds or changes, one row per state it can show (empty,
     loading, unknown, refused, failed, stale after a switch), with its limits and the exact sentences shown. A
     behaviour, limit or sentence left out here stops the work later as a design deviation.
   - **Sizes**: a decision that fixes sizes or how much is visible (row heights, items shown, what fits in a
     column or panel) names the window and container sizes it assumes, measured on the running product (or its
     nearest current screen) before the gate. A size found wrong after approval reopens the design.
   - A sequence or flow for the main path (Mermaid is fine).
   - **AC coverage table**: each `AC-n` -> component(s) -> test level (unit / integration / e2e) -> `Tests in`.
     Leave `Tests in` empty when any test in the repo proves the AC. When the AC is true only if more than one module proves it (a C# API and a TypeScript client, for example), list each test directory. Those directories are where the tests live.
   - Alternatives considered (at least two) with why they lost. Explore 2–3 approaches before choosing and write the comparison here.
   - Risks, rollout (feature flag? migration order?), observability (logs, metrics, alerts).
   - New dependencies, each with licence and reason. None is the default.
3. For each decision that is hard to reverse (new service, datastore, framework, public API shape), write an ADR from `docs/adr/0000-template.md` as `docs/adr/NNNN-title.md` with `status: proposed`.
4. Follow existing patterns in the codebase; if you propose a new pattern, say why the existing one does not fit.
5. **Consistency check** (after GitHub Spec Kit's `/analyze`), before handing to the architect:
   - every `AC-n` in `spec.md` appears in the AC coverage table, and no row names an AC the spec lacks;
   - every directory in `Tests in` is where that AC's tests will live, and an AC proved by several modules lists each of them;
   - nothing in the design goes beyond the spec's scope or contradicts a non-goal;
   - every new dependency is listed with licence and reason, and every ADR is linked under "ADRs".
   List any gap under an "Open issues" heading at the end of `design.md`. Do not hide a gap by editing `spec.md`.
6. Keep `status: draft`. Never approve. Stop and reply with the design path, ADR paths, and the 3 decisions the architect should look at hardest.
