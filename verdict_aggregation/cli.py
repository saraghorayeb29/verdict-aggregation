"""Command line: fetch the data, reproduce the published table, and write the report."""
import argparse
from pathlib import Path

from verdict_aggregation import data, experiments, simulation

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


def main() -> None:
    parser = argparse.ArgumentParser(prog="verdict-aggregation", description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch", help="download the pinned datasets").set_defaults(run=cmd_fetch)
    commands.add_parser("reproduce", help="recompute Table 6; exit 1 on a mismatch").set_defaults(run=cmd_reproduce)
    report = commands.add_parser("report", help="run every experiment and write the report")
    report.add_argument("--out", type=Path, default=Path("results/report.md"))
    report.set_defaults(run=cmd_report)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
