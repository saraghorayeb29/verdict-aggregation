"""Figures from a committed run: kappa with intervals overall and per category, confusion matrices, position consistency."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from verdict_aggregation.mtbench import judge
from verdict_aggregation.mtbench.data import LABELS

JUDGE_COLOUR, GPT4_COLOUR, GREY = "#1f4e79", "#c0504d", "#7f7f7f"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})


def load_report(run: Path) -> dict:
    return json.loads((run / "report.json").read_text())


def plot_kappa(report: dict, out: Path) -> None:
    """Overall kappa of the judge under calibration next to GPT-4 (2023) on the same items, then kappa per category."""
    model = report["model"]
    categories = [row for row in report["by_category"] if row["n"] >= 10]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw={"width_ratios": [1, 1.6]})

    for y, (_name, result, colour) in enumerate([(model, report["judge"], JUDGE_COLOUR), ("GPT-4 (2023 release)", report["gpt4_2023"], GPT4_COLOUR)]):
        low, high = result["kappa_ci"]
        left.errorbar(result["kappa"], y, xerr=[[result["kappa"] - low], [high - result["kappa"]]], fmt="o", color=colour, capsize=4, lw=1.5)
        left.text(low - 0.02, y, f"{result['kappa']:.2f} [{low:.2f}, {high:.2f}]", ha="right", va="center", fontsize=8.5)
    left.set_yticks([0, 1], [model, "GPT-4 (2023)"])
    left.set_ylim(-0.7, 1.7)
    left.set_xlim(0, 1)
    left.axvline(0, color=GREY, lw=0.8)
    left.set_xlabel("Cohen's kappa vs expert human majority")
    left.set_title(f"Overall, {report['items']} MT-Bench items", fontsize=10, loc="left")
    left.invert_yaxis()

    overall = report["judge"]["kappa"]
    for y, row in enumerate(categories):
        right.errorbar(row["kappa"], y, xerr=[[row["kappa"] - row["kappa_low"]], [row["kappa_high"] - row["kappa"]]],
                       fmt="o", color=JUDGE_COLOUR, capsize=3, lw=1.3)
        right.text(1.02, y, f"n={row['n']}", va="center", fontsize=8, color=GREY)
    right.axvline(overall, color=JUDGE_COLOUR, lw=0.8, ls="--")
    right.text(overall + 0.015, -0.55, f"overall {overall:.2f}", fontsize=8.5, color=JUDGE_COLOUR, va="center")
    right.set_yticks(range(len(categories)), [row["category"] for row in categories])
    right.set_xlim(0, 1.18)
    right.set_xticks(np.arange(0, 1.01, 0.2))
    right.set_xlabel("Cohen's kappa [95% CI, question-clustered bootstrap]")
    right.set_title(f"{model}, per category (categories with 10+ items)", fontsize=10, loc="left")
    right.set_ylim(len(categories) - 0.5, -0.9)
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def plot_confusion(report: dict, out: Path) -> None:
    """Row-normalised confusion matrices of both judges against the human label, with counts."""
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.6))
    for ax, (name, result) in zip(axes, [(report["model"], report["judge"]), ("GPT-4 (2023 release)", report["gpt4_2023"])], strict=True):
        matrix = np.array(result["confusion"])
        share = matrix / matrix.sum(axis=1, keepdims=True)
        ax.imshow(share, cmap="Blues", vmin=0, vmax=1)
        for i in range(3):
            for j in range(3):
                ax.text(j, i, f"{matrix[i, j]}\n{share[i, j]:.0%}", ha="center", va="center", fontsize=9, color="white" if share[i, j] > 0.5 else "black")
        ax.set_xticks(range(3), [f"judge: {label}" for label in LABELS], fontsize=8.5)
        ax.set_yticks(range(3), [f"human: {label}" for label in LABELS], fontsize=8.5)
        ax.set_title(f"{name}\nraw agreement {result['raw_agreement']:.2f}, kappa {result['kappa']:.2f}", fontsize=9.5)
        ax.spines[:].set_visible(False)
    fig.suptitle("Confusion against the expert human majority label (rows sum to 100%)", fontsize=10)
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def plot_position(run: Path, out: Path) -> None:
    """How verdicts move between the two answer orders: same, or toward the first or the second shown answer."""
    calls = judge.read_judgments(run / "judgments.jsonl")
    wide = calls.pivot(index="item_id", columns="order", values="verdict").dropna()
    as_model = wide["original"].map({"A": "first", "B": "second", "tie": "tie"})
    swapped_as_model = wide["swapped"].map({"A": "second", "B": "first", "tie": "tie"})
    differ = wide[as_model != swapped_as_model]
    chose_a = (differ["original"] == "A") | (differ["swapped"] == "A")
    chose_b = (differ["original"] == "B") | (differ["swapped"] == "B")
    counts = {"same verdict\nin both orders": len(wide) - len(differ), "moved toward\nanswer shown first": int((chose_a & ~chose_b).sum()),
              "moved toward\nanswer shown second": int((chose_b & ~chose_a).sum())}
    counts["other\ndisagreement"] = len(differ) - counts["moved toward\nanswer shown first"] - counts["moved toward\nanswer shown second"]
    counts = {k: v for k, v in counts.items() if v or "same" in k}
    fig, ax = plt.subplots(figsize=(6, 2.8))
    bars = ax.barh(list(counts), list(counts.values()), color=[JUDGE_COLOUR] + [GREY] * (len(counts) - 1))
    for bar, value in zip(bars, counts.values(), strict=True):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2, f"{value} ({value / len(wide):.0%})", va="center", fontsize=9)
    ax.set_xlim(0, len(wide) * 1.2)
    ax.set_xlabel(f"items ({len(wide)} judged in both answer orders)")
    ax.set_title("Position consistency: each item judged twice, answer order swapped", fontsize=10, loc="left")
    ax.invert_yaxis()
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def make_figures(run: Path, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    report = load_report(run)
    paths = [out_dir / "kappa.png", out_dir / "confusion.png", out_dir / "position.png"]
    plot_kappa(report, paths[0])
    plot_confusion(report, paths[1])
    plot_position(run, paths[2])
    return paths
