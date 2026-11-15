"""Score an aggregation method against gold labels, reproduce Table 6 of Zheng et al. (2017), and vary the votes per item."""
from dataclasses import dataclass

import numpy as np

from verdict_aggregation import methods
from verdict_aggregation.data import Votes

PAPER_TABLE_6 = {  # dataset -> method -> (accuracy %, F1 % or None), from Table 6 of Zheng et al. 2017
    "D_Product": {"MV": (89.66, 59.05), "D&S": (93.66, 71.59)},
    "D_PosSent": {"MV": (93.31, 92.85), "D&S": (96.00, 95.66)},
    "S_Rel": {"MV": (54.19, None), "D&S": (61.30, None)},
    "S_Adult": {"MV": (36.04, None), "D&S": (36.05, None)},
}


@dataclass
class Score:
    """Percentages. Accuracy is the exact expected value of the scoring rule; F1 is the mean over its random draws."""
    accuracy: float
    accuracy_sd: float
    f1: float | None
    f1_sd: float | None
    random_items: int


def aggregate(votes: Votes, method: str) -> np.ndarray:
    if method == "MV":
        return methods.majority_vote(votes.items, votes.labels, votes.n_items, votes.n_labels)
    return methods.dawid_skene(votes.items, votes.workers, votes.labels, votes.n_items, votes.n_workers, votes.n_labels)[0]


def choice_probabilities(posterior: np.ndarray, votes: Votes, include_items_without_votes: bool) -> tuple[np.ndarray, np.ndarray]:
    """The scoring rule of the authors as probabilities: a tie is broken at random, and so is an item with no vote."""
    scored = votes.truth >= 0
    rows = posterior[scored]
    top = np.isclose(rows, rows.max(axis=1, keepdims=True), rtol=0, atol=1e-12)
    probabilities = top / top.sum(axis=1, keepdims=True)
    truth = votes.truth[scored]
    if include_items_without_votes and len(votes.unvoted_truth):
        probabilities = np.vstack([probabilities, np.full((len(votes.unvoted_truth), votes.n_labels), 1 / votes.n_labels)])
        truth = np.concatenate([truth, votes.unvoted_truth])
    return probabilities, truth


def score(posterior: np.ndarray, votes: Votes, include_items_without_votes: bool = True, draws: int = 1000, seed: int = 20261115) -> Score:
    """Accuracy, and F1 of label '1' on a two-label dataset, with the standard deviation over seeded draws of the random choices."""
    probabilities, truth = choice_probabilities(posterior, votes, include_items_without_votes)
    random_items = int((probabilities.max(axis=1) < 1).sum())
    rng = np.random.default_rng(seed)
    cumulative = np.cumsum(probabilities, axis=1)
    predicted = (rng.random((draws, len(truth), 1)) > cumulative[None, :, :]).sum(axis=2)
    accuracy_draws = 100 * (predicted == truth[None, :]).mean(axis=1)
    accuracy = 100 * probabilities[np.arange(len(truth)), truth].mean()
    f1_mean = f1_sd = None
    if votes.label_names == ["0", "1"]:
        true_positive = ((predicted == 1) & (truth[None, :] == 1)).sum(axis=1)
        f1 = 100 * 2 * true_positive / np.maximum((predicted == 1).sum(axis=1) + (truth == 1).sum(), 1)
        f1_mean, f1_sd = float(f1.mean()), float(f1.std())
    return Score(float(accuracy), float(accuracy_draws.std()), f1_mean, f1_sd, random_items)


def matches(paper: float, mean: float, sd: float) -> bool:
    """The paper value is one random draw, so it matches when it is within two standard deviations, plus rounding."""
    return abs(paper - mean) <= 2 * sd + 0.005


def reproduction_rows(datasets: list[Votes]) -> list[dict]:
    rows = []
    for votes in datasets:
        for method, (paper_accuracy, paper_f1) in PAPER_TABLE_6[votes.name].items():
            posterior = aggregate(votes, method)
            found = score(posterior, votes)
            voted_only = score(posterior, votes, include_items_without_votes=False)
            rows.append({
                "dataset": votes.name, "method": method, "paper_accuracy": paper_accuracy, "accuracy": found.accuracy,
                "accuracy_sd": found.accuracy_sd, "accuracy_match": matches(paper_accuracy, found.accuracy, found.accuracy_sd),
                "paper_f1": paper_f1, "f1": found.f1, "f1_sd": found.f1_sd,
                "f1_match": None if paper_f1 is None else matches(paper_f1, found.f1, found.f1_sd),
                "random_items": found.random_items, "gold_items": int((votes.truth >= 0).sum()) + len(votes.unvoted_truth),
                "gold_without_votes": len(votes.unvoted_truth), "accuracy_voted_only": voted_only.accuracy,
            })
    return rows


def subsample(votes: Votes, per_item: int, rng: np.random.Generator) -> Votes:
    """Keep `per_item` votes of each item, chosen at random; an item with fewer votes keeps them all."""
    order = np.lexsort((rng.random(len(votes.items)), votes.items))
    sorted_items = votes.items[order]
    starts = np.searchsorted(sorted_items, sorted_items, side="left")
    keep = order[np.arange(len(order)) - starts < per_item]
    return Votes(votes.name, votes.items[keep], votes.workers[keep], votes.labels[keep], votes.truth, votes.label_names, votes.unvoted_truth)


def redundancy_rows(votes: Votes, levels: list[int], repetitions: int = 30, seed: int = 20261115) -> list[dict]:
    """Accuracy of each method when every item has only `r` votes, as mean and standard deviation over repetitions."""
    rng = np.random.default_rng(seed)
    rows = []
    for level in levels:
        accuracies = {"MV": [], "D&S": []}
        for _ in range(repetitions):
            sample = subsample(votes, level, rng)
            for method in accuracies:
                probabilities, truth = choice_probabilities(aggregate(sample, method), sample, include_items_without_votes=False)
                accuracies[method].append(100 * probabilities[np.arange(len(truth)), truth].mean())
        rows.append({"dataset": votes.name, "votes_per_item": level,
                     **{f"{method}_{stat}": float(getattr(np, stat)(values)) for method, values in accuracies.items() for stat in ("mean", "std")}})
    return rows
