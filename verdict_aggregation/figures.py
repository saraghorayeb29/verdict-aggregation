"""Figures from the computed results: the S_Adult decomposition, accuracy against votes per item, shared-error panels, noise designs."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

MV, DS, GREY, RED = "#1f4e79", "#e07b00", "#7f7f7f", "#c0504d"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})


def plot_s_adult(audit: dict, out: Path) -> None:
    """Left: gold items with and without a vote. Right: accuracy on voted items against the published number, for each method."""
    cover = next(row for row in audit["coverage"] if row["dataset"] == "S_Adult")
    rows = audit["s_adult"]["decomposition"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1, 1.4]})

    left.barh([0], [cover["gold_with_votes"]], color=MV, label=f"have votes: {cover['gold_with_votes']}")
    left.barh([0], [cover["gold_without_votes"]], left=[cover["gold_with_votes"]], color=GREY, hatch="///", edgecolor="white",
              label=f"no vote at all: {cover['gold_without_votes']} ({100 * cover['share_without_votes']:.0f}%)")
    left.set_yticks([])
    left.set_xlim(0, cover["gold_items"])
    left.set_xlabel(f"the {cover['gold_items']} gold items of S_Adult")
    left.set_title("Scored items that no worker ever labelled", fontsize=10, loc="left")
    left.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), frameon=False, fontsize=9, ncol=1)
    left.spines["left"].set_visible(False)

    x = np.arange(len(rows))
    width = 0.27
    right.bar(x - width, [r["paper"] for r in rows], width, color=RED, label="published (Table 6)")
    right.bar(x, [r["accuracy_all_gold_items_expected"] for r in rows], width, color=GREY,
              yerr=[2 * r["accuracy_all_gold_items_sd"] for r in rows], capsize=3, label="this code, same scoring rule (±2 sd)")
    right.bar(x + width, [r["accuracy_on_voted_items"] for r in rows], width, color=MV, label="this code, items that have votes")
    for i, r in enumerate(rows):
        right.text(i - width, r["paper"] + 1.5, f"{r['paper']:.1f}", ha="center", fontsize=8.5)
        right.text(i + width, r["accuracy_on_voted_items"] + 1.5, f"{r['accuracy_on_voted_items']:.1f}", ha="center", fontsize=8.5)
    right.axhline(25, color=GREY, lw=0.8, ls=":")
    right.set_xticks(x, [{"MV": "Majority vote", "D&S": "Dawid-Skene"}[r["method"]] for r in rows])
    right.set_xlim(-0.6, len(rows) + 0.1)
    right.text(len(rows) + 0.05, 25, "chance\n(4 labels)", fontsize=8, color=GREY, ha="right", va="bottom")
    right.set_ylim(0, 100)
    right.set_ylabel("accuracy, %")
    right.set_title("The published 36% is 75–76% on the voted items, diluted by chance", fontsize=10, loc="left")
    right.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, fontsize=8.5, ncol=3)
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def plot_redundancy(rows: list[dict], out: Path) -> None:
    """Accuracy of each method as a function of votes per item, one panel per dataset."""
    datasets = list(dict.fromkeys(r["dataset"] for r in rows))
    fig, axes = plt.subplots(1, len(datasets), figsize=(4.6 * len(datasets), 3.4), sharey=False)
    for ax, name in zip(np.atleast_1d(axes), datasets, strict=True):
        sub = [r for r in rows if r["dataset"] == name]
        levels = [r["votes_per_item"] for r in sub]
        for key, colour, label in (("MV", MV, "Majority vote"), ("D&S", DS, "Dawid-Skene")):
            mean = np.array([r[f"{key}_mean"] for r in sub])
            std = np.array([r[f"{key}_std"] for r in sub])
            ax.plot(levels, mean, "o-", color=colour, label=label, lw=1.5)
            ax.fill_between(levels, mean - std, mean + std, color=colour, alpha=0.18, lw=0)
        ax.set_xticks(levels)
        ax.set_xlabel("votes per item (random subsample, mean ± sd over 30 draws)")
        ax.set_ylabel("accuracy on gold items with votes, %")
        ax.set_title(name, fontsize=10, loc="left")
        ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def plot_panels(rows: list[dict], out: Path) -> None:
    """Majority vote and Dawid-Skene accuracy per panel size, one line per scenario; shared errors flatten the curve."""
    scenarios = list(dict.fromkeys(r["scenario"] for r in rows))
    sizes = sorted({r["judges"] for r in rows})
    styles = ["-", "--", "-.", ":"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, key, title in zip(axes, ("MV", "D&S"), ("Majority vote", "Dawid-Skene"), strict=True):
        for scenario, style in zip(scenarios, styles, strict=False):
            sub = [r for r in rows if r["scenario"] == scenario]
            mean = np.array([r[f"{key}_mean"] for r in sub])
            std = np.array([r[f"{key}_std"] for r in sub])
            ax.errorbar([r["judges"] for r in sub], mean, yerr=std, fmt="o" + style, color=MV if key == "MV" else DS, capsize=3, lw=1.3, label=scenario)
        ax.axhline(70, color=GREY, lw=0.8, ls=":", label="a single judge at 70%" if key == "MV" else None)
        ax.set_xticks(sizes)
        ax.set_xlim(sizes[0] - 0.6, sizes[-1] + 0.6)
        ax.set_xlabel("judges on the panel")
        ax.set_title(title, fontsize=10, loc="left")
    axes[0].set_ylabel("accuracy, %")
    axes[0].set_ylim(65, 100)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, -0.08), frameon=False, fontsize=8.5, ncol=3)
    fig.suptitle("Simulated judge panels, 1,000 items, mean ± sd over 30 draws: more judges stop helping once their errors are shared",
                 fontsize=10, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def plot_noise(rows: list[dict], out: Path) -> None:
    """Half-width of the 95% interval of the pass rate for each design, under the two noise scenarios."""
    designs = [d["design"] for d in rows[0]["designs"]]
    labels = [f"{n} items\n{a} agent run{'s' if a > 1 else ''}\n{j} judge run{'s' if j > 1 else ''}\n({n * a * j} calls)" for n, a, j in designs]
    x = np.arange(len(designs))
    width = 0.38
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for offset, row, colour in zip((-width / 2, width / 2), rows, (MV, DS), strict=True):
        values = [d["half_width"] for d in row["designs"]]
        bars = ax.bar(x + offset, values, width, color=colour, label=row["scenario"])
        for bar, value in zip(bars, values, strict=True):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 0.15, f"±{value:.1f}", ha="center", fontsize=8)
    ax.set_xticks(x, labels, fontsize=8)
    ax.set_ylabel("95% interval of the pass rate, ± points")
    ax.set_title("Where to spend judge calls depends on whether the agent or the judge is the noisy part (simulation)", fontsize=10, loc="left")
    ax.legend(frameon=False, fontsize=9)
    ax.set_ylim(0, max(d["half_width"] for row in rows for d in row["designs"]) * 1.2)
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def make_figures(audit: dict, redundancy: list[dict], panels: list[dict], noise: list[dict], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [out_dir / "s_adult.png", out_dir / "redundancy.png", out_dir / "panels.png", out_dir / "noise.png"]
    plot_s_adult(audit, paths[0])
    plot_redundancy(redundancy, paths[1])
    plot_panels(panels, paths[2])
    plot_noise(noise, paths[3])
    return paths
