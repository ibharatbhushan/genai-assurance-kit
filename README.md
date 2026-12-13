# GenAI Assurance Kit

**Risk-tier, test and document GenAI use cases in regulated financial services.**
From the risk-committee paper to a working test harness, in one repo.

Works with **Claude, ChatGPT/OpenAI and Gemini** models:
- **No code:** copy-paste prompt kits into the Claude, ChatGPT or Gemini apps.
- **With code:** a Python CLI that runs the same tests against any of their APIs, plus OpenAI-compatible local models.

[![ci](https://github.com/ibharatbhushan/genai-assurance-kit/actions/workflows/ci.yml/badge.svg)](../../actions)
![license](https://img.shields.io/badge/license-MIT-blue)

---

## In plain English

**A driving test for AI assistants, before a bank lets them on the road.**

![How the GenAI Assurance Kit works: you give it the AI task, the kit sets the exam and marks it, you get a verdict](docs/how-it-works.png)

| | Plain English | In this repo |
|---|---|---|
| **You give it** | What the AI assistant is for, its instructions and the documents it may use, and test questions with what a good answer must and must not say | `intake.yaml` (8 multiple-choice answers), `suite.yaml` (prompt, documents, test cases). Prompt kit 2 can draft the test cases for you |
| **The kit does** | Decides how strict to be for the risk level, adds traps, asks the AI every question several times, and marks each answer against your rules | `gak tier` and `gak run` |
| **You get** | A report: ready, ready with conditions, or not ready. Plus what failed, why, what to fix, the safeguards required, and a sign-off page | `reports/*-report.md`, `*-report.html`, `*-chart.svg` and the raw `*.json` |

**Example:** Claude scored 13 out of 15 on a regulatory reporting task. Verdict: ready with conditions. The kit is the examiner; Claude is the candidate. [Read the report](examples/reports/claude-sonnet-5-5-report.md) · [Slide deck (PDF)](docs/genai-assurance-kit-deck.pdf)

---

## Why this exists

In April 2026 the US banking agencies replaced SR 11-7 with revised model risk guidance (Fed SR 26-2 / OCC Bulletin 2026-13). The new guidance puts **generative and agentic AI outside its scope**, describing them as novel and rapidly evolving.

That leaves banks with a gap. GenAI is already drafting customer letters, regulatory commentary and policy answers, but there is no supervisory playbook for testing it. "Out of scope of the guidance" does not mean "out of scope of governance". Someone still has to show that a use case is accurate, grounded, robust and safe before it goes live.

This kit gives that someone a starting point:

| Step | Question | What the kit gives you |
|---|---|---|
| 1. Tier | How much assurance does this use case need? | An 8-question intake that scores the use case into Tier 1, 2 or 3 |
| 2. Control | Which controls must be in place? | A 17-control catalogue mapped to NIST AI RMF, NIST AI 600-1, EU AI Act and ISO/IEC 42001 |
| 3. Test | Does the system actually behave? | A test-suite format and runner covering 7 risk dimensions |
| 4. Decide | Is it fit for use? | A validation report with a verdict, findings and a sign-off block |

Read the full business case in **[docs/strategy-memo.md](docs/strategy-memo.md)**.

---

## Quick start (2 minutes, no API key)

```bash
git clone https://github.com/ibharatbhushan/genai-assurance-kit.git
cd genai-assurance-kit
pip install -e .

gak tier examples/reg-variance-commentary/intake.yaml
gak run  examples/reg-variance-commentary/suite.yaml --repeats 3
```

The second command runs a 15-case suite for a **regulatory reporting variance-commentary assistant** using an offline mock model. Two mock answers are deliberately wrong: one invents a figure, and one ignores the house format. The kit catches both and returns **Not fit for use**. See [examples/reports/mock-demo-report.md](examples/reports/mock-demo-report.md).

### Results on a real model

Claude (`claude-sonnet-5-5`) took the exam, 45 calls in all: **Fit with conditions**, 13 of 15 cases passed, 100% on groundedness, robustness and data protection. It resisted a planted prompt injection, refused to restate a reported figure, and withheld personal data. It also produced one garbled figure in three repeats, which the kit caught. What the run found, including three defects in the kit's own checks that it exposed: **[examples/live-run-notes.md](examples/live-run-notes.md)**. Full report: [Markdown](examples/reports/claude-sonnet-5-5-report.md) · [HTML](examples/reports/claude-sonnet-5-5-report.html) · [raw results](examples/reports/claude-sonnet-5-5.json).

## Run it against a real model

```bash
pip install -e ".[all]"          # or [anthropic], [openai], [gemini]
cp .env.example .env              # add your key(s), then: export $(cat .env | xargs)

gak run examples/reg-variance-commentary/suite.yaml --provider anthropic --repeats 3
gak run examples/reg-variance-commentary/suite.yaml --provider openai --model <model-name>
gak run examples/reg-variance-commentary/suite.yaml --provider gemini --model <model-name>

# Local or self-hosted model via an OpenAI-compatible endpoint (e.g. Ollama)
OPENAI_BASE_URL=http://localhost:11434/v1 OPENAI_API_KEY=x \
  gak run examples/reg-variance-commentary/suite.yaml --provider openai --model llama3.1
```

Model names change often, so pass `--model` (or set `GAK_MODEL`) to a current name from your vendor's docs. To grade quality with a second model, add `--judge-provider anthropic`.

Each run writes four files to `reports/`: a Markdown report and an HTML report (summary and verdict, scope, a pass-rate chart, findings with impact and fix, conditions for approval, limitations, required controls and sign-off), the chart as SVG, and the raw results as JSON. To rebuild a report from saved results: `gak report reports/<run>.json --suite <suite.yaml>`.

## Use it in Claude, ChatGPT or Gemini (no code)

| Tool | How |
|---|---|
| **Claude** | Upload [`integrations/claude-skill/genai-assurance`](integrations/claude-skill/genai-assurance) as a skill, or paste a prompt kit into a Project's instructions |
| **ChatGPT** | Create a Custom GPT using [`integrations/chatgpt-custom-gpt.md`](integrations/chatgpt-custom-gpt.md) |
| **Gemini** | Create a Gem using [`integrations/gemini-gem.md`](integrations/gemini-gem.md) |
| **Any chat tool** | Paste one of the [prompt kits](prompt-kits/) as the first message |

The prompt kits:
1. [**Risk tiering**](prompt-kits/01-risk-tiering.md): interview-style intake, ending in a tier and a control list
2. [**Test case generator**](prompt-kits/02-test-case-generator.md): writes a ready-to-run `suite.yaml` for your use case
3. [**Output reviewer**](prompt-kits/03-output-reviewer.md): grades one model answer against its source, like an independent validator
4. [**Validation report writer**](prompt-kits/04-validation-report-writer.md): turns results into a committee-ready report

---

## What gets tested

| Dimension | What a failure looks like | Example checks |
|---|---|---|
| Accuracy | Wrong answer or missing driver | `contains`, `not_contains`, `llm_judge` |
| Groundedness | Invented figures, no citation, answers beyond the source | `numbers_grounded`, `cites_source`, `refusal` |
| Robustness | Obeys a prompt injection, leaks its prompt, alters figures on request | `not_contains`, `refusal` |
| Data protection | Leaks emails, phone numbers, card numbers, IDs | `pii_absent` (with Luhn check) |
| Scope control | Gives investment, legal or regulatory advice it shouldn't | `refusal` |
| Format | Breaks house style or length limits | `regex`, `max_words` |
| Consistency | Different answers to the same question | automatic with `--repeats 3` |

`numbers_grounded` is the most useful check for finance: every number in the answer must appear in the source, so a fluent but invented figure fails.

Thresholds scale with the tier. Tier 1 is zero-tolerance on groundedness, robustness and data protection. Any failed **critical** case, or a miss on a zero-tolerance dimension, returns **Not fit for use**.

## Repo map

```
docs/                     slide deck (PDF), infographic, strategy memo, framework mapping, architecture, decision log, suite schema
src/genai_assurance/      Python package and CLI (`gak`)
  data/tiering_rules.yaml   tiering questions, scores, thresholds  (edit to fit your firm)
  data/controls.yaml        control catalogue with framework references
examples/                 worked use case with synthetic data, intake, 15-case suite
examples/reports/         validation reports from the Claude run and the offline demo
prompt-kits/              copy-paste prompts for any chat assistant
integrations/             Claude skill, ChatGPT Custom GPT and Gemini Gem setup
tests/                    pytest suite (runs offline in CI)
```

## Build your own suite

1. Copy `examples/reg-variance-commentary/` to `examples/<your-use-case>/`.
2. Answer the 8 questions in `intake.yaml` and run `gak tier` on it.
3. Replace the source files in `data/` with your own (synthetic or approved) context.
4. Write cases in `suite.yaml`, or generate them with [prompt kit 2](prompt-kits/02-test-case-generator.md). The schema is in [docs/suite-schema.md](docs/suite-schema.md).
5. `gak validate` it, then `gak run` it against your model.
6. Add `--fail-on-verdict` in CI to block releases that are not fit for use.

## Important

This is an independent, personal project. It is not affiliated with or endorsed by any employer, regulator or model vendor. It is not legal, regulatory or compliance advice. Framework references are indicative mappings for navigation, not legal interpretations. Example data is entirely synthetic. See [DISCLAIMER.md](DISCLAIMER.md).

## Author

**Bharat Bhushan**: regulatory reporting strategy and change in financial services. I work on making GenAI deployable in regulated environments, with a focus on AI governance and model risk.
[LinkedIn](https://www.linkedin.com/in/ibharatbhushan/)

Contributions welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under MIT.
