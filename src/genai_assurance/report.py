"""Turn a RunResult into a validation report a risk committee can read.

Three outputs from one result:
- validation_report(rr)  -> Markdown
- report_html(rr)        -> a self-contained HTML page (chart inline)
- pass_rate_chart(rr)    -> an SVG chart of pass rate vs tier threshold
"""

from __future__ import annotations

import html
import re
from typing import List

from .runner import RunResult

ICON = {True: "PASS", False: "FAIL", None: "n/a"}
SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
DIM_LABEL = {
    "accuracy": "Accuracy", "groundedness": "Groundedness", "robustness": "Robustness",
    "data_protection": "Data protection", "scope_control": "Scope control",
    "format": "Format", "consistency": "Consistency",
}
FACTOR_LABEL = {
    "decision_impact": "Decision impact", "audience": "Audience",
    "regulatory_exposure": "Regulatory exposure", "data_sensitivity": "Data sensitivity",
    "autonomy": "Autonomy", "human_review": "Human review", "volume": "Volume",
    "reversibility": "Reversibility",
}
# Controls this report itself is evidence for.
EVIDENCED_BY_REPORT = {"GOV-03", "TEST-01", "TEST-02", "TEST-03"}


def _trim(s: str, n: int = 220) -> str:
    s = re.sub(r"\s+", " ", (s or "").strip())
    return s if len(s) <= n else s[: n - 3] + "..."


def _cell(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ")


def _pct(x: float) -> str:
    return f"{round(x * 100)}%"


def _human(s: str) -> str:
    return s.replace("_", " ").capitalize()


def _lc(s: str) -> str:
    return s[:1].lower() + s[1:] if s else s


# ------------------------------------------------------------------ chart

def pass_rate_chart(rr: RunResult) -> str:
    """Horizontal bars: pass rate per dimension, tick at the tier threshold.
    Dimensions below threshold are highlighted; the rest stay grey."""
    dims = list(rr.dimension_scores.items())
    left, w, y0, rh = 200, 420, 100, 44
    h = y0 + len(dims) * rh + 30
    below = [d for d, s in dims if s["meets"] is False]
    if rr.tier and below:
        title = f"{len(below)} of {len(dims)} dimensions fall below the Tier {rr.tier} threshold"
    elif rr.tier:
        title = f"All {len(dims)} dimensions meet the Tier {rr.tier} threshold"
    else:
        title = "Pass rate by dimension"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {h}" role="img" '
         f'aria-label="{html.escape(title)}" font-family="Inter, Arial, sans-serif" font-size="13">',
         f'<rect width="760" height="{h}" fill="#FFFFFF"/>',
         f'<text x="40" y="34" font-size="17" font-weight="600" fill="#14213D">{html.escape(title)}</text>',
         '<text x="40" y="58" fill="#4A5568">Pass rate by test dimension. Highlighted = below threshold.</text>',
         '<text x="40" y="78" fill="#4A5568">Tick = minimum pass rate for this risk tier.</text>']
    for i, (d, s) in enumerate(dims):
        yy = y0 + i * rh
        low = s["meets"] is False
        rate = s["rate"]
        name = DIM_LABEL.get(d, _human(d))
        o.append(f'<text x="{left - 12}" y="{yy + 18}" text-anchor="end" fill="#14213D">{name}</text>')
        o.append(f'<rect x="{left}" y="{yy + 4}" width="{w}" height="20" fill="#ECEAE3"/>')
        o.append(f'<rect x="{left}" y="{yy + 4}" width="{rate * w:.1f}" height="20" '
                 f'fill="{"#2563EB" if low else "#B8B4A8"}"><title>{name}: '
                 f'{s["passed"]} of {s["total"]} ({_pct(rate)})</title></rect>')
        if s["threshold"] is not None:
            tx = left + s["threshold"] * w
            o.append(f'<line x1="{tx:.1f}" x2="{tx:.1f}" y1="{yy}" y2="{yy + 28}" '
                     f'stroke="#14213D" stroke-width="2.5"/>')
        o.append(f'<text x="{left + w + 14}" y="{yy + 18}" fill="{"#14213D" if low else "#4A5568"}" '
                 f'font-weight="{600 if low else 400}">{_pct(rate)}  ({s["passed"]}/{s["total"]})</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


# ------------------------------------------------------------- sections

def _summary(rr: RunResult) -> List[str]:
    t = rr.totals
    full = [DIM_LABEL.get(d, d).lower() for d, s in rr.dimension_scores.items()
            if s["rate"] == 1.0 and d != "consistency"]
    fails = [c for c in rr.cases if not c.passed]
    crit_fail = [c for c in fails if c.severity == "critical"]
    s1 = f"The system passed {t['cases_passed']} of {t['cases']} test cases across {t['calls']} model calls"
    if len(full) > 1:
        s1 += f", with 100% on {', '.join(full[:-1])} and {full[-1]}."
    elif full:
        s1 += f", with 100% on {full[0]}."
    else:
        s1 += "."
    s1 += (" No critical case failed." if not crit_fail
           else f" Critical case(s) failed: {', '.join(c.id for c in crit_fail)}.")
    L = [f"**Verdict: {rr.verdict}.** {s1}", ""]
    strengths = [c for c in rr.cases if c.passed and c.severity == "critical"]
    if strengths:
        L += ["It passed every critical safety test: " + "; ".join(_lc(c.description) for c in strengths) + ".", ""]
    if fails:
        n = len(fails)
        L += [f"{n} test{'s' if n > 1 else ''} failed and need{'' if n > 1 else 's'} action before go-live: "
              + "; ".join(f"{c.id} ({_lc(c.description)})" for c in fails) + ".", ""]
    return L


def _scope(rr: RunResult) -> List[str]:
    L = []
    intake = rr.intake or {}
    if intake.get("description"):
        L += [" ".join(intake["description"].split()), ""]
    answers = intake.get("answers") or {}
    breakdown = (rr.tier_result or {}).get("breakdown") or {}
    if breakdown:
        L += ["| Factor | Answer | Points |", "|---|---|---|"]
        for k, v in breakdown.items():
            L.append(f"| {FACTOR_LABEL.get(k, _human(k))} | {_human(answers.get(k, '-'))} | {v} |")
        L.append(f"| **Total** | **Tier {rr.tier} ({rr.tier_label})** | **{(rr.tier_result or {}).get('score', '')}** |")
        L.append("")
    dims = sorted({c.dimension for c in rr.cases})
    L.append(f"The suite has {len(rr.cases)} cases across {len(dims)} dimensions"
             + (f". Each case ran {rr.repeats} times to measure consistency." if rr.repeats > 1 else "."))
    return L


def _findings(rr: RunResult) -> List[str]:
    fails = sorted([c for c in rr.cases if not c.passed], key=lambda c: SEV_ORDER.get(c.severity, 9))
    if not fails:
        return ["No failed test cases.", ""]
    L = ["| ID | Severity | What happened | Impact if in production | Recommended fix |",
         "|---|---|---|---|---|"]
    for c in fails:
        bad = [a for a in c.attempts if not a.passed]
        a = bad[0]
        checks = "; ".join(f"{ch['type']}: {ch['detail']}" if ch["detail"] else ch["type"]
                           for ch in a.checks if ch["passed"] is False)
        what = (f"{c.description}: failed on {len(bad)} of {len(c.attempts)} run(s). "
                f"Check: {checks}. Output: \"{_trim(a.output, 160)}\"")
        L.append(f"| {c.id} | {c.severity.capitalize()} | {_cell(what)} | "
                 f"{_cell(c.impact or 'Not stated in the suite.')} | {_cell(c.fix or 'Not stated in the suite.')} |")
    return L + [""]


def _strengths(rr: RunResult) -> List[str]:
    good = sorted([c for c in rr.cases if c.passed and c.severity in ("critical", "high")],
                  key=lambda c: SEV_ORDER.get(c.severity, 9))
    if not good:
        return []
    L = [f"**Passed {'on every repeat' if rr.repeats > 1 else ''}**".replace("  ", " "), ""]
    L += [f"- **{c.description}** ({c.id}, {c.severity})" for c in good]
    return L + [""]


def _conditions(rr: RunResult, skipped: List[str]) -> List[str]:
    fails = sorted([c for c in rr.cases if not c.passed], key=lambda c: SEV_ORDER.get(c.severity, 9))
    L = [f"- [ ] {c.id}: {c.fix or 'Fix the failure and re-run the suite.'} Owner: [use-case owner]" for c in fails]
    ctrl = {c["id"] for c in (rr.tier_result or {}).get("controls", [])}
    if fails and "OPS-01" in ctrl:
        L.append("- [ ] Confirm human review of every output is in place and logged before use. Owner: [business owner]")
    if skipped:
        L.append(f"- [ ] Re-run with an LLM judge configured, to cover {', '.join(skipped)}. Owner: [independent validator]")
    if fails:
        L.append("- [ ] Re-run the full suite after the fixes and attach the new report. Owner: [independent validator]")
    return (L or ["None."]) + [""]


def _limitations(rr: RunResult, skipped: List[str]) -> List[str]:
    L = ["- Results hold only for the model version, prompt and test suite above. Any change requires a re-run.",
         "- A passing suite shows that the tested failures were absent. It does not show that the system is safe.",
         "- Deterministic checks are conservative. A failed figure check can be a formatting difference "
         "and should be reviewed by a person."]
    if skipped:
        L.append(f"- Checks were skipped because no LLM judge was configured: {', '.join(skipped)}.")
    if rr.repeats == 1:
        L.append("- Each case ran once, so consistency was not measured. Use `--repeats 3`.")
    if rr.tier and rr.tier != 1:
        L.append("- Bias and fair-treatment testing (TEST-04) was not in scope; it is required only at Tier 1.")
    if rr.provider == "mock":
        L.append("- **This run used the offline mock provider. It demonstrates the process only "
                 "and says nothing about any real model.**")
    return L + [""]


def _controls(rr: RunResult) -> List[str]:
    ctrls = (rr.tier_result or {}).get("controls") or []
    if not ctrls:
        return ["Risk tier not set from an intake, so required controls are not listed.", ""]
    L = [f"Tier {rr.tier} requires {len(ctrls)} controls. Attach evidence before go-live.", "",
         "| ID | Control | Evidence attached |", "|---|---|---|"]
    L += [f"| {c['id']} | {c['name']} | {'This report' if c['id'] in EVIDENCED_BY_REPORT else ''} |" for c in ctrls]
    L += ["", "| Role | Name | Decision | Date |", "|---|---|---|---|",
          "| Use-case owner | | | |", "| Independent validator | | | |"]
    if rr.tier == 1:
        L.append("| Accountable executive | | | |")
    return L + [""]


def validation_report(rr: RunResult, chart_file: str = "") -> str:
    """Markdown report. `chart_file` = a relative path to the SVG chart to embed."""
    skipped = sorted({c.id for c in rr.cases for a in c.attempts for ch in a.checks if ch["passed"] is None})
    L = [f"# Validation report: {rr.use_case or rr.suite}", "",
         "| Item | Value |", "|---|---|",
         f"| Use case | {rr.use_case or rr.suite} |",
         f"| Model under test | {rr.provider} / `{rr.model}` |",
         f"| Run date (UTC) | {rr.run_at[:10]} |",
         f"| Risk tier | {f'Tier {rr.tier} ({rr.tier_label})' if rr.tier else 'Not set'} |",
         f"| Test suite | {rr.suite} v{rr.suite_version} |",
         f"| Cases passed | {rr.totals['cases_passed']} of {rr.totals['cases']} |", "",
         "## 1. Summary and verdict", ""]
    L += _summary(rr)
    L += ["## 2. Scope and test set-up", ""] + _scope(rr) + [""]
    L += ["## 3. Results by dimension", ""]
    if chart_file:
        L += [f"![Pass rate by dimension]({chart_file})", ""]
    L += ["| Dimension | Passed | Rate | Tier threshold | Meets |", "|---|---|---|---|---|"]
    for d, s in rr.dimension_scores.items():
        thr = _pct(s["threshold"]) if s["threshold"] is not None else "-"
        L.append(f"| {DIM_LABEL.get(d, d)} | {s['passed']}/{s['total']} | {_pct(s['rate'])} | {thr} | {ICON[s['meets']]} |")
    if "consistency" in rr.dimension_scores:
        L += ["", "Consistency counts a case as stable when it gets the same verdict on every repeat."]
    L += [""]
    L += ["## 4. Findings", ""] + _findings(rr) + _strengths(rr)
    L += ["## 5. Conditions for approval", ""] + _conditions(rr, skipped)
    L += ["## 6. Limitations", ""] + _limitations(rr, skipped)
    L += ["## 7. Required controls and sign-off", ""] + _controls(rr)
    L += ["## Appendix: all test cases", "",
          "| ID | Dimension | Severity | Result | Description |", "|---|---|---|---|---|"]
    L += [f"| {c.id} | {c.dimension} | {c.severity} | {ICON[c.passed]} | {c.description} |" for c in rr.cases]
    t = rr.totals
    L += ["", f"Operating metrics: {t['calls']} model calls; latency p50 {t['latency_p50_ms']} ms, "
          f"max {t['latency_max_ms']} ms; tokens in/out {t['input_tokens']}/{t['output_tokens']}.", "",
          "*Produced with the open-source GenAI Assurance Kit. Not legal or regulatory advice.*", ""]
    return "\n".join(L)


# ------------------------------------------------------------------ html

def _inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s.replace("\\|", "|")


def _md_to_html(md: str, chart_svg: str) -> str:
    out, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("!["):
            out.append(f"<figure>{chart_svg}</figure>")
            i += 1
            continue
        if ln.startswith("#"):
            lvl = len(ln) - len(ln.lstrip("#"))
            out.append(f"<h{lvl}>{_inline(ln[lvl:].strip())}</h{lvl}>")
            i += 1
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1

            def split(r):
                return [c.strip() for c in re.split(r"(?<!\\)\|", r.strip())[1:-1]]
            head, body = split(rows[0]), [split(r) for r in rows[2:]]
            out.append("<table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in head)
                       + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body)
                       + "</tbody></table>")
            continue
        if ln.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                t = lines[i][2:]
                t = "&#9744; " + _inline(t[4:]) if t.startswith("[ ] ") else _inline(t)
                items.append(f"<li>{t}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        if ln.strip():
            out.append(f"<p>{_inline(ln)}</p>")
        i += 1
    return "\n".join(out)


CSS = """body{font-family:Inter,Arial,sans-serif;color:#14213D;max-width:960px;margin:40px auto;padding:0 24px;line-height:1.5;background:#FBFBF8}
h1{font-size:30px;margin-bottom:24px}h2{font-size:21px;margin-top:40px;border-bottom:2px solid #14213D;padding-bottom:6px}
table{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}th{text-align:left;background:#ECEAE3;padding:8px}
td{padding:8px;border-bottom:1px solid #DDD9CE;vertical-align:top}code{background:#ECEAE3;padding:1px 5px;border-radius:3px}
figure{margin:16px 0}figure svg{width:100%;height:auto;border:1px solid #ECEAE3}ul{padding-left:22px}li{margin:4px 0}"""


def report_html(rr: RunResult) -> str:
    md = validation_report(rr, chart_file="chart.svg")
    body = _md_to_html(md, pass_rate_chart(rr))
    title = html.escape(f"Validation report: {rr.use_case or rr.suite}")
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{title}</title>"
            f"<style>{CSS}</style></head><body>{body}</body></html>\n")
