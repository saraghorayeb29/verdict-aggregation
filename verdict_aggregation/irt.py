"""An item response model for votes: GLAD (Whitehill et al., 2009), which gives each voter an ability and each item an ease."""
import numpy as np

from verdict_aggregation import methods
from verdict_aggregation.data import Votes

PAPER_GLAD = {"D_Product": (92.20, 60.17), "D_PosSent": (95.20, 94.71), "S_Rel": (53.59, None), "S_Adult": (36.47, None)}  # Table 6 of Zheng et al. 2017


def chance_correct(ability: np.ndarray, log_ease: np.ndarray, items: np.ndarray, workers: np.ndarray) -> np.ndarray:
    """Chance that each vote is correct: the logistic function of voter ability times item ease."""
    return np.clip(1 / (1 + np.exp(-ability[workers] * np.exp(log_ease[items]))), 1e-12, 1 - 1e-12)


def glad(items: np.ndarray, workers: np.ndarray, labels: np.ndarray, n_items: int, n_workers: int, n_labels: int,
         iterations: int = 50, steps: int = 30, tolerance: float = 1e-4) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Expectation maximisation with gradient ascent in the M-step, and a standard normal prior centred on 1 for both parameters.

    A wrong vote is spread evenly over the other labels. Returns the posterior over the true label of each item, the ability
    of each voter (negative means the voter is right on fewer than half of its votes) and the ease of each item (always positive).
    """
    ability, log_ease = np.ones(n_workers), np.ones(n_items)

    def objective(ability: np.ndarray, log_ease: np.ndarray, p_correct: np.ndarray) -> float:
        chance = chance_correct(ability, log_ease, items, workers)
        fit = p_correct * np.log(chance) + (1 - p_correct) * np.log((1 - chance) / (n_labels - 1))
        return float(fit.sum() - 0.5 * ((ability - 1) ** 2).sum() - 0.5 * ((log_ease - 1) ** 2).sum())

    posterior, last = np.full((n_items, n_labels), 1 / n_labels), -np.inf
    for _ in range(iterations):
        # E-step: every vote adds log(chance) to its own label and log((1 - chance) / (labels - 1)) to each other label.
        chance = chance_correct(ability, log_ease, items, workers)
        wrong = np.log((1 - chance) / (n_labels - 1))
        log_likelihood = np.tile(np.bincount(items, wrong, n_items)[:, None], (1, n_labels))
        np.add.at(log_likelihood, (items, labels), np.log(chance) - wrong)
        posterior = np.exp(log_likelihood - log_likelihood.max(axis=1, keepdims=True))
        posterior /= posterior.sum(axis=1, keepdims=True)
        p_correct = posterior[items, labels]
        # M-step: gradient ascent on both parameters; the step doubles after a gain and halves until it finds one.
        value, step = objective(ability, log_ease, p_correct), 1e-3
        for _ in range(steps):
            ease = np.exp(log_ease)
            residual = p_correct - chance_correct(ability, log_ease, items, workers)
            ability_gradient = np.bincount(workers, residual * ease[items], n_workers) - (ability - 1)
            ease_gradient = np.bincount(items, residual * ability[workers] * ease[items], n_items) - (log_ease - 1)
            while step > 1e-12:
                new_ability, new_log_ease = ability + step * ability_gradient, log_ease + step * ease_gradient
                new_value = objective(new_ability, new_log_ease, p_correct)
                if new_value > value:
                    ability, log_ease, value, step = new_ability, new_log_ease, new_value, step * 2
                    break
                step /= 2
        if abs(value - last) < tolerance * abs(value):
            break
        last = value
    return posterior, ability, np.exp(log_ease)


def accuracy_by_ease(votes: Votes, ease: np.ndarray, groups: int = 4) -> list[dict]:
    """Majority vote accuracy on the gold items, split into equal groups from the hardest items to the easiest."""
    shares = methods.majority_vote(votes.items, votes.labels, votes.n_items, votes.n_labels)
    gold = np.flatnonzero(votes.truth >= 0)
    top = np.isclose(shares[gold], shares[gold].max(axis=1, keepdims=True), rtol=0, atol=1e-12)
    correct = top[np.arange(len(gold)), votes.truth[gold]] / top.sum(axis=1)
    order = np.argsort(ease[gold], kind="stable")
    return [{"group": index + 1, "items": len(part), "mean_ease": float(ease[gold][part].mean()), "mv_accuracy": float(100 * correct[part].mean())}
            for index, part in enumerate(np.array_split(order, groups))]


def votes_per_gold_item(votes: Votes) -> float:
    """Mean number of votes on the items that have a gold label."""
    return float(np.bincount(votes.items, minlength=votes.n_items)[votes.truth >= 0].mean())
