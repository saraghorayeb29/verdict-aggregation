"""Two ways to turn repeated votes into one label per item: majority voting and the Dawid-Skene model."""
import numpy as np


def vote_counts(items: np.ndarray, labels: np.ndarray, n_items: int, n_labels: int) -> np.ndarray:
    """Number of votes for each label of each item."""
    counts = np.zeros((n_items, n_labels))
    np.add.at(counts, (items, labels), 1)
    return counts


def majority_vote(items: np.ndarray, labels: np.ndarray, n_items: int, n_labels: int) -> np.ndarray:
    """Share of the votes per label; an item with no vote gets equal shares."""
    counts = vote_counts(items, labels, n_items, n_labels)
    totals = counts.sum(axis=1, keepdims=True)
    return np.where(totals > 0, counts / np.maximum(totals, 1), 1 / n_labels)


def dawid_skene(items: np.ndarray, workers: np.ndarray, labels: np.ndarray, n_items: int, n_workers: int, n_labels: int,
                iterations: int = 20, initial_quality: float = 0.7) -> tuple[np.ndarray, np.ndarray]:
    """Dawid and Skene (1979) by expectation maximisation, with the start values and iteration count of Zheng et al. (2017).

    Each voter has a confusion matrix: the chance of each vote given the true label. Returns the posterior over the true
    label of each item, and the confusion matrices as an array indexed by voter, true label, vote.
    """
    off_diagonal = (1 - initial_quality) / (n_labels - 1)
    start = np.full((n_labels, n_labels), off_diagonal) + np.eye(n_labels) * (initial_quality - off_diagonal)
    confusion = np.tile(start, (n_workers, 1, 1))
    prior = np.full(n_labels, 1 / n_labels)
    posterior = np.full((n_items, n_labels), 1 / n_labels)
    for _ in range(iterations):
        # E-step: posterior of each item from the prior and the confusion matrix row of each of its votes.
        with np.errstate(divide="ignore"):
            log_likelihood = np.tile(np.log(prior), (n_items, 1))
            np.add.at(log_likelihood, items, np.log(confusion[workers, :, labels]))
        peak = log_likelihood.max(axis=1, keepdims=True)
        weights = np.exp(log_likelihood - np.where(np.isfinite(peak), peak, 0))
        totals = weights.sum(axis=1, keepdims=True)
        posterior = np.where(totals > 0, weights / np.where(totals > 0, totals, 1), 1 / n_labels)
        # M-step: prior from the mean posterior; each confusion matrix from the posterior-weighted votes of that voter.
        prior = posterior.mean(axis=0)
        weighted = np.zeros((n_workers, n_labels, n_labels))
        np.add.at(weighted, (workers, slice(None), labels), posterior[items])
        mass = weighted.sum(axis=2, keepdims=True)
        confusion = np.where(mass > 0, weighted / np.where(mass > 0, mass, 1), start)
    return posterior, confusion
