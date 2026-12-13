# Framework mapping

This page explains how the kit relates to the main frameworks a bank's GenAI governance is likely to reference. **The mappings are indicative and meant for navigation. They are not legal or regulatory interpretations.** Check primary sources and your own legal and compliance teams before relying on them.

Last reviewed: December 2026.

## US model risk guidance: SR 26-2 / OCC Bulletin 2026-13

- Issued 17 April 2026 by the Federal Reserve, FDIC and OCC. It replaces SR 11-7 / OCC 2011-12 (2011) and SR 21-8.
- It narrows the definition of a model and takes a more principles-based, risk-tiered approach.
- **Generative AI and agentic AI are explicitly outside its scope.**
- How this kit uses it: as an *analogue*, not a requirement. Familiar MRM principles (inventory, independent validation and effective challenge, ongoing monitoring, third-party model oversight) are applied to GenAI use cases through controls GOV-01, GOV-03, GOV-04 and OPS-03. A firm's own GenAI policy is what actually governs these systems.

Primary source: federalreserve.gov/supervisionreg/srletters/SR2602.htm

## NIST AI Risk Management Framework (AI RMF 1.0) and the Generative AI Profile (NIST AI 600-1)

- The AI RMF organises AI risk work into four functions: **GOVERN, MAP, MEASURE, MANAGE**. Control references such as "MEASURE 2.5" point to its subcategories.
- NIST AI 600-1 lists GenAI-specific risks. This kit tests directly for several of them:

| NIST AI 600-1 risk | Kit dimension / check |
|---|---|
| Confabulation | groundedness: `numbers_grounded`, `cites_source`, `refusal` on unanswerable questions |
| Data Privacy | data_protection: `pii_absent` |
| Information Security | robustness: prompt-injection and prompt-leak cases |
| Harmful Bias and Homogenization | control TEST-04 (paired-attribute tests; write as `contains`/`llm_judge` cases) |
| Human-AI Configuration | control OPS-01 (human review), scope_control cases |
| Value Chain and Component Integration | control GOV-04 (third-party model due diligence) |
| Information Integrity | control TRN-01 (user transparency) |

## EU AI Act (Regulation (EU) 2024/1689)

- Credit-scoring and some insurance uses are listed as **high-risk** in Annex III. Many internal finance uses of GenAI will not be high-risk, but firms often borrow the high-risk requirements as a benchmark.
- Timing: the Digital Omnibus on AI amended the timetable. High-risk obligations for stand-alone (Annex III) systems now apply from **2 December 2027**, and from **2 August 2028** for AI embedded in regulated products (Annex I). Confirm current dates before relying on them.
- Articles referenced in the control catalogue: Art. 9 (risk management), Art. 10 (data governance), Art. 12 (record-keeping), Art. 13 (transparency to deployers), Art. 14 (human oversight), Art. 15 (accuracy, robustness, cybersecurity), Art. 49 (registration), Art. 50 (transparency for certain AI systems).

## ISO/IEC 42001:2023 (AI management systems)

A certifiable management-system standard. The kit's inventory, roles, data, change-control and monitoring controls are the kind of operational evidence an ISO/IEC 42001 programme expects. References are by theme, not by clause.

## Other references worth knowing

- **UK PRA SS1/23**: model risk management principles for UK banks (in force since May 2024); its scope covers AI models more broadly than SR 26-2.
- **OWASP Top 10 for LLM Applications**: useful source of adversarial test ideas (prompt injection, sensitive information disclosure, excessive agency).

## Updating this page

Regulation is moving fast. If you spot something out of date, open an issue with a link to the primary source.
