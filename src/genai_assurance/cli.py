"""Command line: `gak tier`, `gak validate`, `gak run`, `gak controls`."""

from __future__ import annotations

import argparse
import json
import os
import sys

import yaml

from . import __version__
from .providers import get_provider
from .report import pass_rate_chart, report_html, validation_report
from .runner import apply_suite_guidance, load_result, load_suite, run_suite
from .tiering import assess, load_controls, tier_markdown


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _write_reports(rr, base: str) -> None:
    """Write <base>-report.md, <base>-report.html and <base>-chart.svg."""
    chart = os.path.basename(base) + "-chart.svg"
    _write(base + "-chart.svg", pass_rate_chart(rr))
    _write(base + "-report.md", validation_report(rr, chart_file=chart))
    _write(base + "-report.html", report_html(rr))


def cmd_report(a):
    rr = load_result(a.results)
    if a.suite:
        apply_suite_guidance(rr, load_suite(a.suite))
    base = a.out or os.path.splitext(a.results)[0]
    _write_reports(rr, base)
    print(f"Verdict: {rr.verdict}\nWritten: {base}-report.md, {base}-report.html, {base}-chart.svg")
    return 0


def cmd_tier(a):
    with open(a.intake, encoding="utf-8") as f:
        intake = yaml.safe_load(f)
    r = assess(intake)
    md = tier_markdown(r)
    if a.out:
        _write(a.out, md)
        print(f"Tier {r.tier} ({r.label}), score {r.score}. Written to {a.out}")
    else:
        print(md)
    return 0


def cmd_validate(a):
    suite = load_suite(a.suite)
    print(f"OK: '{suite['name']}' with {len(suite['cases'])} cases")
    return 0


def cmd_controls(a):
    for c in load_controls():
        tiers = ",".join(str(t) for t in c["tiers"])
        print(f"{c['id']:7} tiers {tiers:6} {c['name']}")
    return 0


def cmd_run(a):
    suite = load_suite(a.suite)
    provider = get_provider(a.provider, a.model, temperature=a.temperature)
    judge = get_provider(a.judge_provider, a.judge_model) if a.judge_provider else None

    def progress(n, total, cr):
        mark = "PASS" if cr.passed else "FAIL"
        print(f"  [{n:>2}/{total}] {mark}  {cr.id:10} {cr.description[:60]}")

    print(f"Running '{suite['name']}' on {provider.name}/{provider.model} "
          f"({len(suite['cases'])} cases x {a.repeats} repeats)")
    rr = run_suite(suite, provider, repeats=a.repeats, judge=judge, tier=a.tier, progress=progress)

    os.makedirs(a.out, exist_ok=True)
    stamp = rr.run_at.replace(":", "").replace("-", "")[:15]
    base = os.path.join(a.out, f"{provider.name}-{stamp}")
    _write(base + ".json", json.dumps(rr.to_dict(), indent=2))
    _write_reports(rr, base)

    print(f"\nVerdict: {rr.verdict}")
    for r in rr.verdict_reasons:
        print(f"  - {r}")
    print(f"Report:  {base}-report.md  (also .html)\nRaw:     {base}.json")
    if a.fail_on_verdict and rr.verdict == "Not fit for use":
        return 2
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="gak", description="GenAI Assurance Kit")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("tier", help="Risk-tier a use case from an intake YAML")
    t.add_argument("intake")
    t.add_argument("--out", help="write markdown to this path")
    t.set_defaults(fn=cmd_tier)

    v = sub.add_parser("validate", help="Check a test suite file is well formed")
    v.add_argument("suite")
    v.set_defaults(fn=cmd_validate)

    c = sub.add_parser("controls", help="List the control catalogue")
    c.set_defaults(fn=cmd_controls)

    r = sub.add_parser("run", help="Run a test suite against a model")
    r.add_argument("suite")
    r.add_argument("--provider", default=os.getenv("GAK_PROVIDER", "mock"),
                   help="mock | anthropic | openai | gemini (default: mock)")
    r.add_argument("--model", help="model name (or set GAK_MODEL)")
    r.add_argument("--repeats", type=int, default=3, help="runs per case (default: 3); >1 measures stability")
    r.add_argument("--temperature", type=float, default=0.0)
    r.add_argument("--tier", type=int, choices=[1, 2, 3], help="override the tier from the intake")
    r.add_argument("--judge-provider", help="provider for llm_judge checks (optional)")
    r.add_argument("--judge-model")
    r.add_argument("--out", default="reports")
    r.add_argument("--fail-on-verdict", action="store_true",
                   help="exit code 2 if verdict is 'Not fit for use' (for CI gates)")
    r.set_defaults(fn=cmd_run)

    rp = sub.add_parser("report", help="Rebuild the report from a saved results JSON")
    rp.add_argument("results", help="the .json that `gak run` wrote")
    rp.add_argument("--suite", help="suite file, to add impact/fix text and intake details")
    rp.add_argument("--out", help="output path prefix (default: next to the JSON)")
    rp.set_defaults(fn=cmd_report)

    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
