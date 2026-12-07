import numpy as np

from verdict_aggregation import data, experiments, methods, simulation


def arrays(votes):
    """(item, worker, label) triples as three index arrays."""
    return tuple(np.array(column) for column in zip(*votes, strict=False))


def test_majority_vote_gives_vote_shares_and_equal_shares_for_an_item_with_no_vote():
    items, _, labels = arrays([(0, 0, 0), (0, 1, 0), (0, 2, 1), (1, 0, 1)])
    shares = methods.majority_vote(items, labels, n_items=3, n_labels=2)
    assert np.allclose(shares, [[2 / 3, 1 / 3], [0, 1], [0.5, 0.5]])


def test_dawid_skene_first_e_step_matches_a_hand_computed_posterior():
    # Two votes for label 0 and one for label 1, every voter starts at quality 0.7:
    # true 0: 0.5 * 0.7 * 0.7 * 0.3 = 0.0735; true 1: 0.5 * 0.3 * 0.3 * 0.7 = 0.0315; posterior = 0.7, 0.3.
    items, workers, labels = arrays([(0, 0, 0), (0, 1, 0), (0, 2, 1)])
    posterior, _ = methods.dawid_skene(items, workers, labels, 1, 3, 2, iterations=1)
    assert np.allclose(posterior, [[0.7, 0.3]])


def test_dawid_skene_learns_a_voter_that_always_gives_the_opposite_label():
    # Voters 0 and 1 are always right, voter 2 is always wrong. Items 20 to 24 have only the vote of voter 2.
    truth = np.array([i % 2 for i in range(25)])
    votes = [(i, w, int(truth[i])) for i in range(20) for w in (0, 1)] + [(i, 2, int(1 - truth[i])) for i in range(25)]
    items, workers, labels = arrays(votes)
    posterior, confusion = methods.dawid_skene(items, workers, labels, 25, 3, 2)
    assert (posterior.argmax(axis=1) == truth).all()
    assert np.allclose(confusion[2], [[0, 1], [1, 0]], atol=1e-6)
    assert (methods.majority_vote(items, labels, 25, 2)[20:].argmax(axis=1) != truth[20:]).all()


def test_dawid_skene_posterior_rows_sum_to_one_for_an_item_with_no_vote():
    items, workers, labels = arrays([(0, 0, 0), (0, 1, 1)])
    posterior, _ = methods.dawid_skene(items, workers, labels, 2, 2, 3)
    assert np.allclose(posterior.sum(axis=1), 1)


def votes_for(answers, gold):
    return data.from_rows("test", [list(row) for row in answers], gold)


def test_from_rows_keeps_the_gold_label_of_an_item_that_has_no_vote():
    votes = votes_for([("a", "w1", "0"), ("b", "w1", "1")], {"a": "0", "c": "1"})
    assert votes.truth.tolist() == [0, -1]
    assert votes.unvoted_truth.tolist() == [1]
    assert (votes.n_items, votes.n_workers, votes.n_labels) == (2, 1, 2)


def test_score_is_exact_when_no_item_is_tied():
    votes = votes_for([("a", "w1", "0"), ("b", "w1", "1"), ("c", "w1", "1")], {"a": "0", "b": "1", "c": "0"})
    found = experiments.score(experiments.aggregate(votes, "MV"), votes, draws=50)
    assert (round(found.accuracy, 4), round(found.accuracy_sd, 9), found.random_items) == (66.6667, 0.0, 0)
    assert round(found.f1, 4) == 66.6667  # label 1: one true positive, one false positive, no false negative


def test_score_gives_a_tied_item_half_credit_on_average():
    votes = votes_for([("a", "w1", "0"), ("a", "w2", "1")], {"a": "0"})
    found = experiments.score(experiments.aggregate(votes, "MV"), votes, draws=4000)
    assert (found.random_items, found.accuracy) == (1, 50.0) and abs(found.accuracy_sd - 50) < 1


def test_score_gives_a_gold_item_with_no_vote_a_random_label():
    votes = votes_for([("a", "w1", "0")],
                      {"a": "0", "b": "1", "c": "2", "d": "3", "e": "0"})
    with_all = experiments.score(experiments.aggregate(votes, "MV"), votes, draws=4000)
    voted_only = experiments.score(experiments.aggregate(votes, "MV"), votes, include_items_without_votes=False, draws=10)
    assert voted_only.accuracy == 100 and with_all.random_items == 4
    assert with_all.accuracy == (100 + 4 * 25) / 5  # one certain item and four items at 1 in 4


def test_paper_value_matches_within_two_standard_deviations_or_rounding():
    assert experiments.matches(93.31, 93.34, 0.33)
    assert experiments.matches(93.66, 93.664, 0.0)
    assert not experiments.matches(93.66, 93.70, 0.0)
    assert not experiments.matches(36.04, 75.98, 0.94)


def test_subsample_keeps_at_most_r_votes_per_item():
    votes = votes_for([("a", f"w{i}", "0") for i in range(6)] + [("b", "w0", "1"), ("b", "w1", "1")], {"a": "0", "b": "1"})
    sample = experiments.subsample(votes, 3, np.random.default_rng(1))
    assert np.bincount(sample.items).tolist() == [3, 2]
    assert len(set(sample.workers[sample.items == 0])) == 3


def test_panel_with_all_errors_shared_gives_identical_votes():
    rng = np.random.default_rng(3)
    truth = rng.choice(3, 500, p=simulation.PRIOR)
    votes = simulation.panel_votes(truth, np.full(5, 0.7), shared=1.0, rng=rng)
    assert (votes == votes[:, :1]).all()
    assert abs((votes[:, 0] == truth).mean() - 0.7) < 0.06


def test_panel_with_independent_errors_keeps_each_judge_at_its_accuracy():
    rng = np.random.default_rng(4)
    truth = rng.choice(3, 4000, p=simulation.PRIOR)
    votes = simulation.panel_votes(truth, simulation.accuracies_for("one_strong", 3), shared=0.0, rng=rng)
    assert np.allclose((votes == truth[:, None]).mean(axis=0), [0.9, 0.55, 0.55], atol=0.03)
    assert not (votes == votes[:, :1]).all()


def test_more_judges_do_not_help_when_all_errors_are_shared():
    rows = {(row["scenario"], row["judges"]): row for row in simulation.simulation_rows([3, 10], n_items=400, repetitions=5)}
    shared = [rows[("equal judges, all errors shared", size)]["MV_mean"] for size in (3, 10)]
    independent = [rows[("equal judges, independent errors", size)]["MV_mean"] for size in (3, 10)]
    assert abs(shared[0] - 70) < 5 and abs(shared[1] - 70) < 5
    assert independent[1] > independent[0] + 5
