"""Risk tiering: intake answers -> tier -> required controls."""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib import resources
from typing import Dict, List, Optional

import yaml


def _load_data(name: str) -> dict:
    with resources.files("genai_assurance.data").joinpath(name).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_rules(path: Optional[str] = None) -> dict:
    if path:
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)
    return _load_data("tiering_rules.yaml")


def load_controls(path: Optional[str] = None) -> List[dict]:
    if path:
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)["controls"]
    return _load_data("controls.yaml")["controls"]


@dataclass
class TierResult:
    use_case: str
    score: int
    tier: int
    label: str
    breakdown: Dict[str, int]
    overrides_applied: List[str] = field(default_factory=list)
    controls: List[dict] = field(default_factory=list)
    thresholds: Dict[str, float] = field(default_factory=dict)
    governance: Dict[str, str] = field(default_factory=dict)


def assess(intake: dict, rules: Optional[dict] = None,
           controls: Optional[List[dict]] = None) -> TierResult:
    rules = rules or load_rules()
    controls = controls if controls is not None else load_controls()
    answers = intake.get("answers", intake)

    breakdown: Dict[str, int] = {}
    for q, spec in rules["questions"].items():
        if q not in answers:
            raise ValueError(f"Intake is missing an answer for '{q}'. Options: {list(spec['options'])}")
        a = answers[q]
        if a not in spec["options"]:
            raise ValueError(f"Invalid answer '{a}' for '{q}'. Options: {list(spec['options'])}")
        breakdown[q] = int(spec["options"][a])
    score = sum(breakdown.values())

    tier = next(t["tier"] for t in rules["tiers"] if score >= t["min_score"])
    applied = []
    for ov in rules.get("overrides", []):
        if all(answers.get(k) == v for k, v in ov["when"].items()):
            if "force_tier" in ov and ov["force_tier"] < tier:
                tier = ov["force_tier"]
                applied.append(ov["reason"])
            elif "max_tier" in ov and tier > ov["max_tier"]:
                tier = ov["max_tier"]
                applied.append(ov["reason"])
    label = next(t["label"] for t in rules["tiers"] if t["tier"] == tier)

    required = [c for c in controls if tier in c["tiers"]]
    return TierResult(
        use_case=intake.get("use_case", "Unnamed use case"),
        score=score, tier=tier, label=label, breakdown=breakdown,
        overrides_applied=applied, controls=required,
        thresholds=rules["thresholds"][tier],
        governance=rules.get("governance", {}).get(tier, {}),
    )


def tier_markdown(r: TierResult) -> str:
    lines = [f"# Risk tiering: {r.use_case}", "",
             f"**Tier {r.tier} ({r.label})**, score {r.score}", ""]
    if r.overrides_applied:
        lines += ["Overrides applied:", *[f"- {o}" for o in r.overrides_applied], ""]
    lines += ["## Score breakdown", "", "| Factor | Points |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in r.breakdown.items()]
    if r.governance:
        lines += ["", "## Governance", "",
                  f"- Revalidation: {r.governance.get('revalidation','')}",
                  f"- Sign-off: {r.governance.get('sign_off','')}",
                  f"- Monitoring: {r.governance.get('monitoring','')}"]
    lines += ["", "## Minimum test pass rates", "", "| Dimension | Threshold |", "|---|---|"]
    lines += [f"| {k} | {v:.0%} |" for k, v in r.thresholds.items()]
    lines += ["", f"## Required controls ({len(r.controls)})", "",
              "| ID | Control | What it means |", "|---|---|---|"]
    lines += [f"| {c['id']} | {c['name']} | {c['description']} |" for c in r.controls]
    return "\n".join(lines) + "\n"
