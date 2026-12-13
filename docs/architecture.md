# Architecture

```mermaid
flowchart LR
    I[intake.yaml] --> T[tiering.py]
    R[(tiering_rules.yaml)] --> T
    C[(controls.yaml)] --> T
    T -->|tier, thresholds, controls| RUN[runner.py]
    S[suite.yaml + source docs] --> RUN
    RUN -->|system + user prompt| P{providers.py}
    P --> M[Mock]
    P --> A[Anthropic Claude]
    P --> O[OpenAI / compatible]
    P --> G[Google Gemini]
    P -->|output| K[checks.py]
    K -->|pass/fail per check| RUN
    RUN --> J[results.json]
    RUN --> REP[report.py] --> MD[validation report.md]
```

## Design choices

- **Configuration over code.** Tiering questions, thresholds and controls are YAML, so a risk team can change them without touching Python.
- **One provider interface.** `Provider.complete(system, user)` is the only thing the runner needs. Adding a vendor is about 30 lines.
- **No hard SDK dependency.** Vendor SDKs are optional extras, imported only when selected. The core needs only PyYAML.
- **Deterministic first.** Most checks are plain rules a validator can read. The LLM judge is optional and labelled in the report.
- **Offline by default.** The mock provider lets CI and new users run everything without keys or cost.
- **Two outputs.** Markdown for people, JSON for dashboards or GRC tools.

## Extending

| To add | Change |
|---|---|
| A new check | Add a function to `checks.py` and register it in `CHECKS` |
| A new provider | Subclass `Provider` in `providers.py`, add it to `get_provider` |
| A new tiering question | Add it under `questions` in `tiering_rules.yaml` |
| A new control | Add it to `controls.yaml` with the tiers where it is required |
