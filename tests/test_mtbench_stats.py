import math

import numpy as np
import pandas as pd

from verdict_aggregation.mtbench import stats


def frame(pairs, questions=None):
    return pd.DataFrame({"human": [h for h, _ in pairs], "judge": [j for _, j in pairs],
                         "question_id": questions or list(range(len(pairs)))})


def test_confusion_rows_are_reference_and_columns_are_judge():
    matrix = stats.confusion(pd.Series(["first", "first", "tie"]), pd.Series(["first", "tie", "tie"]))
    assert matrix.tolist() == [[1, 0, 1], [0, 0, 0], [0, 0, 1]]


def test_kappa_matches_a_hand_computed_value():
    # 20 agree on first, 15 agree on second, 5 + 10 disagree: observed 0.70, expected 0.50, kappa 0.40.
    matrix = np.array([[20, 5, 0], [10, 15, 0], [0, 0, 0]])
    assert math.isclose(stats.raw_agreement(matrix), 0.70)
    assert math.isclose(stats.cohens_kappa(matrix), 0.40)


def test_kappa_is_one_for_perfect_agreement_and_zero_for_independent_labels():
    assert math.isclose(stats.cohens_kappa(np.diag([5, 7, 3])), 1.0)
    assert math.isclose(stats.cohens_kappa(np.array([[4, 4, 0], [4, 4, 0], [0, 0, 0]])), 0.0)


def test_always_answering_the_common_label_gets_high_agreement_and_zero_kappa():
    # 90 of 100 human labels are "first"; the judge answers "first" every time.
    matrix = stats.confusion(pd.Series(["first"] * 90 + ["tie"] * 10), pd.Series(["first"] * 100))
    assert math.isclose(stats.raw_agreement(matrix), 0.90)
    assert math.isclose(stats.cohens_kappa(matrix), 0.0)
    assert math.isclose(stats.majority_class_agreement(matrix), 0.90)


def test_kappa_is_nan_when_both_sides_use_one_label():
    assert math.isnan(stats.cohens_kappa(np.array([[6, 0, 0], [0, 0, 0], [0, 0, 0]])))


def test_precision_and_recall_pool_the_two_win_labels():
    # Human: 6 wins, 4 ties. Judge calls 8 wins, of which 5 name the right model; it calls 2 ties, 1 right.
    pairs = [("first", "first")] * 3 + [("second", "second")] * 2 + [("first", "tie")] + [("tie", "first")] * 3 + [("tie", "tie")]
    per_class = stats.precision_recall(stats.confusion(*zip(*[(h, j) for h, j in pairs], strict=True)))
    assert math.isclose(per_class["win"]["precision"], 5 / 8)
    assert math.isclose(per_class["win"]["recall"], 5 / 6)
    assert math.isclose(per_class["tie"]["precision"], 1 / 2)
    assert math.isclose(per_class["tie"]["recall"], 1 / 4)


def test_a_win_for_the_wrong_model_is_not_a_hit():
    per_class = stats.precision_recall(stats.confusion(pd.Series(["first"]), pd.Series(["second"])))
    assert per_class["win"]["precision"] == 0 and per_class["win"]["recall"] == 0


def test_bootstrap_is_seeded_and_contains_the_point_estimate():
    pairs = ([("first", "first")] * 6 + [("second", "second")] * 5 + [("tie", "tie")] * 3 + [("first", "second")] * 2 + [("tie", "first")] * 4) * 3
    data = frame(pairs, questions=[i % 12 for i in range(len(pairs))])
    low, high = stats.bootstrap_ci(data, "judge", stats.cohens_kappa, replicates=300)
    assert (low, high) == stats.bootstrap_ci(data, "judge", stats.cohens_kappa, replicates=300)
    assert low < stats.cohens_kappa(stats.confusion(data["human"], data["judge"])) < high


def test_bootstrap_resamples_questions_not_items():
    # One question holds every disagreement, so resampling questions gives a wider interval than resampling items would.
    data = frame([("first", "first")] * 30 + [("first", "tie")] * 10, questions=[0] * 10 + [1] * 10 + [2] * 10 + [3] * 10)
    low, high = stats.bootstrap_ci(data, "judge", stats.raw_agreement, replicates=300)
    assert low <= 0.5 and high == 1.0


def test_zone_is_flagged_only_when_its_whole_interval_is_below_the_overall_kappa():
    good = [("first", "first"), ("second", "second"), ("tie", "tie")] * 20
    bad = [("first", "second"), ("second", "tie"), ("tie", "first"), ("first", "first")] * 15
    data = frame(good + bad, questions=[i % 10 for i in range(60)] + [10 + i % 10 for i in range(60)])
    data["category"] = ["good"] * 60 + ["bad"] * 60
    table = stats.zones(data, "judge", "category", replicates=200).set_index("category")
    assert bool(table.loc["bad", "drift_zone"]) and not bool(table.loc["good", "drift_zone"])


def test_paper_agreement_counts_vote_pairs_and_drops_ties_in_setup_two():
    key = {"question_id": 81, "first": "a", "second": "b", "turn": 1}
    human = pd.DataFrame([{**key, "label": "first"}, {**key, "label": "first"}, {**key, "label": "tie"}])
    judge = pd.DataFrame([{**key, "label": "first"}])
    assert stats.paper_agreement(human, None, 1, keep_ties=True) == (1 / 3, 3)
    assert stats.paper_agreement(human, None, 1, keep_ties=False) == (1.0, 1)
    assert stats.paper_agreement(human, judge, 1, keep_ties=True) == (2 / 3, 3)
