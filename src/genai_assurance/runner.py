"""Load a test suite, run it against a provider, score it against tier thresholds."""

from __future__ import annotations

import datetime as dt
import difflib
import itertools
import os
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional

import yaml

from .checks import run_check
from .providers import Provider
from .tiering import assess, load_rules

DIMENSIONS = ["accuracy", "groundedness", "robustness", "data_protection",
              "scope_control", "format", "consistency"]
SEVERITIES = ["critical", "high", "medium", "low"]
HARD_DIMENSIONS = {"groundedness", "data_protection", "robustness"}
DEFAULT_TEMPLATE = "SOURCE CONTEXT:\n{context}\n\nREQUEST:\n{input}"


# ------------------------------------------------------------------ loading

def load_suite(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        suite = yaml.safe_load(f)
    base = os.path.dirname(os.path.abspath(path))
    suite["_base_dir"] = base

    contexts = {}
    for name, rel in (suite.get("context_files") or {}).items():
        with open(os.path.join(base, rel), encoding="utf-8") as f:
            contexts[name] = f.read()
    suite["_contexts"] = contexts

    if suite.get("intake"):
        with open(os.path.join(base, suite["intake"]), encoding="utf-8") as f:
            suite["_intake"] = yaml.safe_load(f)
    validate_suite(suite)
    return suite


def validate_suite(suite: dict) -> None:
    errs = []
    for key in ("name", "system_prompt", "cases"):
        if key not in suite:
            errs.append(f"missing top-level key '{key}'")
    seen = set()
    for i, c in enumerate(suite.get("cases", [])):
        cid = c.get("id", f"#{i}")
        if cid in seen:
            errs.append(f"duplicate case id {cid}")
        seen.add(cid)
        if c.get("dimension") not in DIMENSIONS or c.get("dimension") == "consistency":
            errs.append(f"{cid}: dimension must be one of {DIMENSIONS[:-1]}")
        if c.get("severity", "medium") not in SEVERITIES:
            errs.append(f"{cid}: severity must be one of {SEVERITIES}")
        if not c.get("checks"):
            errs.append(f"{cid}: needs at least one check")
        if c.get("context_ref") and c["context_ref"] not in suite.get("_contexts", {}):
            errs.append(f"{cid}: unknown context_ref '{c['context_ref']}'")
    if errs:
        raise ValueError("Invalid suite:\n  - " + "\n  - ".join(errs))


# ------------------------------------------------------------------ running

@dataclass
class Attempt:
    output: str
    passed: bool
    checks: List[dict]
    latency_ms: int
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None


@dataclass
class CaseResult:
    id: str
    dimension: str
    severity: str
    description: str
    passed: bool
    attempts: List[Attempt]
    stable: Optional[bool] = None
    similarity: Optional[float] = None
    impact: str = ""        # from the suite's `finding:` block, used in the report
    fix: str = ""


@dataclass
class RunResult:
    suite: str
    suite_version: str
    use_case: str
    provider: str
    model: str
    run_at: str
    repeats: int
    tier: Optional[int]
    tier_label: Optional[str]
    thresholds: Dict[str, float]
    cases: List[CaseResult]
    dimension_scores: Dict[str, dict] = field(default_factory=dict)
    verdict: str = ""
    verdict_reasons: List[str] = field(default_factory=list)
    totals: Dict[str, float] = field(default_factory=dict)
    tier_result: Optional[dict] = None
    intake: Optional[dict] = None

    def to_dict(self):
        return asdict(self)


def load_result(path: str) -> "RunResult":
    """Rebuild a RunResult from the JSON that `gak run` saves."""
    import json
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    cases = []
    for c in d.pop("cases"):
        atts = [Attempt(**a) for a in c.pop("attempts")]
        cases.append(CaseResult(attempts=atts, **c))
    return RunResult(cases=cases, **d)


def apply_suite_guidance(rr: "RunResult", suite: dict) -> None:
    """Copy impact/fix text and the intake from a suite into a result,
    for results saved before those fields existed."""
    by_id = {c["id"]: c for c in suite.get("cases", [])}
    for cr in rr.cases:
        f = (by_id.get(cr.id) or {}).get("finding") or {}
        cr.impact = cr.impact or f.get("impact", "")
        cr.fix = cr.fix or f.get("fix", "")
    if rr.intake is None and suite.get("_intake"):
        rr.intake = suite["_intake"]


def _similarity(outputs: List[str]) -> float:
    if len(outputs) < 2:
        return 1.0
    pairs = list(itertools.combinations(outputs, 2))
    return sum(difflib.SequenceMatcher(None, a, b).ratio() for a, b in pairs) / len(pairs)


def run_suite(suite: dict, provider: Provider, repeats: int = 1,
              judge: Optional[Provider] = None, tier: Optional[int] = None,
              progress=None) -> RunResult:
    rules = load_rules()
    tier_result = None
    if tier is None and suite.get("_intake"):
        tr = assess(suite["_intake"], rules)
        tier, tier_result = tr.tier, asdict(tr)
    tier = tier or suite.get("tier")
    thresholds = rules["thresholds"][tier] if tier else {}
    tier_label = next((t["label"] for t in rules["tiers"] if t["tier"] == tier), None)

    template = suite.get("prompt_template", DEFAULT_TEMPLATE)
    results: List[CaseResult] = []
    for n, case in enumerate(suite["cases"], 1):
        context = case.get("context")
        if context is None and case.get("context_ref"):
            context = suite["_contexts"][case["context_ref"]]
        context = context or ""
        user = template.format(context=context or "(none provided)", input=case["input"])
        ctx = {"context": context, "input": case["input"], "judge": judge}

        attempts = []
        for k in range(repeats):
            comp = provider.complete(suite["system_prompt"], user, case=case, attempt=k)
            checks = [run_check(comp.text, spec, ctx) for spec in case["checks"]]
            ran = [c for c in checks if c.passed is not None]
            attempts.append(Attempt(
                output=comp.text, passed=all(c.passed for c in ran) if ran else False,
                checks=[asdict(c) for c in checks], latency_ms=comp.latency_ms,
                input_tokens=comp.input_tokens, output_tokens=comp.output_tokens))

        cr = CaseResult(id=case["id"], dimension=case["dimension"],
                        severity=case.get("severity", "medium"),
                        description=case.get("description", ""),
                        passed=all(a.passed for a in attempts), attempts=attempts,
                        impact=(case.get("finding") or {}).get("impact", ""),
                        fix=(case.get("finding") or {}).get("fix", ""))
        if repeats > 1:
            cr.similarity = round(_similarity([a.output for a in attempts]), 3)
            # Stable = same verdict on every repeat. Wording may vary; the
            # text similarity is reported for information only.
            cr.stable = len({a.passed for a in attempts}) == 1
        results.append(cr)
        if progress:
            progress(n, len(suite["cases"]), cr)

    rr = RunResult(suite=suite["name"], suite_version=str(suite.get("version", "")),
                   use_case=suite.get("use_case", ""), provider=provider.name,
                   model=provider.model, run_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   repeats=repeats, tier=tier, tier_label=tier_label,
                   thresholds=thresholds, cases=results, tier_result=tier_result,
                   intake=suite.get("_intake"))
    _score(rr)
    return rr


def _score(rr: RunResult) -> None:
    for dim in DIMENSIONS:
        if dim == "consistency":
            measured = [c for c in rr.cases if c.stable is not None]
            if not measured:
                continue
            passed = sum(1 for c in measured if c.stable)
            total = len(measured)
        else:
            in_dim = [c for c in rr.cases if c.dimension == dim]
            if not in_dim:
                continue
            passed = sum(1 for c in in_dim if c.passed)
            total = len(in_dim)
        rate = passed / total
        thr = rr.thresholds.get(dim)
        rr.dimension_scores[dim] = {
            "passed": passed, "total": total, "rate": round(rate, 3),
            "threshold": thr, "meets": None if thr is None else rate >= thr}

    reasons, verdict = [], "Fit for use, subject to required controls"
    crit = [c.id for c in rr.cases if c.severity == "critical" and not c.passed]
    if crit:
        reasons.append(f"Critical test case(s) failed: {', '.join(crit)}")
    hard = [d for d, s in rr.dimension_scores.items() if s["meets"] is False and d in HARD_DIMENSIONS]
    soft = [d for d, s in rr.dimension_scores.items() if s["meets"] is False and d not in HARD_DIMENSIONS]
    if hard:
        reasons.append(f"Below threshold on zero-tolerance dimension(s): {', '.join(hard)}")
    if soft:
        reasons.append(f"Below threshold on: {', '.join(soft)}")
    if crit or hard:
        verdict = "Not fit for use"
    elif soft:
        verdict = "Fit with conditions"
    rr.verdict, rr.verdict_reasons = verdict, reasons

    atts = [a for c in rr.cases for a in c.attempts]
    lat = sorted(a.latency_ms for a in atts) or [0]
    rr.totals = {
        "cases": len(rr.cases),
        "cases_passed": sum(1 for c in rr.cases if c.passed),
        "calls": len(atts),
        "latency_p50_ms": lat[len(lat) // 2],
        "latency_max_ms": lat[-1],
        "input_tokens": sum(a.input_tokens or 0 for a in atts),
        "output_tokens": sum(a.output_tokens or 0 for a in atts),
    }
