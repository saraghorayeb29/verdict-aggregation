"""Run-to-run noise in an eval: how much comes from the agent and how much from the judge, and what each repeated run buys."""
from dataclasses import dataclass

import numpy as np


@dataclass
class Components:
    """Variance of one verdict, split by its source."""
    item: float   # items differ in how hard they are
    agent: float  # the same agent gives different answers to the same item
    judge: float  # the same judge gives different verdicts on the same answer


def variance_components(scores: np.ndarray) -> Components:
    """Nested analysis of variance on an array indexed by item, agent run, judge run; a negative estimate is set to 0."""
    n_items, agent_runs, judge_runs = scores.shape
    run_means = scores.mean(axis=2)
    item_means = run_means.mean(axis=1)
    ms_item = agent_runs * judge_runs * ((item_means - item_means.mean()) ** 2).sum() / (n_items - 1)
    ms_agent = judge_runs * ((run_means - item_means[:, None]) ** 2).sum() / (n_items * (agent_runs - 1))
    ms_judge = ((scores - run_means[:, :, None]) ** 2).sum() / (n_items * agent_runs * (judge_runs - 1))
    return Components(item=max((ms_item - ms_agent) / (agent_runs * judge_runs), 0.0), agent=max((ms_agent - ms_judge) / judge_runs, 0.0), judge=float(ms_judge))


def standard_error(parts: Components, n_items: int, agent_runs: int, judge_runs: int) -> float:
    """Standard error of the mean score when each item gets `agent_runs` answers and each answer gets `judge_runs` verdicts."""
    return float(np.sqrt(parts.item / n_items + parts.agent / (n_items * agent_runs) + parts.judge / (n_items * agent_runs * judge_runs)))


def bootstrap_interval(scores: np.ndarray, draws: int = 2000, seed: int = 20261115) -> tuple[float, float]:
    """95% interval of the mean score; the bootstrap resamples whole items, so the runs of one item stay together."""
    rng = np.random.default_rng(seed)
    item_means = scores.reshape(len(scores), -1).mean(axis=1)
    means = item_means[rng.integers(0, len(item_means), size=(draws, len(item_means)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def krippendorff_alpha(ratings: np.ndarray) -> float:
    """Krippendorff's alpha for nominal labels; rows are raters, columns are units, and -1 marks a missing rating."""
    values = np.unique(ratings[ratings >= 0])
    coincidences = np.zeros((len(values), len(values)))
    for unit in ratings.T:
        counts = np.array([(unit == value).sum() for value in values], dtype=float)
        if counts.sum() < 2:
            continue
        coincidences += (np.outer(counts, counts) - np.diag(counts)) / (counts.sum() - 1)
    totals = coincidences.sum(axis=1)
    observed = coincidences.sum() - np.trace(coincidences)
    expected = (totals.sum() ** 2 - (totals ** 2).sum()) / (totals.sum() - 1)
    return float(1 - observed / expected)


def simulate(n_items: int, agent_runs: int, judge_runs: int, deterministic_share: float, judge_flip: float, rng: np.random.Generator) -> np.ndarray:
    """Pass or fail verdicts for a made-up eval.

    A `deterministic_share` of the items always passes or always fails; the agent passes each other item with a chance drawn
    evenly between 0 and 1. The judge reports the wrong outcome with chance `judge_flip`, independently on every call.
    """
    pass_chance = np.where(rng.random(n_items) < deterministic_share, rng.integers(0, 2, n_items).astype(float), rng.random(n_items))
    outcome = rng.random((n_items, agent_runs)) < pass_chance[:, None]
    flipped = rng.random((n_items, agent_runs, judge_runs)) < judge_flip
    return (outcome[:, :, None] ^ flipped).astype(float)


SCENARIOS = {"Agent noise is larger": (0.5, 0.05), "Judge noise is larger": (0.95, 0.20)}  # name -> (deterministic share of items, judge flip rate)
DESIGNS = [(100, 1, 1), (100, 1, 3), (100, 3, 1), (100, 3, 3), (300, 1, 1)]  # items, agent runs per item, judge runs per answer


def scenario_rows(seed: int = 20261115) -> list[dict]:
    """For each scenario: the components from a large sample, the estimate from 100 items with 3 x 3 runs, and the error of each design."""
    rng = np.random.default_rng(seed)
    rows = []
    for name, (deterministic_share, judge_flip) in SCENARIOS.items():
        reference = variance_components(simulate(20000, 4, 4, deterministic_share, judge_flip, rng))
        sample = simulate(100, 3, 3, deterministic_share, judge_flip, rng)
        rows.append({"scenario": name, "deterministic_share": deterministic_share, "judge_flip": judge_flip, "reference": reference,
                     "estimate": variance_components(sample), "mean": float(sample.mean()), "interval": bootstrap_interval(sample),
                     "alpha": krippendorff_alpha(sample[:, 0, :].T.astype(int)),
                     "designs": [{"design": design, "half_width": 100 * 1.96 * standard_error(reference, *design)} for design in DESIGNS]})
    return rows
