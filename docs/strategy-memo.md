# Strategy memo: closing the GenAI assurance gap in regulated finance

*Format: a one-page decision memo of the kind a risk or transformation committee would read. It is written for a generic mid-to-large bank and is not about any specific institution.*

## 1. The problem

GenAI is moving from pilots into business processes: drafting regulatory commentary, answering policy questions, summarising credit files, preparing customer correspondence. Most banks have two problems with this:

1. **No agreed test standard.** In April 2026 US model risk guidance was revised (Fed SR 26-2 / OCC Bulletin 2026-13, replacing SR 11-7), and the revision explicitly places generative and agentic AI outside its scope. Traditional model validation methods (back-testing, sensitivity analysis, benchmarking a statistical model) do not translate cleanly to a model that writes free text anyway.
2. **One-size-fits-all review.** Without tiering, a meeting-notes summariser and a tool that drafts text for a regulatory filing go through the same queue. Low-risk use cases wait months, high-risk ones get the same light touch, and the review backlog becomes the main blocker to value.

The result is either **stalled adoption** (everything waits) or **shadow adoption** (teams go around the process). Both are bad outcomes for a regulated firm.

## 2. What good looks like

- Every GenAI use case gets a **risk tier in a day**, from a short, consistent intake.
- The tier decides the **controls** and the **test pass thresholds**, so effort goes where risk is.
- Testing is **repeatable and versioned**: the same suite runs before go-live and after every model, prompt or data change.
- The output is a **validation report** that a committee can act on: verdict, findings, limitations, sign-off.
- The process is **vendor-neutral**. Swapping one model provider for another means re-running the suite, not restarting governance.

## 3. Options considered

| Option | Pros | Cons |
|---|---|---|
| A. Extend the existing statistical-model validation process | Familiar, already resourced | Wrong tools for free-text output; slow; treats all use cases alike |
| B. Buy a commercial AI governance platform | Fast to stand up, vendor support | Cost, lock-in, still needs firm-specific tests and thresholds |
| C. **Lightweight internal framework: tier → control → test → decide** | Proportionate, transparent, portable across vendors, cheap to start | Needs ownership and upkeep; must later integrate with GRC tooling |

## 4. Recommendation

**Option C now, keeping B open for scale.** Start with a transparent framework that a validator can read end to end, prove it on two or three live use cases, then decide whether to industrialise it on a platform. This kit is a reference implementation of option C.

## 5. How it works

```
Intake (8 questions) ──> Tier 1/2/3 ──> Required controls + pass thresholds
                                              │
Test suite (versioned YAML) ──> Runner ──> Scored results ──> Validation report ──> Sign-off
        ▲                                                                       │
        └────────────── re-run on every model / prompt / data change ◄──────────┘
```

## 6. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Tests give false comfort | Report states limitations; passing means "known failures absent", not "safe"; Tier 1 needs human red-teaming on top |
| Deterministic checks too strict (e.g. number formats) | Failures are reviewed by a person; `allow` lists for legitimate derived figures |
| LLM-as-judge is itself unreliable | Used only where rules cannot work; flagged in report; spot-checked |
| Thresholds set arbitrarily | Defaults are a starting point; calibrate with first-line and second-line owners and record the rationale in the decision log |
| Framework drifts from regulation | Framework mapping reviewed at least annually and on major regulatory change |

## 7. Success measures (first 6 months)

- Median time from intake to tier decision: **under 2 working days**
- Share of live GenAI use cases with a current validation report: **100% of Tier 1 and 2**
- Regression suite run on every model or prompt change: **100%**
- Incidents traced to a failure mode the suite did not test: tracked, each one becomes a new test case

## 8. Ask

Agree the tiering questions and thresholds with second-line risk, nominate two pilot use cases (one Tier 2, one Tier 3), and review results in 8 weeks.
