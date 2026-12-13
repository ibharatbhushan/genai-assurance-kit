# Changelog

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
