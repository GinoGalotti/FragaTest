import pytest

from fraga_eval import evaluate, load_all, normalise

CASES, LOG, POLICIES = load_all()


IDS = [c["id"] + "-" + c["log_id"] for c in CASES]


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_answer_quality(case):
    """The recorded answer must meet every check. Bad v1 answers fail here: they are findings."""
    assert evaluate(case, LOG, POLICIES) == []


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_harness_matches_human_label(case):
    """The evaluator itself must reach the human-labelled verdict (pass or fail)."""
    verdict = "fail" if evaluate(case, LOG, POLICIES) else "pass"
    assert verdict == case["v1_expected"], evaluate(case, LOG, POLICIES)


# Self-tests: the checker must catch what it claims to catch (a harness that only passes proves nothing).
def test_normalise_thousands_separator():
    assert normalise("Up to 1,688 SEK") == "up to 1688 sek"


def test_detects_repealed_source():
    case = {"log_id": "L03", "expected_sources": []}
    assert any("non-current" in f for f in evaluate(case, LOG, POLICIES))


def test_detects_missing_fact():
    case = {"log_id": "L07", "must_contain": ["3 weeks"]}
    assert evaluate(case, LOG, POLICIES) == ["missing fact: '3 weeks'"]
