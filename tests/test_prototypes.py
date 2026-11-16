"""Tests for the two prototypes: the item response model and the split of run-to-run noise. No test needs the data files."""
import numpy as np

from verdict_aggregation import irt, variance
from verdict_aggregation.data import Votes


def simulated_votes(seed=0, n_items=300, n_workers=12):
    """Two labels; three careful voters, eight ordinary ones and one that answers the opposite; half the items are hard."""
    rng = np.random.default_rng(seed)
    true_ability = np.array([3.0] * 3 + [1.0] * 8 + [-2.0])
    true_ease = np.where(np.arange(n_items) < n_items // 2, 0.3, 2.0)
    truth = rng.integers(0, 2, n_items)
    items, workers = np.repeat(np.arange(n_items), n_workers), np.tile(np.arange(n_workers), n_items)
    correct = rng.random(len(items)) < 1 / (1 + np.exp(-true_ability[workers] * true_ease[items]))
    return items, workers, np.where(correct, truth[items], 1 - truth[items]), truth, true_ease


def test_glad_first_e_step_matches_a_hand_computed_posterior():
    # Start values: ability 1 and log ease 1, so each vote is right with chance s = 1 / (1 + exp(-e)) = 0.9381.
    # Two votes for label 0 and one for label 1: s * s * (1 - s) against (1 - s) * (1 - s) * s, so the posterior is s and 1 - s.
    posterior, _, _ = irt.glad(np.array([0, 0, 0]), np.array([0, 1, 2]), np.array([0, 0, 1]), 1, 3, 2, iterations=1, steps=0)
    s = 1 / (1 + np.exp(-np.e))
    assert np.allclose(posterior, [[s, 1 - s]])


def test_glad_ranks_voters_by_ability_and_gives_the_opposite_voter_a_negative_ability():
    items, workers, labels, truth, _ = simulated_votes()
    posterior, ability, _ = irt.glad(items, workers, labels, 300, 12, 2)
    assert ability[:3].min() > ability[3:11].max()
    assert ability[11] < 0
    assert (posterior.argmax(axis=1) == truth).mean() > 0.9


def test_glad_gives_hard_items_a_lower_ease():
    items, workers, labels, _, true_ease = simulated_votes()
    _, _, ease = irt.glad(items, workers, labels, 300, 12, 2)
    assert ease[true_ease < 1].mean() < ease[true_ease > 1].mean()


def test_accuracy_by_ease_splits_the_gold_items_into_equal_groups_from_hard_to_easy():
    items, workers, labels, truth, _ = simulated_votes()
    _, _, ease = irt.glad(items, workers, labels, 300, 12, 2)
    votes = Votes("simulated", items, workers, labels, truth, ["0", "1"], np.array([], dtype=int))
    groups = irt.accuracy_by_ease(votes, ease)
    assert [group["items"] for group in groups] == [75, 75, 75, 75]
    assert groups[0]["mean_ease"] < groups[3]["mean_ease"]
    assert groups[0]["mv_accuracy"] < groups[3]["mv_accuracy"]
    assert irt.votes_per_gold_item(votes) == 12


def test_variance_components_match_a_hand_computed_example():
    # Item 0: run means 1.0 and 0.5, item mean 0.75. Item 1: run means 0.0 and 0.5, item mean 0.25. Grand mean 0.5.
    # Mean squares: item 4 * 0.125 / 1 = 0.5; agent 2 * 0.25 / 2 = 0.25; judge 1.0 / 4 = 0.25.
    # Components: judge 0.25; agent (0.25 - 0.25) / 2 = 0; item (0.5 - 0.25) / 4 = 0.0625.
    scores = np.array([[[1, 1], [1, 0]], [[0, 0], [0, 1]]], dtype=float)
    parts = variance.variance_components(scores)
    assert np.allclose([parts.item, parts.agent, parts.judge], [0.0625, 0.0, 0.25])


def test_variance_components_recover_known_values_from_a_large_sample():
    rng = np.random.default_rng(1)
    scores = rng.normal(0, 2.0, (4000, 1, 1)) + rng.normal(0, 1.0, (4000, 3, 1)) + rng.normal(0, 0.5, (4000, 3, 3))
    parts = variance.variance_components(scores)
    assert np.allclose([parts.item, parts.agent, parts.judge], [4.0, 1.0, 0.25], rtol=0.1)


def test_standard_error_of_one_run_per_item_is_the_square_root_of_total_variance_over_items():
    parts = variance.Components(item=0.09, agent=0.04, judge=0.03)
    assert np.isclose(variance.standard_error(parts, 100, 1, 1), 0.04)
    assert variance.standard_error(parts, 100, 3, 3) < variance.standard_error(parts, 100, 3, 1) < variance.standard_error(parts, 100, 1, 1)


def test_krippendorff_alpha_matches_the_published_worked_example():
    # Krippendorff (2011), "Computing Krippendorff's Alpha-Reliability", example C: 4 observers, 12 units, nominal alpha = 0.743.
    ratings = np.array([[1, 2, 3, 3, 2, 1, 4, 1, 2, -1, -1, -1], [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, -1, 3],
                        [-1, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, -1], [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, -1]])
    assert round(variance.krippendorff_alpha(ratings), 3) == 0.743
    assert variance.krippendorff_alpha(np.array([[0, 1, 0, 1], [0, 1, 0, 1]])) == 1.0


def test_bootstrap_interval_contains_the_mean_and_is_identical_on_a_second_call():
    scores = variance.simulate(200, 3, 3, 0.5, 0.05, np.random.default_rng(2))
    low, high = variance.bootstrap_interval(scores)
    assert low < scores.mean() < high
    assert (low, high) == variance.bootstrap_interval(scores)


def test_more_judge_flips_raise_the_judge_component_and_leave_the_agent_component_near_its_value():
    rng = np.random.default_rng(3)
    quiet = variance.variance_components(variance.simulate(5000, 3, 3, 0.5, 0.02, rng))
    noisy = variance.variance_components(variance.simulate(5000, 3, 3, 0.5, 0.20, rng))
    assert noisy.judge > 4 * quiet.judge
    assert noisy.agent < quiet.agent
