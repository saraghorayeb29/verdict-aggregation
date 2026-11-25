"""Simulated judge panels: how majority voting and Dawid-Skene behave when the judges share their errors."""
import numpy as np

from verdict_aggregation import methods

PRIOR = np.array([0.4, 0.4, 0.2])  # true label mix: answer A better, answer B better, tie
SCENARIOS = {
    "equal judges, independent errors": {"accuracies": 0.7, "shared": 0.0},
    "one strong judge, independent errors": {"accuracies": "one_strong", "shared": 0.0},
    "equal judges, half of the errors shared": {"accuracies": 0.7, "shared": 0.5},
    "equal judges, all errors shared": {"accuracies": 0.7, "shared": 1.0},
}


def panel_votes(truth: np.ndarray, accuracies: np.ndarray, shared: float, rng: np.random.Generator) -> np.ndarray:
    """Votes of each judge on each item, as an array indexed by item, judge.

    Every judge is right with its own accuracy. `shared` is the probability that a judge follows the panel instead of
    its own draw, in two places: which items it gets wrong, and which wrong label it gives. With `shared` = 0 the
    errors are independent. With `shared` = 1 and equal accuracies, every judge gives the same vote on every item.
    """
    n_items, n_judges, n_labels = len(truth), len(accuracies), len(PRIOR)
    common_wrong = (truth + rng.integers(1, n_labels, n_items)) % n_labels
    own_wrong = (truth[:, None] + rng.integers(1, n_labels, (n_items, n_judges))) % n_labels
    wrong = np.where(rng.random((n_items, n_judges)) < shared, common_wrong[:, None], own_wrong)
    difficulty = rng.random(n_items)
    draw = np.where(rng.random((n_items, n_judges)) < shared, difficulty[:, None], rng.random((n_items, n_judges)))
    return np.where(draw < accuracies[None, :], truth[:, None], wrong)


def accuracies_for(kind: float | str, n_judges: int) -> np.ndarray:
    if kind == "one_strong":
        return np.array([0.9] + [0.55] * (n_judges - 1))
    return np.full(n_judges, kind)


def simulation_rows(panel_sizes: list[int], n_items: int = 1000, repetitions: int = 30, seed: int = 20261115,
                    scenarios: dict | None = None) -> list[dict]:
    """Accuracy of each method per scenario and panel size, as mean and standard deviation over repetitions."""
    rng = np.random.default_rng(seed)
    rows = []
    for scenario, spec in (scenarios or SCENARIOS).items():
        for size in panel_sizes:
            results = {"MV": [], "D&S": []}
            for _ in range(repetitions):
                truth = rng.choice(len(PRIOR), n_items, p=PRIOR)
                votes = panel_votes(truth, accuracies_for(spec["accuracies"], size), spec["shared"], rng)
                items, judges = np.repeat(np.arange(n_items), size), np.tile(np.arange(size), n_items)
                posteriors = {
                    "MV": methods.majority_vote(items, votes.ravel(), n_items, len(PRIOR)),
                    "D&S": methods.dawid_skene(items, judges, votes.ravel(), n_items, size, len(PRIOR))[0],
                }
                for method, posterior in posteriors.items():
                    top = np.isclose(posterior, posterior.max(axis=1, keepdims=True), rtol=0, atol=1e-12)
                    results[method].append(100 * (top[np.arange(n_items), truth] / top.sum(axis=1)).mean())
            rows.append({"scenario": scenario, "judges": size,
                         **{f"{method}_{stat}": float(getattr(np, stat)(values)) for method, values in results.items() for stat in ("mean", "std")}})
    return rows


def shared_error_rows(shares: list[float], panel_sizes: list[int], n_items: int = 1000, repetitions: int = 30, seed: int = 20261115) -> list[dict]:
    """The same simulation on a grid: equal judges at 70% accuracy, one scenario per share of shared errors; `scenario` holds the share."""
    scenarios = {share: {"accuracies": 0.7, "shared": share} for share in shares}
    return simulation_rows(panel_sizes, n_items, repetitions, seed, scenarios)


def effective_judges(sizes: list[int], accuracies: list[float], target: float) -> float:
    """Size of the smallest independent panel that reaches the `target` accuracy, by linear interpolation between simulated sizes.

    `sizes` and `accuracies` describe the panels with independent errors. The result is the first size when the target is
    below that curve, and the last size when the target is above it.
    """
    if target <= accuracies[0]:
        return float(sizes[0])
    for left in range(len(sizes) - 1):
        low, high = accuracies[left], accuracies[left + 1]
        if low < target <= high:
            return float(sizes[left] + (sizes[left + 1] - sizes[left]) * (target - low) / (high - low))
    return float(sizes[-1])


def effective_judges_rows(rows: list[dict]) -> list[dict]:
    """For each row of `shared_error_rows`: the independent panel size with the same majority-vote accuracy.

    The reference curve is the share 0 scenario at odd panel sizes. Even sizes are left out of the reference because two
    judges with a random tie-break score like one judge, so the curve is flat there and has no inverse. `low` and `high`
    repeat the computation at the mean accuracy minus and plus one standard deviation over the repetitions.
    """
    reference = [row for row in rows if row["scenario"] == 0 and row["judges"] % 2 == 1]
    sizes, accuracies = [row["judges"] for row in reference], [row["MV_mean"] for row in reference]
    return [{"share": row["scenario"], "judges": row["judges"], "accuracy": row["MV_mean"],
             "effective": effective_judges(sizes, accuracies, row["MV_mean"]),
             "low": effective_judges(sizes, accuracies, row["MV_mean"] - row["MV_std"]),
             "high": effective_judges(sizes, accuracies, row["MV_mean"] + row["MV_std"])} for row in rows]
