---
spec: <id>        # issue number or work item ID (demo: brief number)
status: draft        # draft | approved  (humans only change this)
owner: <architect / tech lead>
approved_by:        # a role, not a name (e.g. architect); set by the approver
approved_on:        # YYYY-MM-DD; CI rejects an approval without both fields
---

# Design <id>: <feature name>

## Approach
<3–5 sentences.>

## Components
| Component | New / changed | Responsibility |
| --- | --- | --- |

## Data model and migrations

## Interfaces / API contracts
<Request, response, errors, versioning.>

Contract errors (malformed request, bounds, unknown id or version): one code and fixed text each, so they are
decided here and not as design deviations during implementation.

| Error | Status | Code | Text |
| --- | --- | --- | --- |

## Screens
One row per state each screen or panel can show: empty, loading, unknown, refused, failed, and stale after a switch
of project or selection. Name every limit and every sentence the user reads; a behaviour, limit or sentence named
nowhere becomes a design deviation when it is built. Write "None (no UI)" when the feature has no UI.

| Screen | State | What the user sees and can do | Limits | Sentences shown |
| --- | --- | --- | --- | --- |

## Main flow
```mermaid
sequenceDiagram
  participant U as User
  participant S as Service
  U->>S: request
  S-->>U: response
```

## AC coverage
| AC | Component(s) | Test level | Tests in |
| --- | --- | --- | --- |
| AC-1 | | unit / integration / e2e | |

`Tests in` lists repo-relative test directories. Leave the cell empty when any test in the repo is enough.
When one AC must be proved in more than one module, list each directory (`api/, web/`). `ac_trace.py` then requires a test naming that AC under every directory. The directories are where the tests live, not where the production code lives.

## Alternatives considered
1. <option> — rejected because …
2. <option> — rejected because …

## Risks, rollout and observability
- Risks:
- Rollout (flags, migration order, backout):
- Logs / metrics / alerts:

## New dependencies
None.

## ADRs
- docs/adr/NNNN-<title>.md
