# PR quality metrics

Per-PR numbers that show whether agent output is getting better or worse over time. `/retro` appends
rows with `.ainative/tools/pr_metrics.py`. Don't edit rows by hand.

```bash
python .ainative/run.py pr_metrics --host github --repo microsoft/vscode-react-native --since <YYYY-MM-DD>
```

## What the columns mean
| Column | Meaning | Healthy trend |
| --- | --- | --- |
| Type | `feature` (has a spec folder), `bugfix` or `chore`, from the PR's "Spec folder:" line | — |
| Rework pushes | Pushes after the PR was opened. Each one usually answers a review finding or a failed check | Falling |
| AI verdict | The last AI review on the PR (`none` = the review never ran, e.g. no model credits) | More `APPROVE` |
| Blockers / Majors | Findings in that last AI review. Blockers fail the build, so a merged PR normally shows 0 | Majors falling |
| Human threads | Comment threads opened by people: what the gates and the AI review didn't catch | Falling |
| Hours open | Hours from opening the PR to merging it | Falling, without human threads rising |

## Reading it
- **Rework and human threads rising together:** the agent keeps making a kind of mistake the gates miss. Find it in the threads and add a rule, skill step or hook (`/retro`).
- **Human threads rising, AI verdicts all APPROVE:** the AI review is missing things people catch. Tighten `ai-review-prompt.md` / `review/*.md` in the `ainative-pipelines` repo.
- **Many `none` verdicts:** the AI review isn't running (credits, key, permissions). Fix that first; the other columns mean less without it.
- Compare periods by the summary line, not single PRs: a single PR can be an outlier.

## Periods
<!-- /retro appends one summary line per run: date range, then the pr_metrics.py summary. -->

## PRs
| Merged | PR | Title | Type | Rework pushes | AI verdict | Blockers | Majors | Human threads | Hours open |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
