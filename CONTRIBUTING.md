# Contributing

Contributions are welcome, especially:
- New example use cases with synthetic data (customer complaints triage, policy Q&A, KYC document summary...)
- New checks (with tests)
- Corrections to the framework mapping, with a link to the primary source
- New provider adapters

## How
1. Fork, create a branch, make your change.
2. `pip install -e ".[dev]"` then `pytest -q`.
3. Validate any new suite: `gak validate examples/<name>/suite.yaml`.
4. If you change a prompt kit, run `python scripts/sync_skill.py`.
5. Open a pull request describing what the change proves or fixes.

## Rules
- No real customer, employee or confidential data. Ever.
- No employer-specific content. Keep examples generic.
- Keep checks deterministic where possible, and explain any new LLM-judged check.
