"""The S_Adult audit: how the published 36% accuracy arises from 1,184 gold items that have no vote.

Everything here reads the released archive of Zheng et al. (2017) and nothing else. Run it with
`verdict-aggregation audit` and compare each line against your own copy of the data.
"""
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from verdict_aggregation import data, experiments
from verdict_aggregation.data import Votes

PAPER = {"MV": 36.04, "D&S": 36.05, "GLAD": 36.47}  # Table 6 of Zheng et al. 2017, S_Adult accuracy in percent


@dataclass
class Coverage:
    """How the gold items of a dataset overlap with the items that have a vote."""
    dataset: str
    n_labels: int
    items_with_votes: int
    gold_items: int
    gold_with_votes: int
    gold_without_votes: int
    share_without_votes: float
    chance_level: float  # 1 / n_labels, what a random label scores on average


def coverage(votes: Votes) -> Coverage:
    gold_with = int((votes.truth >= 0).sum())
    gold_without = len(votes.unvoted_truth)
    return Coverage(votes.name, votes.n_labels, votes.n_items, gold_with + gold_without, gold_with, gold_without,
                    gold_without / (gold_with + gold_without), 1 / votes.n_labels)


def decomposition(votes: Votes, method: str) -> dict:
    """Published accuracy = (voted items × accuracy on them + unvoted items × chance) / all gold items; checked both ways."""
    posterior = experiments.aggregate(votes, method)
    on_voted = experiments.score(posterior, votes, include_items_without_votes=False).accuracy
    on_all = experiments.score(posterior, votes, include_items_without_votes=True)
    cover = coverage(votes)
    predicted = (cover.gold_with_votes * on_voted + cover.gold_without_votes * 100 * cover.chance_level) / cover.gold_items
    return {
        "method": method,
        "paper": PAPER.get(method),
        "accuracy_on_voted_items": on_voted,
        "accuracy_all_gold_items_expected": on_all.accuracy,
        "accuracy_all_gold_items_sd": on_all.accuracy_sd,
        "arithmetic": predicted,
        "arithmetic_matches_expected": bool(abs(predicted - on_all.accuracy) < 1e-9),
        "paper_within_two_sd": None if PAPER.get(method) is None else experiments.matches(PAPER[method], on_all.accuracy, on_all.accuracy_sd),
        "share_of_score_from_random_labels": (cover.gold_without_votes * 100 * cover.chance_level / cover.gold_items) / on_all.accuracy,
    }


def gold_label_mix(votes: Votes) -> dict:
    """Label counts of the gold items with and without votes; the two groups have different label mixes."""
    with_votes = np.bincount(votes.truth[votes.truth >= 0], minlength=votes.n_labels)
    without = np.bincount(votes.unvoted_truth, minlength=votes.n_labels)
    return {"labels": votes.label_names, "gold_with_votes": with_votes.tolist(), "gold_without_votes": without.tolist()}


def raw_archive_overlap(data_dir: Path) -> dict | None:
    """The same count from the authors' raw files gold.txt and labels.txt, before their conversion script wrote the CSVs."""
    archive = data_dir / "datasets.zip"
    if not archive.exists():
        return None
    import io
    import zipfile

    with zipfile.ZipFile(io.BytesIO(archive.read_bytes())) as bundle:
        gold_lines = bundle.read("datasets/s5_AdultContent/gold.txt").decode(errors="replace").splitlines()
        label_lines = bundle.read("datasets/s5_AdultContent/labels.txt").decode(errors="replace").splitlines()
    gold = {line.split()[0] for line in gold_lines if line.strip()}
    labelled = {line.split()[1] for line in label_lines if len(line.split()) >= 3}
    return {"gold_items": len(gold), "labelled_items": len(labelled), "gold_with_votes": len(gold & labelled), "gold_without_votes": len(gold - labelled)}


def audit(data_dir: Path) -> dict:
    datasets = [data.load(data_dir, name) for name in data.FOLDERS]
    adult = next(v for v in datasets if v.name == "S_Adult")
    return {
        "coverage": [asdict(coverage(v)) for v in datasets],
        "s_adult": {
            "decomposition": [decomposition(adult, method) for method in ("MV", "D&S")],
            "gold_label_mix": gold_label_mix(adult),
            "raw_archive": raw_archive_overlap(data_dir),
        },
    }


def render(result: dict) -> str:
    cover = {row["dataset"]: row for row in result["coverage"]}
    adult = cover["S_Adult"]
    rows = result["s_adult"]["decomposition"]
    mix = result["s_adult"]["gold_label_mix"]
    raw = result["s_adult"]["raw_archive"]
    lines = [
        "# S_Adult audit", "",
        "Written by `verdict-aggregation audit` from the released archive of Zheng et al. (2017). Accuracy in percent.", "",
        "## 1. Gold items without a vote, per dataset", "",
        "| Dataset | Labels | Gold items | Gold items with a vote | Gold items with no vote | Share with no vote | Chance level |",
        "|---|---|---|---|---|---|---|",
        *[f"| {r['dataset']} | {r['n_labels']} | {r['gold_items']} | {r['gold_with_votes']} | {r['gold_without_votes']} | "
          f"{100 * r['share_without_votes']:.1f}% | {100 * r['chance_level']:.0f}% |" for r in result["coverage"]], "",
        f"S_Adult is the outlier: {adult['gold_without_votes']} of {adult['gold_items']} gold items ({100 * adult['share_without_votes']:.1f}%) have no vote in `answer.csv`. "
        "The scoring code of the authors gives each such item a random label, so the published accuracy averages in a 25% coin flip on four fifths of the test set.", "",
        "## 2. How the published number arises", "",
        "| Method | Paper | On the gold items that have votes | Expected under the scoring rule, all gold items | "
        "Arithmetic: (voted × acc + unvoted × 25%) / all | Share of the score that is random labels |",
        "|---|---|---|---|---|---|",
        *[f"| {r['method']} | {r['paper']:.2f} | {r['accuracy_on_voted_items']:.2f} | {r['accuracy_all_gold_items_expected']:.2f} ± {r['accuracy_all_gold_items_sd']:.2f} | "
          f"{r['arithmetic']:.2f} | {100 * r['share_of_score_from_random_labels']:.0f}% |" for r in rows], "",
        f"Worked for majority vote: ({adult['gold_with_votes']} × {rows[0]['accuracy_on_voted_items'] / 100:.4f} + {adult['gold_without_votes']} × 0.25) / {adult['gold_items']} = "
        f"{rows[0]['arithmetic'] / 100:.4f}. The published 36.04 is one random draw of a rule whose expectation is {rows[0]['accuracy_all_gold_items_expected']:.2f} with standard deviation "
        f"{rows[0]['accuracy_all_gold_items_sd']:.2f}.", "",
        "## 3. Gold label mix of the two groups", "",
        "| Gold label | Items with votes | Items with no vote |", "|---|---|---|",
        *[f"| {label} | {w} | {wo} |" for label, w, wo in zip(mix["labels"], mix["gold_with_votes"], mix["gold_without_votes"], strict=True)], "",
        "The unvoted items are not a random subset: the label mix differs, so the two groups are not interchangeable and the voted-only accuracy "
        "should be read as the accuracy on the items that the crowd actually saw, not as the accuracy the methods would reach on the full gold set.", "",
    ]
    if raw:
        lines += ["## 4. The same count in the raw files", "",
                  f"`gold.txt` lists {raw['gold_items']} items and `labels.txt` covers {raw['labelled_items']} items; the overlap is {raw['gold_with_votes']} and "
                  f"{raw['gold_without_votes']} gold items have no label. This is the archive as released, before the authors' `AdultContent.py` wrote `answer.csv` and `truth.csv`.", ""]
    return "\n".join(lines)


def write(data_dir: Path, out_md: Path, out_json: Path) -> str:
    result = audit(data_dir)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(render(result))
    out_json.write_text(json.dumps(result, indent=1))
    return render(result)
