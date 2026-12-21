"""Agreement statistics for a judge against a reference: kappa, per-class precision and recall, clustered bootstrap."""
from itertools import combinations

import numpy as np
import pandas as pd

from verdict_aggregation.mtbench.data import KEY, LABELS


def confusion(reference: pd.Series, judge: pd.Series) -> np.ndarray:
    """Rows are the reference label, columns are the judge label, in LABELS order."""
    index = {label: i for i, label in enumerate(LABELS)}
    matrix = np.zeros((len(LABELS), len(LABELS)), dtype=int)
    for ref, pred in zip(reference, judge, strict=True):
        matrix[index[ref], index[pred]] += 1
    return matrix


def raw_agreement(matrix: np.ndarray) -> float:
    return float(np.trace(matrix) / matrix.sum())


def cohens_kappa(matrix: np.ndarray) -> float:
    """Agreement above the level expected from each side's label frequencies; nan when that level is 1."""
    total = matrix.sum()
    observed = np.trace(matrix) / total
    expected = float((matrix.sum(axis=1) * matrix.sum(axis=0)).sum() / total**2)
    return float("nan") if expected == 1 else float((observed - expected) / (1 - expected))


def majority_class_agreement(matrix: np.ndarray) -> float:
    """Raw agreement of a judge that always answers the most common reference label; its kappa is 0."""
    return float(matrix.sum(axis=1).max() / matrix.sum())


def precision_recall(matrix: np.ndarray) -> dict[str, dict[str, float]]:
    """Per-class precision and recall, with the two win labels pooled into one 'win' class."""
    def ratio(hit: int, out_of: int) -> float:
        return float(hit / out_of) if out_of else float("nan")

    wins = [LABELS.index("first"), LABELS.index("second")]
    tie = LABELS.index("tie")
    win_hits = int(sum(matrix[i, i] for i in wins))
    return {
        "win": {"precision": ratio(win_hits, int(matrix[:, wins].sum())), "recall": ratio(win_hits, int(matrix[wins, :].sum())),
                "judge_n": int(matrix[:, wins].sum()), "reference_n": int(matrix[wins, :].sum())},
        "tie": {"precision": ratio(int(matrix[tie, tie]), int(matrix[:, tie].sum())), "recall": ratio(int(matrix[tie, tie]), int(matrix[tie, :].sum())),
                "judge_n": int(matrix[:, tie].sum()), "reference_n": int(matrix[tie, :].sum())},
    }


def bootstrap_ci(frame: pd.DataFrame, judge: str, statistic, replicates: int = 2000, seed: int = 20261115) -> tuple[float, float]:
    """95% percentile interval that resamples questions, because items of one question are not independent."""
    rng = np.random.default_rng(seed)
    groups = [group for _, group in frame.groupby("question_id")]
    values = []
    for _ in range(replicates):
        picked = pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        value = statistic(confusion(picked["human"], picked[judge]))
        if not np.isnan(value):
            values.append(value)
    if not values:
        return float("nan"), float("nan")
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def summary(frame: pd.DataFrame, judge: str, replicates: int = 2000) -> dict:
    matrix = confusion(frame["human"], frame[judge])
    return {
        "n": int(matrix.sum()),
        "confusion": matrix.tolist(),
        "raw_agreement": raw_agreement(matrix),
        "raw_agreement_ci": bootstrap_ci(frame, judge, raw_agreement, replicates),
        "kappa": cohens_kappa(matrix),
        "kappa_ci": bootstrap_ci(frame, judge, cohens_kappa, replicates),
        "majority_class_agreement": majority_class_agreement(matrix),
        "per_class": precision_recall(matrix),
    }


def zones(frame: pd.DataFrame, judge: str, by: str, replicates: int = 2000) -> pd.DataFrame:
    """Kappa per segment; a segment is a drift zone when its whole interval is below the overall kappa."""
    overall = cohens_kappa(confusion(frame["human"], frame[judge]))
    rows = []
    for value, group in frame.groupby(by):
        matrix = confusion(group["human"], group[judge])
        low, high = bootstrap_ci(group, judge, cohens_kappa, replicates)
        rows.append({by: value, "n": len(group), "raw_agreement": raw_agreement(matrix), "kappa": cohens_kappa(matrix),
                     "kappa_low": low, "kappa_high": high, "drift_zone": high < overall})
    return pd.DataFrame(rows).sort_values("kappa").reset_index(drop=True)


def paper_agreement(left: pd.DataFrame, right: pd.DataFrame | None, turn: int, keep_ties: bool) -> tuple[float, int]:
    """Agreement as Zheng et al. 2023 define it: over vote pairs on the same item; within one group when right is None."""
    left = left[left["turn"] == turn]
    if right is None:
        pairs = [pair for _, group in left.groupby(KEY) for pair in combinations(group["label"], 2)]
    else:
        merged = left.merge(right[right["turn"] == turn][[*KEY, "label"]], on=KEY, suffixes=("", "_right"))
        pairs = list(zip(merged["label"], merged["label_right"], strict=True))
    if not keep_ties:
        pairs = [(a, b) for a, b in pairs if a != "tie" and b != "tie"]
    return sum(a == b for a, b in pairs) / len(pairs), len(pairs)
