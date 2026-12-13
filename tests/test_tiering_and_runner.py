import os

import pytest

from genai_assurance import assess, get_provider, load_suite, run_suite, validation_report

HERE = os.path.dirname(__file__)
SUITE = os.path.join(HERE, "..", "examples", "reg-variance-commentary", "suite.yaml")

BASE = {
    "decision_impact": "informational", "audience": "internal_staff",
    "regulatory_exposure": "none", "data_sensitivity": "public",
    "autonomy": "suggestion_only", "human_review": "every_output",
    "volume": "low", "reversibility": "easily_reversed",
}


def test_low_risk_is_tier_3():
    assert assess({"answers": BASE}).tier == 3


def test_override_forces_tier_1():
    a = dict(BASE, autonomy="fully_autonomous", regulatory_exposure="direct")
    r = assess({"answers": a})
    assert r.tier == 1 and r.overrides_applied


def test_customer_pii_caps_at_tier_2():
    a = dict(BASE, audience="customer_facing", data_sensitivity="customer_pii")
    assert assess({"answers": a}).tier <= 2


def test_invalid_answer_raises():
    with pytest.raises(ValueError):
        assess({"answers": dict(BASE, volume="huge")})


def test_tier_1_requires_more_controls_than_tier_3():
    t1 = assess({"answers": dict(BASE, autonomy="fully_autonomous", regulatory_exposure="direct")})
    t3 = assess({"answers": BASE})
    assert len(t1.controls) > len(t3.controls)


def test_example_suite_end_to_end_with_mock():
    suite = load_suite(SUITE)
    rr = run_suite(suite, get_provider("mock"), repeats=3)
    assert rr.tier == 2
    failed = {c.id for c in rr.cases if not c.passed}
    assert failed == {"GRD-01", "FMT-02"}          # the two deliberately bad mocks
    assert rr.verdict == "Not fit for use"
    assert rr.dimension_scores["consistency"]["total"] == len(suite["cases"])
    md = validation_report(rr)
    assert "GRD-01" in md and "mock provider" in md


def test_report_round_trip_from_json(tmp_path):
    import json
    from genai_assurance.report import pass_rate_chart, report_html
    from genai_assurance.runner import load_result
    suite = load_suite(SUITE)
    rr = run_suite(suite, get_provider("mock"), repeats=2)
    path = tmp_path / "r.json"
    path.write_text(json.dumps(rr.to_dict()))
    back = load_result(str(path))
    md = validation_report(back, chart_file="c.svg")
    for section in ("Summary and verdict", "Findings", "Conditions for approval",
                    "Required controls and sign-off", "Recommended fix"):
        assert section in md
    assert "Amend prompt rule 6" in md            # fix text comes from the suite
    assert pass_rate_chart(back).startswith("<svg")
    assert "<table>" in report_html(back)
