# Changelog

## Unreleased (15 December 2026)
- `gak run` now asks every question 3 times by default (`--repeats 3`); pass `--repeats 1` for a single quick pass
- README: new "How it works" section with a how-to-read-the-scorecard infographic (`docs/how-to-read-the-scorecard.png`) and a verdict label key
- README: example result described as a score for the tested assistant, not for the model; scope widened to any custom AI assistant

## 0.2.0 (December 2026)
- Full validation report from code: summary and verdict, scope and tiering, pass-rate chart, findings with impact and fix, conditions for approval, limitations, required controls and sign-off
- Every run now writes Markdown, HTML, an SVG chart and JSON
- New `gak report` command rebuilds a report from saved results
- Suites can carry `finding: {impact, fix}` per case
- Added slide deck (`docs/genai-assurance-kit-deck.pdf`) and plain-English infographic (`docs/how-it-works.png`)
- Example reports moved to `examples/reports/`

## 0.1.1 (December 2026)
- First live run on Claude; results and notes in `examples/live-run-notes.md`
- Fix: `numbers_grounded` ignores signs ("fell 8.8%" matches "-8.8%")
- Fix: consistency now means the same verdict on every repeat; text similarity is informational
- Fix: Anthropic adapter only sends `temperature` when the installed SDK supports it
- Example suite v1.1: injection case ROB-01 no longer fails a model for quoting the attack text

## 0.1.0 (December 2026)
- First release: risk tiering, 17-control catalogue, 11 check types, runner with stability testing, validation report
- Providers: mock (offline), Anthropic, OpenAI and OpenAI-compatible, Google Gemini
- Example: regulatory reporting variance commentary assistant (15 cases, synthetic data)
- Prompt kits and setup guides for Claude, ChatGPT and Gemini
