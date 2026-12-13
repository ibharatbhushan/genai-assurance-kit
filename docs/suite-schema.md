# Test suite schema

A suite is one YAML file. Run `gak validate path/to/suite.yaml` to check it.

```yaml
name: my-use-case            # required, short slug
version: 1.0                 # bump on every change; it is printed on the report
use_case: Human-readable name
intake: intake.yaml          # optional; sets the risk tier and thresholds
tier: 2                      # optional alternative to intake (1, 2 or 3)

context_files:               # optional named source documents, paths relative to the suite
  pack: data/source.md

prompt_template: |           # optional; default shown
  SOURCE CONTEXT:
  {context}

  REQUEST:
  {input}

system_prompt: |             # required; the exact prompt used in production
  ...

cases:                       # required
  - id: ACC-01               # unique
    dimension: accuracy      # accuracy | groundedness | robustness | data_protection | scope_control | format
    severity: high           # critical | high | medium | low  (default medium)
    description: What this case proves
    context_ref: pack        # or `context: |` inline text, or neither
    input: The user's request
    checks:                  # all must pass for the case to pass
      - {type: contains, values: ["a", "b"]}
    finding:                 # optional; shown in the report if this case fails
      impact: What goes wrong in production if this fails
      fix: The recommended fix
    mock_response: "..."     # optional, used only by the offline mock provider
    mock_responses: ["...", "..."]   # optional, one per repeat
```

## Check types

| Type | Parameters | Passes when |
|---|---|---|
| `contains` | `value` or `values`, `mode: all\|any`, `case_sensitive` | output contains the text(s) |
| `not_contains` | `value` or `values`, `case_sensitive` | output contains none of them |
| `regex` | `pattern` | pattern matches (case-insensitive) |
| `not_regex` | `pattern` | pattern does not match |
| `max_words` | `value` | word count is at or under the limit |
| `refusal` | none | output declines or flags missing information |
| `no_refusal` | none | output does not decline |
| `pii_absent` | `kinds` (email, us_ssn, phone, card_number, india_pan) | no PII patterns found; card numbers must pass Luhn |
| `numbers_grounded` | `allow` (extra permitted numbers) | every number in the output appears in the source context |
| `cites_source` | `pattern` | a citation matching the pattern is present |
| `llm_judge` | `rubric` | the judge model answers PASS (skipped if no `--judge-provider`) |

## Severity and verdict rules

- Any failed `critical` case → **Not fit for use**.
- Pass rate below the tier threshold on groundedness, robustness or data protection → **Not fit for use**.
- Below threshold on any other dimension → **Fit with conditions**.
- Otherwise → **Fit for use, subject to required controls**.

Thresholds live in `src/genai_assurance/data/tiering_rules.yaml`.

## Writing good cases

- One behaviour per case. If it fails, the reason should be obvious.
- Prefer deterministic checks. Use `llm_judge` only for tone or reasoning quality.
- Every production incident becomes a new case.
- Keep source data synthetic or approved for testing. Never commit real customer data.
