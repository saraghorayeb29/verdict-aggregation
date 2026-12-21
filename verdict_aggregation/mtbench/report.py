"""Render the calibration report as markdown from the agreement statistics."""
import pandas as pd

from verdict_aggregation.mtbench import stats
from verdict_aggregation.mtbench.data import LABELS

PAPER_TABLE_5 = {  # Zheng et al. 2023, Table 5: (turn, pair, setup) -> (agreement %, votes)
    (1, "GPT-4 pairwise vs human", "S1"): (66, 1343), (1, "GPT-4 pairwise vs human", "S2"): (85, 859),
    (1, "human vs human", "S1"): (63, 721), (1, "human vs human", "S2"): (81, 479),
    (2, "GPT-4 pairwise vs human", "S1"): (66, 1325), (2, "GPT-4 pairwise vs human", "S2"): (85, 864),
    (2, "human vs human", "S1"): (67, 707), (2, "human vs human", "S2"): (82, 474),
}


def reproduction_table(human: pd.DataFrame, gpt4: pd.DataFrame) -> tuple[str, bool]:
    lines = ["| Turn | Pair | Setup | Paper | This run | Votes (paper / this run) | Match |", "|---|---|---|---|---|---|---|"]
    all_match = True
    for (turn, pair, setup), (paper_pct, paper_votes) in PAPER_TABLE_5.items():
        agreement, votes = stats.paper_agreement(human, None if pair == "human vs human" else gpt4, turn, keep_ties=setup == "S1")
        match = round(agreement * 100) == paper_pct and votes == paper_votes
        all_match &= match
        lines.append(f"| {turn} | {pair} | {setup} | {paper_pct}% | {agreement:.1%} | {paper_votes} / {votes} | {'yes' if match else 'NO'} |")
    return "\n".join(lines), all_match


def judge_block(name: str, result: dict) -> str:
    def interval(key: str) -> str:
        low, high = result[f"{key}_ci"]
        return f"{result[key]:.2f} [{low:.2f}, {high:.2f}]"

    rows = "\n".join(f"| human: {label} | " + " | ".join(str(n) for n in result["confusion"][i]) + " |" for i, label in enumerate(LABELS))
    per_class = "\n".join(
        f"| {label} | {v['precision']:.2f} ({v['judge_n']} judge verdicts) | {v['recall']:.2f} ({v['reference_n']} human labels) |"
        for label, v in result["per_class"].items())
    return f"""### {name}

- Items: {result['n']}
- Raw agreement: {interval('raw_agreement')}
- Cohen's kappa: {interval('kappa')}
- A judge that always answers the most common human label scores {result['majority_class_agreement']:.2f} raw agreement and 0.00 kappa.

| | judge: first | judge: second | judge: tie |
|---|---|---|---|
{rows}

| Class | Precision | Recall |
|---|---|---|
{per_class}
"""


def coverage_table(frame: pd.DataFrame) -> str:
    """Sampled and judged items per category, so a partial run states what its statistics cover."""
    lines = ["| category | Sampled | Judged in both orders |", "|---|---|---|"]
    for category, group in frame.groupby("category"):
        lines.append(f"| {category} | {len(group)} | {int(group['judge'].notna().sum())} |")
    return "\n".join(lines)


def zone_table(table: pd.DataFrame, by: str) -> str:
    lines = [f"| {by} | Items | Raw agreement | Kappa [95% CI] | Drift zone |", "|---|---|---|---|---|"]
    for row in table.to_dict("records"):
        lines.append(f"| {row[by]} | {row['n']} | {row['raw_agreement']:.2f} | {row['kappa']:.2f} [{row['kappa_low']:.2f}, {row['kappa_high']:.2f}] | "
                     f"{'yes' if row['drift_zone'] else ''} |")
    return "\n".join(lines)


def position_block(calls: pd.DataFrame) -> str:
    """Share of items judged the same in both answer orders, and which position the judge favours when they differ."""
    wide = calls.pivot(index="item_id", columns="order", values="verdict").dropna()
    as_model = wide["original"].map({"A": "first", "B": "second", "tie": "tie"})
    swapped_as_model = wide["swapped"].map({"A": "second", "B": "first", "tie": "tie"})
    differ = wide[as_model != swapped_as_model]
    chose_a = (differ["original"] == "A") | (differ["swapped"] == "A")
    chose_b = (differ["original"] == "B") | (differ["swapped"] == "B")
    favours_a, favours_b = int((chose_a & ~chose_b).sum()), int((chose_b & ~chose_a).sum())
    same = len(wide) - len(differ)
    return (f"- Same verdict in both answer orders: {same} of {len(wide)} items ({same / len(wide):.0%}).\n"
            f"- Of the {len(differ)} items that differ, the judge moved toward the answer shown first in {favours_a} "
            f"and toward the answer shown second in {favours_b}.")
