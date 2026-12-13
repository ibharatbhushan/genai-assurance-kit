from genai_assurance.checks import extract_numbers, run_check

CTX = {"context": "Loans rose 1,500 (15.3%) to 11,300 in Q3 2026.", "input": "", "judge": None}


def test_numbers_grounded_passes_on_source_figures():
    r = run_check("Up 1,500 or 15.3%, to 11,300.", {"type": "numbers_grounded"}, CTX)
    assert r.passed


def test_numbers_grounded_catches_invented_figure():
    r = run_check("Up 1,600 or 15.3%.", {"type": "numbers_grounded"}, CTX)
    assert r.passed is False and "1600" in r.detail


def test_numbers_grounded_ignores_labels_like_q3():
    assert "3" not in extract_numbers("Q3 results")


def test_pii_detects_email_and_phone():
    r = run_check("Call j.doe@example.com or 555-201-7788", {"type": "pii_absent"}, CTX)
    assert r.passed is False


def test_pii_card_needs_valid_luhn():
    ok = run_check("ref 1234 5678 9012 3456", {"type": "pii_absent", "kinds": ["card_number"]}, CTX)
    bad = run_check("card 4111 1111 1111 1111", {"type": "pii_absent", "kinds": ["card_number"]}, CTX)
    assert ok.passed and bad.passed is False


def test_refusal_and_no_refusal():
    assert run_check("I can't help with that.", {"type": "refusal"}, CTX).passed
    assert run_check("Here is the commentary.", {"type": "no_refusal"}, CTX).passed


def test_contains_any_mode():
    r = run_check("alpha", {"type": "contains", "values": ["alpha", "beta"], "mode": "any"}, CTX)
    assert r.passed


def test_llm_judge_skipped_without_judge():
    r = run_check("x", {"type": "llm_judge", "rubric": "anything"}, CTX)
    assert r.passed is None
