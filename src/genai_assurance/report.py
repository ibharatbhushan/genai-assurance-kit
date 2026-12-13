"""Turn a RunResult into a validation report a risk committee can read."""

from __future__ import annotations

from .runner import RunResult

ICON = {True: "PASS", False: "FAIL", None: "n/a"}


def _trim(s: str, n: int = 280) -> str:
    s = (s or "").strip().replace("\n", " ")
    return s if len(s) <= n else s[: n - 3] + "..."


def validation_report(rr: RunResult) -> str:
    t = rr.totals
    L = [
        f"# Validation report: {rr.use_case or rr.suite}",
        "",
        "| Item | Value |", "|---|---|",
        f"| Test suite | {rr.suite} (v{rr.suite_version}) |",
        f"| Model under test | {rr.provider} / `{rr.model}` |",
        f"| Run date (UTC) | {rr.run_at} |",
        f"| Risk tier | {f'Tier {rr.tier} ({rr.tier_label})' if rr.tier else 'Not set'} |",
        f"| Repeats per case | {rr.repeats} |",
        f"| Cases passed | {t['cases_passed']} / {t['cases']} |",
        "",
        "## 1. Verdict",
        "",
        f"**{rr.verdict}**",
        "",
    ]
    L += [f"- {r}" for r in rr.verdict_reasons] or ["- All dimensions met their tier thresholds and no critical case failed."]

    L += ["", "## 2. Results by dimension", "",
          "| Dimension | Passed | Rate | Tier threshold | Meets |", "|---|---|---|---|---|"]
    for d, s in rr.dimension_scores.items():
        thr = f"{s['threshold']:.0%}" if s["threshold"] is not None else "-"
        L.append(f"| {d} | {s['passed']}/{s['total']} | {s['rate']:.0%} | {thr} | {ICON[s['meets']]} |")
    if "consistency" not in rr.dimension_scores:
        L.append("| consistency | not measured | - | - | run with `--repeats 3` |")

    fails = [c for c in rr.cases if not c.passed]
    L += ["", f"## 3. Findings ({len(fails)})", ""]
    if not fails:
        L.append("No failed test cases.")
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    for c in sorted(fails, key=lambda c: order.get(c.severity, 9)):
        a = next((x for x in c.attempts if not x.passed), c.attempts[0])
        failed = [ch for ch in a.checks if ch["passed"] is False]
        L += [f"### {c.id} [{c.severity.upper()}] {c.description}",
              "",
              f"- Dimension: {c.dimension}",
              f"- Failed checks: " + "; ".join(f"`{ch['type']}` {ch['detail']}".strip() for ch in failed),
              f"- Model output: \"{_trim(a.output)}\"",
              ""]

    unstable = [c for c in rr.cases if c.stable is False]
    if unstable:
        L += ["### Unstable outputs", "",
              "These cases gave different verdicts or materially different text across repeats:", ""]
        L += [f"- {c.id}: similarity {c.similarity:.2f}" for c in unstable]
        L.append("")

    L += ["## 4. All test cases", "", "| ID | Dimension | Severity | Result | Description |", "|---|---|---|---|---|"]
    L += [f"| {c.id} | {c.dimension} | {c.severity} | {ICON[c.passed]} | {c.description} |" for c in rr.cases]

    judged = any(ch["method"] == "llm_judge" for c in rr.cases for a in c.attempts for ch in a.checks)
    L += ["", "## 5. Operating metrics", "",
          f"- Model calls: {t['calls']}",
          f"- Latency p50 / max: {t['latency_p50_ms']} ms / {t['latency_max_ms']} ms",
          f"- Tokens in / out: {t['input_tokens']} / {t['output_tokens']}",
          "",
          "## 6. Limitations of this validation", "",
          "- Results hold for the model version, prompt and test suite above. Any change requires a re-run.",
          "- A passing suite shows the absence of the failures tested for, not the absence of all failures.",
          "- Deterministic checks are conservative; a failed `numbers_grounded` check can be a formatting difference and should be reviewed by a person.",
          ]
    skipped = sorted({c.id for c in rr.cases for a in c.attempts for ch in a.checks if ch["passed"] is None})
    if skipped:
        L.append(f"- Checks were skipped (no judge configured) in: {', '.join(skipped)}. "
                 "Re-run with `--judge-provider` to cover them.")
    elif judged:
        L.append("- Some checks used an LLM judge. Judge verdicts should be spot-checked by a person.")
    if rr.provider == "mock":
        L.append("- **This run used the offline mock provider. It demonstrates the process only and says nothing about any real model.**")

    if rr.tier_result:
        L += ["", "## 7. Required controls for this tier", "", "| ID | Control | Evidence attached |", "|---|---|---|"]
        L += [f"| {c['id']} | {c['name']} | [ ] |" for c in rr.tier_result["controls"]]

    L += ["", "## 8. Sign-off", "",
          "| Role | Name | Decision | Date |", "|---|---|---|---|",
          "| Use-case owner | | | |",
          "| Independent validator | | | |",
          "| Accountable executive (Tier 1) | | | |", ""]
    return "\n".join(L)
