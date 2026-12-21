"""Pick a judge panel: score every panel of judges against reference labels and rank them by accuracy and cost."""
import csv
import json
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np

from verdict_aggregation.methods import dawid_skene, majority_vote


@dataclass
class Verdicts:
    """Reference labels and judge verdicts on the same items, as integer codes."""
    items: list[str]
    judges: list[str]
    labels: list[str]
    truth: np.ndarray   # label code per item
    groups: np.ndarray  # group code per item; items in one group are resampled together
    votes: np.ndarray   # label code per item and judge, -1 when the judge gave no verdict


def read_csvs(votes_path: Path, truth_path: Path) -> Verdicts:
    """votes: item,judge,label. truth: item,label and an optional group column (default: the item)."""
    with truth_path.open() as handle:
        truth_rows = list(csv.DictReader(handle))
    with votes_path.open() as handle:
        vote_rows = list(csv.DictReader(handle))
    items = [row["item"] for row in truth_rows]
    judges = sorted({row["judge"] for row in vote_rows})
    labels = sorted({row["label"] for row in truth_rows} | {row["label"] for row in vote_rows})
    item_index = {item: i for i, item in enumerate(items)}
    label_index = {label: i for i, label in enumerate(labels)}
    group_names = [row.get("group") or row["item"] for row in truth_rows]
    group_index = {name: i for i, name in enumerate(dict.fromkeys(group_names))}
    votes = np.full((len(items), len(judges)), -1)
    for row in vote_rows:
        if row["item"] in item_index:
            votes[item_index[row["item"]], judges.index(row["judge"])] = label_index[row["label"]]
    return Verdicts(items, judges, labels, np.array([label_index[row["label"]] for row in truth_rows]),
                    np.array([group_index[name] for name in group_names]), votes)


def complete_items(data: Verdicts) -> tuple[Verdicts, int]:
    """Keep only the items that every judge gave a verdict on, so all panels are compared on the same items."""
    keep = (data.votes >= 0).all(axis=1)
    groups = np.unique(data.groups[keep], return_inverse=True)[1]
    return Verdicts([i for i, k in zip(data.items, keep) if k], data.judges, data.labels, data.truth[keep], groups,
                    data.votes[keep]), int((~keep).sum())


def expected_correct(posterior: np.ndarray, truth: np.ndarray) -> np.ndarray:
    """Per item, the chance that a random pick among the most likely labels is the true label."""
    top = np.isclose(posterior, posterior.max(axis=1, keepdims=True), rtol=0, atol=1e-12)
    return top[np.arange(len(truth)), truth] / top.sum(axis=1)


def panel_correct(data: Verdicts, panel: tuple[int, ...], method: str) -> np.ndarray:
    """Per item correctness of one panel's aggregated verdict; an item with no verdict from the panel scores at chance."""
    sub = data.votes[:, panel]
    item, judge = np.nonzero(sub >= 0)
    labels, n_items, n_labels = sub[item, judge], len(data.items), len(data.labels)
    if method == "MV" or len(panel) == 1:
        posterior = majority_vote(item, labels, n_items, n_labels)
    else:
        posterior, _ = dawid_skene(item, judge, labels, n_items, len(panel), n_labels)
        posterior[(sub < 0).all(axis=1)] = 1 / n_labels
    return expected_correct(posterior, data.truth)


def bootstrap_draws(groups: np.ndarray, replicates: int, seed: int) -> np.ndarray:
    """Weights per replicate and item: how often each item's group is drawn when the groups are resampled."""
    rng = np.random.default_rng(seed)
    n_groups = groups.max() + 1
    counts = np.stack([np.bincount(rng.integers(0, n_groups, n_groups), minlength=n_groups) for _ in range(replicates)])
    return counts[:, groups]


def pair_errors(data: Verdicts) -> list[dict]:
    """For each pair of judges: how often both are wrong, and how often they then give the same wrong label."""
    rows = []
    for a, b in combinations(range(len(data.judges)), 2):
        both = (data.votes[:, a] >= 0) & (data.votes[:, b] >= 0)
        wrong_a, wrong_b = data.votes[:, a] != data.truth, data.votes[:, b] != data.truth
        both_wrong = both & wrong_a & wrong_b
        either_wrong = both & (wrong_a | wrong_b)
        rows.append({"judges": [data.judges[a], data.judges[b]], "items": int(both.sum()),
                     "both_wrong": int(both_wrong.sum()),
                     "share_of_errors_shared": float(both_wrong.sum() / either_wrong.sum()) if either_wrong.any() else None,
                     "same_wrong_label": float((data.votes[both_wrong, a] == data.votes[both_wrong, b]).mean()) if both_wrong.any() else None})
    return rows


def rank_panels(data: Verdicts, max_size: int = 5, method: str = "MV", calls_per_verdict: int = 1,
                replicates: int = 2000, seed: int = 20261221) -> dict:
    """Score every panel up to max_size; compare each with the best panel on the same bootstrap draws."""
    weights = bootstrap_draws(data.groups, replicates, seed)
    panels = [p for size in range(1, max_size + 1) for p in combinations(range(len(data.judges)), size)]
    correct = np.stack([panel_correct(data, p, method) for p in panels])
    accuracy = correct.mean(axis=1)
    boot = (weights @ correct.T) / weights.sum(axis=1, keepdims=True)
    best = int(np.argmax(accuracy))
    gap = boot[:, [best]] - boot
    rows = [{"panel": [data.judges[j] for j in p], "size": len(p), "calls_per_item": len(p) * calls_per_verdict,
             "accuracy": float(accuracy[k]), "ci": [float(np.percentile(boot[:, k], 2.5)), float(np.percentile(boot[:, k], 97.5))],
             "gap_to_best_ci": [float(np.percentile(gap[:, k], 2.5)), float(np.percentile(gap[:, k], 97.5))],
             "tied_with_best": bool(np.percentile(gap[:, k], 2.5) <= 0)} for k, p in enumerate(panels)]
    rows.sort(key=lambda r: (-r["accuracy"], r["size"]))
    tied = [r for r in rows if r["tied_with_best"]]
    cheapest = min(tied, key=lambda r: (r["size"], -r["accuracy"]))
    return {"items": len(data.items), "groups": int(data.groups.max() + 1), "judges": data.judges, "method": method,
            "replicates": replicates, "seed": seed, "best": rows[0], "cheapest_tied_with_best": cheapest,
            "best_by_size": [next(r for r in rows if r["size"] == s) for s in range(1, max_size + 1)],
            "pairs": pair_errors(data), "panels": rows}


def percent(value: float) -> str:
    return f"{100 * value:.1f}"


def report_markdown(result: dict, top: int = 10) -> str:
    def panel_row(r: dict) -> str:
        low, high = r["ci"]
        return (f"| {' + '.join(r['panel'])} | {r['size']} | {r['calls_per_item']} | {percent(r['accuracy'])} "
                f"[{percent(low)}, {percent(high)}] | {'yes' if r['tied_with_best'] else 'no'} |")

    header = ["| Panel | Judges | Calls per item | Accuracy, % [95% CI] | Tied with best |", "|---|---|---|---|---|"]
    singles = sorted((r for r in result["panels"] if r["size"] == 1), key=lambda r: -r["accuracy"])
    pairs = sorted((p for p in result["pairs"] if p["share_of_errors_shared"] is not None),
                   key=lambda p: -p["share_of_errors_shared"])
    lines = [
        "# Judge panel report", "",
        f"{result['items']} items in {result['groups']} groups, {len(result['judges'])} judges, aggregation {result['method']}. "
        + (f"{result['items_dropped_incomplete']} items were left out because some judge gave no verdict on them. "
           if result.get("items_dropped_incomplete") else "") +
        f"Intervals resample groups ({result['replicates']} draws, seed {result['seed']}). "
        "A panel is tied with the best when the 95% interval of its gap to the best panel includes zero.", "",
        f"Best panel: {' + '.join(result['best']['panel'])}, {percent(result['best']['accuracy'])}%.", "",
        f"Cheapest panel tied with the best: {' + '.join(result['cheapest_tied_with_best']['panel'])}, "
        f"{percent(result['cheapest_tied_with_best']['accuracy'])}%.", "",
        "## Single judges", "", *header, *[panel_row(r) for r in singles], "",
        "## Best panel of each size", "", *header, *[panel_row(r) for r in result["best_by_size"]], "",
        f"## Top {top} panels", "", *header, *[panel_row(r) for r in result["panels"][:top]], "",
        "## Shared mistakes between judges", "",
        "Share of errors shared: of the items where at least one of the two judges is wrong, the share where both are.", "",
        "| Judges | Items | Both wrong | Share of errors shared | Same wrong label |", "|---|---|---|---|---|",
        *[f"| {' + '.join(p['judges'])} | {p['items']} | {p['both_wrong']} | {percent(p['share_of_errors_shared'])}% | "
          f"{'n/a' if p['same_wrong_label'] is None else percent(p['same_wrong_label']) + '%'} |" for p in pairs],
    ]
    return "\n".join(lines) + "\n"


def write_report(result: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "panels.json").write_text(json.dumps(result, indent=2) + "\n")
    (out / "panels.md").write_text(report_markdown(result))
