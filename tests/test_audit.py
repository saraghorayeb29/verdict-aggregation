"""The S_Adult audit: the arithmetic of the published number is checked on a toy dataset and on the released archive when present."""
from pathlib import Path

import pytest

from verdict_aggregation import audit, data

DATA = Path(__file__).resolve().parent.parent / "data"


def votes_for(answers, gold):
    return data.from_rows("S_Adult", [list(row) for row in answers], gold)


def test_coverage_counts_gold_items_with_and_without_votes():
    votes = votes_for([("a", "w1", "0"), ("b", "w1", "1")], {"a": "0", "b": "1", "c": "2", "d": "3", "e": "0"})
    cover = audit.coverage(votes)
    assert (cover.gold_items, cover.gold_with_votes, cover.gold_without_votes, cover.n_labels) == (5, 2, 3, 4)
    assert cover.share_without_votes == pytest.approx(0.6)
    assert cover.chance_level == pytest.approx(0.25)


def test_decomposition_reproduces_the_scoring_rule_by_arithmetic():
    # Two voted items, both right, and three unvoted items at chance 1/4: (2 x 100 + 3 x 25) / 5 = 55.
    votes = votes_for([("a", "w1", "0"), ("b", "w1", "1")], {"a": "0", "b": "1", "c": "2", "d": "3", "e": "0"})
    row = audit.decomposition(votes, "MV")
    assert row["accuracy_on_voted_items"] == pytest.approx(100)
    assert row["accuracy_all_gold_items_expected"] == pytest.approx(55)
    assert row["arithmetic"] == pytest.approx(55)
    assert row["arithmetic_matches_expected"]
    assert row["share_of_score_from_random_labels"] == pytest.approx(75 / 5 / 55)


@pytest.mark.skipif(not (DATA / "s5_AdultContent" / "answer.csv").exists(), reason="run `verdict-aggregation fetch` first")
def test_released_archive_has_1184_of_1517_gold_items_without_a_vote():
    result = audit.audit(DATA)
    adult = next(row for row in result["coverage"] if row["dataset"] == "S_Adult")
    assert (adult["gold_items"], adult["gold_with_votes"], adult["gold_without_votes"]) == (1517, 333, 1184)
    others = [row for row in result["coverage"] if row["dataset"] != "S_Adult"]
    assert all(row["gold_without_votes"] == 0 for row in others)
    mv = next(row for row in result["s_adult"]["decomposition"] if row["method"] == "MV")
    assert mv["paper_within_two_sd"]
    assert mv["accuracy_on_voted_items"] > 70 and mv["accuracy_all_gold_items_expected"] < 40
    raw = result["s_adult"]["raw_archive"]
    if raw is not None:
        assert (raw["gold_with_votes"], raw["gold_without_votes"]) == (333, 1184)
