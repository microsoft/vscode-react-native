---
spec: <id>        # issue number or work item ID (demo: brief number)
verdict: FAIL        # PASS | FAIL  (written by /verify)
verified_on:
branch:
---

# Verification <id>: <feature name>

- AI tool and model: <tool> / <model>   (e.g. GitHub Copilot / the model chosen in chat; written by /verify so retro can compare)

## Checks
One row per stack the change touches. Coverage is that stack's own floor.

| Check | Stack | Command | Result |
| --- | --- | --- | --- |
| Build | | | |
| Unit tests | | | |
| Coverage | | | |
| Lint / format | | | |
| Type check | | | |

## Acceptance criteria traceability
| AC | Test(s) | Result |
| --- | --- | --- |
| AC-1 | | pass / fail / missing |

## Tasks
- All tasks ticked: yes / no
- Design deviations: none / acknowledged by <name>

## Review findings
| Source | Severity | File:line | Finding | Status |
| --- | --- | --- | --- | --- |

## For the human reviewer
<1–3 places to look at hardest, and anything a human must decide.>
