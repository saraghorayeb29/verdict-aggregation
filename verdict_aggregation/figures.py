"""Figures for the README. Each function recomputes its data with the existing experiment code and writes one PNG."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from verdict_aggregation import data, experiments, simulation, variance

INK, BLUE, ORANGE, GREEN, GREY, GRID = "#1f2933", "#2f6fde", "#e07b39", "#2e9e6b", "#9aa5b1", "#e4e7eb"
WIDTH = 7.2
METHOD_NAMES = {"MV": "Majority vote", "D&S": "Dawid-Skene"}
REDUNDANCY = {"D_PosSent": [1, 3, 5, 10, 20], "S_Rel": [1, 2, 3, 4, 5]}  # votes kept per item, as in the report
SHARES = [0.0, 0.25, 0.5, 0.75, 1.0]  # share of shared errors in the simulated panels
SHARE_COLOURS = dict(zip(SHARES, [BLUE, ORANGE, GREEN, GREY, INK]))
PANEL_SIZES = list(range(1, 16))
EQUAL_BUDGET_DESIGNS = [(900, 1, 1), (300, 3, 1), (300, 1, 3), (100, 9, 1), (100, 3, 3), (100, 1, 9)]  # items, agent runs, judge runs; 900 judge calls each


def apply_style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white", "figure.constrained_layout.use": True,
        "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "legend.frameon": False, "lines.linewidth": 1.6, "lines.markersize": 4.5,
    })


def save(figure, out: Path, name: str) -> Path:
    """Write one PNG at 200 dpi without the software tag, so the same data gives the same file."""
    out.mkdir(parents=True, exist_ok=True)
    figure.savefig(out / name, dpi=200, metadata={"Software": None})
    plt.close(figure)
    return out / name


def label_heights(values: list[float], gap: float) -> list[float]:
    """Heights for the labels at the line ends: the values, pushed apart until neighbours are at least `gap` apart."""
    order = sorted(range(len(values)), key=lambda index: values[index])
    heights = list(values)
    for below, above in zip(order, order[1:]):
        heights[above] = max(heights[above], heights[below] + gap)
    return heights


def reproduction(rows: list[dict], out: Path) -> Path:
    """Published accuracy against this code for the 8 cells of Table 6, and the difference with two standard deviations."""
    positions = range(len(rows))
    figure, (top, bottom) = plt.subplots(2, 1, figsize=(WIDTH, 5.4), sharex=True, height_ratios=[3, 2])
    top.plot([x - 0.13 for x in positions], [row["paper_accuracy"] for row in rows], "o", color=BLUE, label="Published (Zheng et al. 2017, Table 6)")
    top.errorbar([x + 0.13 for x in positions], [row["accuracy"] for row in rows], yerr=[row["accuracy_sd"] for row in rows],
                 fmt="o", color=ORANGE, capsize=3, label="This code (bar: 1 standard deviation of the random scoring rule)")
    for x, row in zip(positions, rows):
        top.annotate(f"{row['accuracy']:.2f}", (x + 0.13, row["accuracy"] + row["accuracy_sd"]), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=8)
    top.set_ylim(25, 108)
    top.set_ylabel("Accuracy (%)")
    top.set_title("Table 6 accuracy: published value against this code")
    top.legend(loc="lower left")
    bottom.axhline(0, color=INK, linewidth=0.8)
    bottom.errorbar(positions, [row["accuracy"] - row["paper_accuracy"] for row in rows], yerr=[2 * row["accuracy_sd"] for row in rows],
                    fmt="o", color=ORANGE, capsize=3)
    bottom.set_ylabel("This code minus published\n(percentage points)")
    bottom.set_title("Difference, with 2 standard deviations of the random scoring rule")
    bottom.set_xticks(list(positions), [f"{row['dataset']}\n{METHOD_NAMES[row['method']]}" for row in rows], fontsize=8)
    return save(figure, out, "reproduction.png")


def s_adult(rows: list[dict], out: Path) -> Path:
    """S_Adult accuracy on all gold items against the gold items that have votes."""
    rows = [row for row in rows if row["dataset"] == "S_Adult"]
    without, gold = rows[0]["gold_without_votes"], rows[0]["gold_items"]
    figure, axes = plt.subplots(figsize=(WIDTH, 3.8))
    positions = range(len(rows))
    axes.bar([x - 0.2 for x in positions], [row["accuracy"] for row in rows], 0.36, yerr=[row["accuracy_sd"] for row in rows],
             color=BLUE, ecolor=INK, capsize=3, label="All gold items (bar: 1 standard deviation of the random scoring rule)")
    axes.bar([x + 0.2 for x in positions], [row["accuracy_voted_only"] for row in rows], 0.36, color=ORANGE, label="Gold items that have votes")
    for x, row in zip(positions, rows):
        axes.annotate(f"{row['accuracy']:.1f}", (x - 0.2, row["accuracy"] + row["accuracy_sd"]), xytext=(0, 3), textcoords="offset points", ha="center")
        axes.annotate(f"{row['accuracy_voted_only']:.1f}", (x + 0.2, row["accuracy_voted_only"]), xytext=(0, 3), textcoords="offset points", ha="center")
    chance = 100 / 4
    axes.plot([-0.5, len(rows) - 0.5], [chance, chance], color=GREY, linestyle="--", linewidth=1)
    axes.annotate("a random label\nout of 4", (len(rows) - 0.45, chance), va="center", color=INK, fontsize=8)
    axes.set_xticks(list(positions), [METHOD_NAMES[row["method"]] for row in rows])
    axes.set_xlim(-0.5, len(rows) + 0.05)
    axes.set_ylim(0, 112)
    axes.set_ylabel("Accuracy (%)")
    axes.set_title(f"S_Adult: {without:,} of {gold:,} gold items ({100 * without / gold:.0f}%) have no vote and get a random label")
    axes.legend(loc="upper left", ncols=1)
    return save(figure, out, "s_adult.png")


def votes_per_item(rows: list[dict], out: Path) -> Path:
    """Accuracy against the number of votes kept per item, with a band of one standard deviation over the repetitions."""
    names = list(dict.fromkeys(row["dataset"] for row in rows))
    figure, panels = plt.subplots(1, len(names), figsize=(WIDTH, 3.5), squeeze=False)
    for axes, name in zip(panels[0], names):
        dataset = [row for row in rows if row["dataset"] == name]
        levels = [row["votes_per_item"] for row in dataset]
        for method, colour in (("MV", BLUE), ("D&S", ORANGE)):
            means = [row[f"{method}_mean"] for row in dataset]
            spreads = [row[f"{method}_std"] for row in dataset]
            axes.fill_between(levels, [m - s for m, s in zip(means, spreads)], [m + s for m, s in zip(means, spreads)], color=colour, alpha=0.2, linewidth=0)
            axes.plot(levels, means, "o-", color=colour)
            axes.annotate(METHOD_NAMES[method], (levels[-1], means[-1]), xytext=(-4, 7) if method == "D&S" else (0, -36), textcoords="offset points", ha="right", color=colour)
        axes.set_xticks(levels)
        axes.set_xlabel("Votes per item")
        axes.set_title(name, fontweight="normal")
    panels[0][0].set_ylabel("Accuracy (%)")
    figure.suptitle("Accuracy against votes per item (band: 1 standard deviation over 30 subsamples)", x=0.01, ha="left", fontsize=10, fontweight="bold")
    return save(figure, out, "votes_per_item.png")


def shared_errors(rows: list[dict], out: Path) -> Path:
    """Majority-vote accuracy against the number of judges, one line per share of shared errors."""
    figure, axes = plt.subplots(figsize=(WIDTH, 4.3))
    last = [row["MV_mean"] for share in SHARES for row in rows if row["scenario"] == share and row["judges"] == PANEL_SIZES[-1]]
    for (share, colour), height in zip(SHARE_COLOURS.items(), label_heights(last, 1.6)):
        line = [row for row in rows if row["scenario"] == share]
        sizes, means, spreads = [row["judges"] for row in line], [row["MV_mean"] for row in line], [row["MV_std"] for row in line]
        axes.fill_between(sizes, [m - s for m, s in zip(means, spreads)], [m + s for m, s in zip(means, spreads)], color=colour, alpha=0.15, linewidth=0)
        axes.plot(sizes, means, "o-", color=colour)
        axes.annotate(f"{100 * share:.0f}% shared", (sizes[-1] + 0.4, height), va="center", color=colour)
    axes.set_xticks(PANEL_SIZES)
    axes.set_xlim(0.5, PANEL_SIZES[-1] + 3.2)
    axes.set_xlabel("Judges in the panel")
    axes.set_ylabel("Majority-vote accuracy (%)")
    axes.set_title("Simulated panels: majority-vote accuracy by share of shared errors")
    return save(figure, out, "shared_errors.png")


def effective_judges(rows: list[dict], out: Path) -> Path:
    """The independent panel size with the same majority-vote accuracy as n correlated judges, at odd n."""
    rows = [row for row in simulation.effective_judges_rows(rows) if row["judges"] % 2 == 1]
    figure, axes = plt.subplots(figsize=(WIDTH, 4.3))
    sizes = sorted({row["judges"] for row in rows})
    last = [row["effective"] for share in SHARES for row in rows if row["share"] == share and row["judges"] == sizes[-1]]
    for (share, colour), height in zip(SHARE_COLOURS.items(), label_heights(last, 0.75)):
        line = [row for row in rows if row["share"] == share]
        axes.fill_between(sizes, [row["low"] for row in line], [row["high"] for row in line], color=colour, alpha=0.15, linewidth=0)
        axes.plot(sizes, [row["effective"] for row in line], "o-", color=colour)
        axes.annotate(f"{100 * share:.0f}% shared: {line[-1]['effective']:.1f}", (sizes[-1] + 0.4, height), va="center", color=colour)
    axes.set_xticks(sizes)
    axes.set_yticks(sizes)
    axes.set_xlim(0.5, sizes[-1] + 4.4)
    axes.set_xlabel("Judges in the panel")
    axes.set_ylabel("Independent judges with the same accuracy")
    axes.set_title("Simulated panels: n judges with shared errors, counted in independent judges")
    return save(figure, out, "effective_judges.png")


def noise_budget(scenarios: list[dict], out: Path) -> Path:
    """95% interval half-width of the pass rate for six designs that all use the same number of judge calls."""
    figure, axes = plt.subplots(figsize=(WIDTH, 3.9))
    positions = range(len(EQUAL_BUDGET_DESIGNS))
    for offset, colour, scenario in zip((-0.2, 0.2), (BLUE, ORANGE), scenarios):
        widths = [100 * 1.96 * variance.standard_error(scenario["reference"], *design) for design in EQUAL_BUDGET_DESIGNS]
        axes.bar([x + offset for x in positions], widths, 0.36, color=colour, label=scenario["scenario"])
        for x, width in zip(positions, widths):
            axes.annotate(f"{width:.1f}", (x + offset, width), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8)
    axes.set_xticks(list(positions), [f"{items} × {agent_runs} × {judge_runs}" for items, agent_runs, judge_runs in EQUAL_BUDGET_DESIGNS])
    axes.set_xlabel("Design: items × agent runs per item × judge runs per answer (900 judge calls each)")
    axes.set_ylabel("95% interval of the pass rate,\nplus or minus (percentage points)")
    axes.set_ylim(0, axes.get_ylim()[1] * 1.18)
    axes.set_title("Simulated eval: interval of the pass rate for six designs with 900 judge calls")
    axes.legend(loc="upper left", ncols=2)
    return save(figure, out, "noise_budget.png")


def panel_worth(out: Path, studies: Path = Path(__file__).parents[1] / "studies") -> Path:
    """Judges asked against the independent judges they are worth, from the saved results of the two studies."""
    mtbench = json.loads((studies / "open_ended_shared_errors/full/results/results.json").read_text())
    helpsteer = json.loads((studies / "helpsteer3_shared_errors/results/results.json").read_text())["sets"]["both"]["all"]
    figure, axes = plt.subplots(figsize=(WIDTH, 2.5))
    for row, (name, result) in enumerate((("MT-bench", mtbench), ("HelpSteer3", helpsteer))):
        asked, worth = result["effective_judges"]["n_judges"], result["effective_judges"]["kish_group_bootstrap"]["estimate"]
        for offset, value, colour, label in ((-0.19, asked, GREY, f"{asked} judges asked"), (0.19, worth, BLUE, f"worth {worth:.1f} independent judges")):
            axes.barh(row + offset, value, 0.34, color=colour)
            axes.annotate(label, (value + 0.2, row + offset), va="center", color=INK)
    axes.set_yticks([0, 1], ["MT-bench", "HelpSteer3"])
    axes.invert_yaxis()
    axes.set_xlim(0, 16)
    axes.xaxis.set_visible(False)
    axes.spines["bottom"].set_visible(False)
    axes.grid(False)
    axes.set_title("A dozen AI judges gave fewer than two independent opinions")
    return save(figure, out, "panel_worth.png")


def write_all(data_dir: Path, out: Path, n_items: int = 1000, repetitions: int = 30) -> list[Path]:
    """Recompute every figure. `n_items` and `repetitions` size the panel simulation and the vote subsampling."""
    apply_style()
    datasets = {name: data.load(data_dir, name) for name in data.FOLDERS}
    table = experiments.reproduction_rows(list(datasets.values()))
    redundancy = [row for name, levels in REDUNDANCY.items() for row in experiments.redundancy_rows(datasets[name], levels, repetitions)]
    panels = simulation.shared_error_rows(SHARES, PANEL_SIZES, n_items, repetitions)
    return [reproduction(table, out), s_adult(table, out), votes_per_item(redundancy, out), shared_errors(panels, out),
            effective_judges(panels, out), noise_budget(variance.scenario_rows(), out), panel_worth(out)]
