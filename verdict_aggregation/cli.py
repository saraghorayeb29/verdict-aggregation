"""Command line: fetch the data, reproduce the published table, and write the reports."""
import argparse
import sys
from pathlib import Path

from verdict_aggregation import data, experiments, irt, simulation, variance

REDUNDANCY = {"D_PosSent": [1, 3, 5, 10, 20], "S_Rel": [1, 2, 3, 4, 5]}
PANEL_SIZES = [3, 5, 10]


def load_all(data_dir: Path) -> list[data.Votes]:
    return [data.load(data_dir, name) for name in data.FOLDERS]


def number(value: float | None, sd: float | None = None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.2f}" if not sd or sd < 0.005 else f"{value:.2f} ± {sd:.2f}"


def reproduction_table(rows: list[dict]) -> str:
    lines = ["| Dataset | Method | Accuracy, paper | Accuracy, this code | F1, paper | F1, this code | Items scored at random | Match |",
             "|---|---|---|---|---|---|---|---|"]
    for row in rows:
        match = row["accuracy_match"] and row["f1_match"] is not False
        lines.append(f"| {row['dataset']} | {row['method']} | {row['paper_accuracy']:.2f} | {number(row['accuracy'], row['accuracy_sd'])} | "
                     f"{number(row['paper_f1'])} | {number(row['f1'], row['f1_sd'])} | {row['random_items']} of {row['gold_items']} | {'yes' if match else 'NO'} |")
    return "\n".join(lines)


def cmd_fetch(args: argparse.Namespace) -> None:
    data.fetch(args.data)
    print(f"4 datasets in {args.data}, archive hash matches")


def cmd_reproduce(args: argparse.Namespace) -> None:
    rows = experiments.reproduction_rows(load_all(args.data))
    print(reproduction_table(rows))
    raise SystemExit(0 if all(row["accuracy_match"] and row["f1_match"] is not False for row in rows) else 1)


def cmd_report(args: argparse.Namespace) -> None:
    datasets = load_all(args.data)
    by_name = {votes.name: votes for votes in datasets}
    rows = experiments.reproduction_rows(datasets)
    adult = [row for row in rows if row["dataset"] == "S_Adult"]
    redundancy = [row for name, levels in REDUNDANCY.items() for row in experiments.redundancy_rows(by_name[name], levels)]
    panels = simulation.simulation_rows(PANEL_SIZES)
    lines = [
        "# Results", "",
        "Written by `verdict-aggregation report`. Accuracy and F1 are percentages. A value with ± is a mean and a standard deviation.", "",
        "## 1. Reproduction of Table 6 of Zheng et al. (2017)", "",
        "MV is majority voting. D&S is the Dawid-Skene model. The scoring rule of the authors breaks a tied item at random, "
        "and it gives a random label to a gold item that has no vote. The ± is the standard deviation over 1,000 seeded draws of that rule. "
        "A cell matches when the paper value is within two standard deviations.", "",
        reproduction_table(rows), "",
        "## 2. S_Adult on the items that have votes", "",
        f"In the released files, {adult[0]['gold_without_votes']} of the {adult[0]['gold_items']} gold items of S_Adult have no vote. "
        "The scoring rule gives each of them a random label out of 4.", "",
        "| Method | Accuracy, all gold items | Accuracy, gold items with votes |", "|---|---|---|",
        *[f"| {row['method']} | {number(row['accuracy'], row['accuracy_sd'])} | {row['accuracy_voted_only']:.2f} |" for row in adult], "",
        "## 3. Accuracy against the number of votes per item", "",
        "Each item keeps r votes, chosen at random. Mean and standard deviation over 30 repetitions.", "",
        "| Dataset | Votes per item | MV | D&S |", "|---|---|---|---|",
        *[f"| {row['dataset']} | {row['votes_per_item']} | {number(row['MV_mean'], row['MV_std'])} | {number(row['D&S_mean'], row['D&S_std'])} |" for row in redundancy], "",
        "## 4. Simulated judge panels", "",
        "A simulation, not a measurement of real judges. 1,000 items with three labels. Every judge votes on every item. "
        "Each judge is right on 70% of the items, except in the second scenario: one judge at 90% and the others at 55%. "
        "Mean and standard deviation over 30 repetitions.", "",
        "| Scenario | Judges | MV | D&S |", "|---|---|---|---|",
        *[f"| {row['scenario']} | {row['judges']} | {number(row['MV_mean'], row['MV_std'])} | {number(row['D&S_mean'], row['D&S_std'])} |" for row in panels], "",
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines))
    print("\n".join(lines))


def cmd_psychometrics(args: argparse.Namespace) -> None:
    """Fit the item response model to each dataset and write what it says about voters and items."""
    lines = [
        "# Item response model on the crowd votes", "",
        "Written by `verdict-aggregation psychometrics`. GLAD gives each voter one ability and each item one ease. "
        "A vote is right with chance logistic(ability x ease). Accuracy and F1 are percentages.", "",
        "## 1. Accuracy against the published GLAD values and against the two other methods", "",
        "The paper values are from Table 6 of Zheng et al. (2017). This code is a new implementation with its own optimiser, "
        "so the values are close to the paper and are not a reproduction of it.", "",
        "| Dataset | GLAD, paper | GLAD, this code | MV, this code | D&S, this code | F1 GLAD, paper | F1 GLAD, this code |", "|---|---|---|---|---|---|---|",
    ]
    detail = []
    for votes in load_all(args.data):
        posterior, ability, ease = irt.glad(votes.items, votes.workers, votes.labels, votes.n_items, votes.n_workers, votes.n_labels)
        found = experiments.score(posterior, votes)
        others = {method: experiments.score(experiments.aggregate(votes, method), votes).accuracy for method in ("MV", "D&S")}
        paper_accuracy, paper_f1 = irt.PAPER_GLAD[votes.name]
        lines.append(f"| {votes.name} | {paper_accuracy:.2f} | {number(found.accuracy, found.accuracy_sd)} | {others['MV']:.2f} | {others['D&S']:.2f} | "
                     f"{number(paper_f1)} | {number(found.f1, found.f1_sd)} |")
        detail += [f"### {votes.name}", "",
                   f"{irt.votes_per_gold_item(votes):.1f} votes per gold item, {votes.n_labels} labels, {votes.n_workers} voters. "
                   f"The model gives {int((ability < 0).sum())} voters a negative ability: it estimates that they are right on fewer than half of their votes.", "",
                   "| Items, hardest quarter to easiest | Gold items | Mean ease | Majority vote accuracy |", "|---|---|---|---|",
                   *[f"| {group['group']} | {group['items']} | {group['mean_ease']:.2f} | {group['mv_accuracy']:.2f} |" for group in irt.accuracy_by_ease(votes, ease)], ""]
    lines += ["", "## 2. What the item parameter shows", "",
              "The model learns the ease of an item from the votes alone. It never sees the gold label. "
              "The check: the majority vote should be wrong more often on the items that the model calls hard.", "", *detail]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines))
    print("\n".join(lines))


def cmd_noise(args: argparse.Namespace) -> None:
    """Split the variance of a simulated eval into item, agent and judge parts, and price each repeated run."""
    lines = [
        "# Run-to-run noise: agent against judge", "",
        "Written by `verdict-aggregation noise`. Every number here comes from a simulation with a fixed seed. No agent and no judge ran.", "",
        "Each verdict is pass (1) or fail (0). An eval has items; each item gets several agent runs; each answer gets several judge runs. "
        "A nested analysis of variance splits the variance of one verdict into three parts.", "",
    ]
    for row in variance.scenario_rows():
        reference, estimate = row["reference"], row["estimate"]
        low, high = row["interval"]
        lines += [
            f"## {row['scenario']}", "",
            f"Assumptions: {100 * row['deterministic_share']:.0f}% of the items always pass or always fail, and the agent passes each other item with a chance "
            f"between 0 and 1. The judge reports the wrong outcome on {100 * row['judge_flip']:.0f}% of its calls.", "",
            "| Source of variance | From 20,000 items | Estimate from 100 items, 3 agent runs, 3 judge runs |", "|---|---|---|",
            f"| Items differ | {reference.item:.4f} | {estimate.item:.4f} |",
            f"| Agent differs between runs | {reference.agent:.4f} | {estimate.agent:.4f} |",
            f"| Judge differs between runs | {reference.judge:.4f} | {estimate.judge:.4f} |", "",
            f"On the sample of 100 items the pass rate is {100 * row['mean']:.1f}%, with a 95% interval of {100 * low:.1f}% to {100 * high:.1f}% "
            f"(bootstrap over items). Krippendorff's alpha between the 3 judge runs of one answer is {row['alpha']:.2f}.", "",
            "| Items | Agent runs per item | Judge runs per answer | Judge calls | 95% interval of the pass rate, plus or minus |", "|---|---|---|---|---|",
            *[f"| {design['design'][0]} | {design['design'][1]} | {design['design'][2]} | {design['design'][0] * design['design'][1] * design['design'][2]} | "
              f"{design['half_width']:.1f} points |" for design in row["designs"]], "",
        ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines))
    print("\n".join(lines))


def cmd_aggregate(args: argparse.Namespace) -> None:
    """Apply existing categorical methods to saved CSV votes, with seeded random ties."""
    import csv
    import json
    import numpy as np
    from verdict_aggregation import methods

    with args.votes.open(newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ["item", "worker", "label"]:
            raise ValueError("CSV header must be item,worker,label")
        rows = list(reader)
    if not rows or any(set(row) != {"item", "worker", "label"} or
                       any(not value for value in row.values()) for row in rows):
        raise ValueError("votes must contain nonempty item, worker and label strings")
    pairs = [(row["item"], row["worker"]) for row in rows]
    if len(set(pairs)) != len(pairs):
        raise ValueError("duplicate item/worker vote")
    item_names = list(dict.fromkeys(args.items or [row["item"] for row in rows]))
    label_names = sorted(set(args.labels or [row["label"] for row in rows]))
    if len(label_names) < 2:
        raise ValueError("at least two labels required; supply --labels for a single observed class")
    if any(row["item"] not in item_names or row["label"] not in label_names for row in rows):
        raise ValueError("vote outside explicit item or label set")
    votes = data.from_rows("saved", [[r["item"], r["worker"], r["label"]] for r in rows], {})
    voted_names = list(dict.fromkeys(row["item"] for row in rows))
    items = votes.items
    labels = np.array([label_names.index(r["label"]) for r in rows])
    if args.method == "MV":
        fitted = methods.majority_vote(items, labels, votes.n_items, len(label_names))
    else:
        fitted = methods.dawid_skene(items, votes.workers, labels, votes.n_items,
                                    votes.n_workers, len(label_names))[0]
    posterior = np.full((len(item_names), len(label_names)), 1 / len(label_names))
    for index, item in enumerate(voted_names):
        posterior[item_names.index(item)] = fitted[index]
    rng = np.random.default_rng(args.seed)
    output = []
    for index, item in enumerate(item_names):
        unvoted = item not in voted_names
        values = posterior[index]
        top = np.flatnonzero(np.isclose(values, values.max(), rtol=0, atol=1e-12))
        selected = int(rng.choice(top))
        output.append({"item": item, "verdict": label_names[selected], "unvoted": unvoted,
                       "tied_labels": [label_names[int(i)] for i in top],
                       "posterior": dict(zip(label_names, map(float, posterior[index])))})
    print(json.dumps({"method": args.method, "seed": args.seed, "items": output}, indent=2))


def cmd_figures(args: argparse.Namespace) -> None:
    """Recompute the data of every README figure and write the PNG files."""
    from verdict_aggregation import figures

    for path in figures.write_all(args.data, args.out):
        print(path)


def cmd_select_panel(args: argparse.Namespace) -> None:
    from verdict_aggregation import panel
    data = panel.read_csvs(args.votes, args.truth)
    dropped = 0
    if not args.keep_incomplete:
        data, dropped = panel.complete_items(data)
    result = panel.rank_panels(data, args.max_size, args.method, args.calls_per_verdict, args.replicates)
    result["items_dropped_incomplete"] = dropped
    panel.write_report(result, args.out)
    print(panel.report_markdown(result, top=5))


def main() -> None:
    if sys.argv[1:2] == ["mtbench"]:
        from verdict_aggregation.mtbench import cli as mtbench
        mtbench.main(sys.argv[2:])
        return
    parser = argparse.ArgumentParser(prog="verdict-aggregation", description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    commands = parser.add_subparsers(dest="command", required=True)
    aggregate = commands.add_parser("aggregate", help="aggregate saved item,worker,label CSV votes")
    aggregate.add_argument("votes", type=Path)
    aggregate.add_argument("--method", choices=["MV", "D&S"], default="MV")
    aggregate.add_argument("--seed", type=int, default=20261115)
    aggregate.add_argument("--items", nargs="+", help="explicit item universe, including unvoted items")
    aggregate.add_argument("--labels", nargs="+", help="explicit categorical label universe")
    aggregate.set_defaults(run=cmd_aggregate)
    commands.add_parser("fetch", help="download the pinned datasets").set_defaults(run=cmd_fetch)
    commands.add_parser("reproduce", help="recompute Table 6; exit 1 on a mismatch").set_defaults(run=cmd_reproduce)
    report = commands.add_parser("report", help="run every experiment and write the report")
    report.add_argument("--out", type=Path, default=Path("results/report.md"))
    report.set_defaults(run=cmd_report)
    psychometrics = commands.add_parser("psychometrics", help="fit the item response model and write its report")
    psychometrics.add_argument("--out", type=Path, default=Path("results/psychometrics.md"))
    psychometrics.set_defaults(run=cmd_psychometrics)
    noise = commands.add_parser("noise", help="split simulated run-to-run noise into agent and judge parts")
    noise.add_argument("--out", type=Path, default=Path("results/noise.md"))
    noise.set_defaults(run=cmd_noise)
    figures = commands.add_parser("figures", help="recompute and write the README figures")
    figures.add_argument("--out", type=Path, default=Path("figures"))
    figures.set_defaults(run=cmd_figures)
    select = commands.add_parser("select-panel", help="rank every panel of judges against reference labels")
    select.add_argument("votes", type=Path, help="CSV with item,judge,label")
    select.add_argument("truth", type=Path, help="CSV with item,label and an optional group column")
    select.add_argument("--max-size", type=int, default=5)
    select.add_argument("--method", choices=["MV", "D&S"], default="MV")
    select.add_argument("--calls-per-verdict", type=int, default=1, help="model calls behind one verdict, e.g. 2 for both answer orders")
    select.add_argument("--replicates", type=int, default=2000)
    select.add_argument("--keep-incomplete", action="store_true",
                        help="keep items that some judge did not answer; a missing verdict then scores at chance")
    select.add_argument("--out", type=Path, default=Path("results/panel"))
    select.set_defaults(run=cmd_select_panel)
    commands.add_parser("mtbench", help="LLM judges on MT-bench: fetch, reproduce, sample, judge, report, figures (see mtbench -h)")
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
