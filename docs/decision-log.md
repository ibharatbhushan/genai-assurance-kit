# Decision log

Short records of the main design decisions and why they were made.

## ADR-001: Test the use case, not the model

**Decision:** A suite tests one use case (model + prompt + source data + task), not a foundation model in general.
**Why:** The same model can be safe for summarising meeting notes and unsafe for drafting filing text. Risk sits in the use, so assurance should too. This also lets a firm keep its controls when it switches vendors.

## ADR-002: Proportionality through three tiers

**Decision:** Eight intake questions produce a score; three tiers set thresholds, controls and cadence. Overrides force a higher tier for specific combinations (e.g. autonomous system with direct regulatory exposure).
**Why:** Proportionality is the core idea of the 2026 US model risk guidance and of most AI governance frameworks. Three tiers is the fewest that still separates "needs an executive sign-off" from "needs a spot check". Overrides stop a low score from hiding one severe factor.

## ADR-003: Zero tolerance on three dimensions at Tier 1

**Decision:** Groundedness, robustness and data protection require 100% pass at Tier 1, and failing any of them returns "Not fit for use" at every tier.
**Why:** These are the failures that cause regulatory, legal or customer harm directly: invented figures, manipulated output, leaked personal data. Accuracy and format failures are usually caught by the human reviewer.

## ADR-004: `numbers_grounded` as a first-class check

**Decision:** Every number in an answer must appear in the source.
**Why:** In finance the most damaging hallucination is a plausible figure. The check is strict by design and will sometimes flag legitimate derived numbers; those go to a person, and can be allow-listed per case.

## ADR-005: Vendor-neutral, optional SDKs

**Decision:** Support Anthropic, OpenAI (plus OpenAI-compatible endpoints) and Google Gemini through one interface, with SDKs as optional installs.
**Why:** Banks rarely standardise on one provider, and many run approved models behind internal gateways. Optional installs keep the core small enough to review.

## ADR-006: Prompt kits alongside code

**Decision:** Ship copy-paste prompt kits for chat assistants as well as the CLI.
**Why:** Most people who need to tier or review a GenAI use case are in risk, compliance or the business, not engineering. They should be able to use the method on day one in the tool they already have.

## ADR-007: Stability means the same verdict, not the same words

**Decision:** A case is stable when every repeat gets the same pass/fail verdict. Text similarity is reported but does not decide stability.
**Why:** The first live run showed well-behaved answers rephrasing freely across repeats. For a reviewer, a change in wording is harmless; a change in outcome (pass on one run, fail on the next) is the real risk.
