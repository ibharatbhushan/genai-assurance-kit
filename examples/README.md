# Examples

| Folder | Use case | Tier | Cases |
|---|---|---|---|
| [reg-variance-commentary](reg-variance-commentary/) | Drafts quarter-on-quarter variance commentary for regulatory reporting reviewers | 2 (Medium) | 15 |

## Validation reports

| Run | Verdict | Report |
|---|---|---|
| Claude `claude-sonnet-5-5`, 3 repeats | Fit with conditions (13 of 15) | [Markdown](reports/claude-sonnet-5-5-report.md) · [HTML](reports/claude-sonnet-5-5-report.html) · [JSON](reports/claude-sonnet-5-5.json) |
| Offline mock demo, 3 repeats | Not fit for use (two deliberately wrong answers) | [Markdown](reports/mock-demo-report.md) · [HTML](reports/mock-demo-report.html) · [JSON](reports/mock-demo.json) |

These reports are produced by the code, not written by hand. To regenerate one from its saved results:

```bash
gak report examples/reports/claude-sonnet-5-5.json --suite examples/reg-variance-commentary/suite.yaml
```

What the Claude run found, and the three defects it exposed in the kit's own checks: [live-run-notes.md](live-run-notes.md). All data is synthetic.
