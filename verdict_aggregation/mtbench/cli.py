"""Command line for the calibration protocol: fetch, reproduce, sample, judge, report."""
import argparse
import json
from pathlib import Path

import pandas as pd

from verdict_aggregation.mtbench import data, judge, report, stats


def cmd_fetch(args: argparse.Namespace) -> None:
    data.fetch(args.data)
    print(f"{len(data.FILES)} files in {args.data}, all hashes match")


def cmd_reproduce(args: argparse.Namespace) -> None:
    human, gpt4 = data.load_votes(args.data)
    table, all_match = report.reproduction_table(human, gpt4)
    print(table)
    raise SystemExit(0 if all_match else 1)


def cmd_sample(args: argparse.Namespace) -> None:
    """A seeded sample: by default the same number of majority-label items per category and turn; with --consensus,
    TOTAL items where at least that many experts all agree, the same number per category."""
    human, _ = data.load_votes(args.data)
    questions = data.read_jsonl(args.data / "question.jsonl")
    if args.consensus:
        items = data.consensus_items(human, questions, args.consensus)
        share = data.equal_allocation(items["category"].value_counts().to_dict(), args.total)
        picked = items if args.all else pd.concat(
            group.sample(n=share[name], random_state=args.seed) for name, group in items.groupby("category"))
        source = f"where at least {args.consensus} experts voted and all agree"
    else:
        items = data.reference_items(human, questions)
        picked = items.groupby(["category", "turn"], group_keys=False).sample(n=args.per_stratum, random_state=args.seed)
        source = "with a human majority label"
    args.run.mkdir(parents=True, exist_ok=True)
    picked.sort_values("item_id").to_json(args.run / "sample.jsonl", orient="records", lines=True)
    print(f"{len(picked)} items from {len(items)} {source} -> {args.run / 'sample.jsonl'}")


def cmd_shared_errors(args: argparse.Namespace) -> None:
    from verdict_aggregation.mtbench import shared_errors

    result = shared_errors.analyse(args.votes, args.truth, args.replicates, args.seed, args.threshold)
    if args.judgments:
        result["calls"] = shared_errors.calls_summary(args.judgments)
    if args.sample:
        from verdict_aggregation.mtbench import controls

        result["controls"] = controls.analyse(result, args.votes, args.truth, args.sample, args.judgments,
                                              args.replicates, args.seed, args.threshold, args.draws)
    text = shared_errors.write(result, args.out)
    print(text)


def cmd_helpsteer3_sample(args: argparse.Namespace) -> None:
    """Draw the HelpSteer3 sample: ids, labels and scores go to OUT, the version with the text stays in the data folder."""
    from verdict_aggregation.mtbench import helpsteer3

    data.fetch(args.hs3_data, helpsteer3.FILES)
    items = helpsteer3.load_items(args.hs3_data / "validation.jsonl.gz")
    picked = helpsteer3.draw(items, args.per_tier, args.seed)
    helpsteer3.write_jsonl(picked, args.hs3_data / "sample_with_text.jsonl")
    helpsteer3.write_jsonl([helpsteer3.without_text(i) for i in picked], args.out)
    for name, rows in (("available", items), ("sampled", picked)):
        print(name, pd.crosstab([r["tier"] for r in rows], [r["category"] for r in rows], rownames=["tier"], colnames=["domain"]), sep="\n")


def cmd_helpsteer3_report(args: argparse.Namespace) -> None:
    from verdict_aggregation.mtbench import helpsteer3

    result = helpsteer3.analyse(args.votes, args.truth, data.read_jsonl(args.sample), args.replicates, args.seed)
    print(helpsteer3.write(result, args.out))


def cmd_judge(args: argparse.Namespace) -> None:
    prompts = {p["name"]: p for p in data.read_jsonl(args.data / "judge_prompts.jsonl")}
    references = {r["question_id"]: r["choices"][0]["turns"] for r in data.read_jsonl(args.data / "reference_answer.jsonl")}
    items = data.read_jsonl(args.sample or args.run / "sample.jsonl")[: args.limit]
    calls = [{"item_id": item["item_id"], "order": order, "prompt": judge.build_prompt(item, order, prompts, references)}
             for item in items for order in ("original", "swapped")]
    ask = judge.ask_api if args.backend == "api" else judge.ask_hermes
    judge.run_judge(calls, args.run / "judgments.jsonl", args.model, args.reasoning, args.workers, args.timeout, ask=ask)
    recorded = judge.read_judgments(args.run / "judgments.jsonl")
    print(f"{int(recorded['verdict'].notna().sum())} of {len(calls)} calls have a parsed verdict")


def cmd_export(args: argparse.Namespace) -> None:
    """Write votes.csv and truth.csv for select-panel: one judge per run folder under PANEL, verdicts combined over both orders."""
    sample = pd.DataFrame(data.read_jsonl(args.sample))
    if args.exclude:
        sample = sample[~sample["item_id"].isin({r["item_id"] for r in data.read_jsonl(args.exclude)})]
    args.out.mkdir(parents=True, exist_ok=True)
    truth = sample[["item_id", "human", "question_id"]].rename(columns={"item_id": "item", "human": "label", "question_id": "group"})
    truth.to_csv(args.out / "truth.csv", index=False)
    rows = []
    for folder in sorted(p for p in args.panel.iterdir() if (p / "judgments.jsonl").exists()):
        wide = judge.read_judgments(folder / "judgments.jsonl").pivot(index="item_id", columns="order", values="verdict")
        for item_id, row in wide.iterrows():
            label, _ = judge.combine(row.get("original"), row.get("swapped"))
            if label is not None and item_id in set(sample["item_id"]):
                rows.append({"item": item_id, "judge": folder.name, "label": label})
    if args.with_gpt4:
        _, gpt4 = data.load_votes(args.data)
        merged = sample[[*data.KEY, "item_id"]].merge(gpt4[[*data.KEY, "label"]].drop_duplicates(data.KEY), on=data.KEY)
        rows += [{"item": r.item_id, "judge": "gpt-4-2023-released", "label": r.label} for r in merged.itertuples()]
    votes = pd.DataFrame(rows, columns=["item", "judge", "label"])
    votes.to_csv(args.out / "votes.csv", index=False)
    print(f"{len(truth)} items, {votes['judge'].nunique()} judges, {len(votes)} verdicts -> {args.out}")


def cmd_report(args: argparse.Namespace) -> None:
    human, gpt4 = data.load_votes(args.data)
    sample = pd.DataFrame(data.read_jsonl(args.run / "sample.jsonl"))
    calls = judge.read_judgments(args.run / "judgments.jsonl")
    wide = calls.pivot(index="item_id", columns="order", values="verdict")
    combined = [judge.combine(row.get("original"), row.get("swapped")) for row in wide.to_dict("records")]
    verdicts = pd.DataFrame({"item_id": wide.index, "judge": [c[0] for c in combined]})
    frame = sample.merge(verdicts, on="item_id", how="left").merge(
        gpt4[[*data.KEY, "label"]].rename(columns={"label": "gpt4_2023"}), on=data.KEY, how="left")
    judged = frame.dropna(subset=["judge"])
    model = calls["model"].dropna().iloc[0]
    table, _ = report.reproduction_table(human, gpt4)
    by_category = stats.zones(judged, "judge", "category", args.replicates)
    by_turn = stats.zones(judged, "judge", "turn", args.replicates)
    text = f"""# Judge calibration report

Judge under calibration: `{model}`, run through Hermes Agent. Reference: majority vote of expert human labelers on MT-bench.

## 1. Reproduction of the published result

Agreement as defined in Zheng et al. 2023, computed from the released votes and compared with their Table 5.

{table}

## 2. Calibration on the sample

{len(judged)} of {len(frame)} sampled items have a verdict in both answer orders. Intervals are 95% and resample questions.

{report.coverage_table(frame)}

{report.judge_block(model, stats.summary(judged, 'judge', args.replicates))}
{report.judge_block('GPT-4 pairwise, 2023 release, same items', stats.summary(judged, 'gpt4_2023', args.replicates))}
## 3. Drift zones

A segment is a drift zone when its whole kappa interval is below the overall kappa.

{report.zone_table(by_category, 'category')}

{report.zone_table(by_turn, 'turn')}

## 4. Position consistency

{report.position_block(calls)}
"""
    (args.run / "report.md").write_text(text)
    (args.run / "report.json").write_text(json.dumps({
        "model": model, "items": len(judged), "judge": stats.summary(judged, "judge", args.replicates),
        "gpt4_2023": stats.summary(judged, "gpt4_2023", args.replicates),
        "by_category": by_category.to_dict("records"), "by_turn": by_turn.to_dict("records")}, indent=1))
    print(text)


def cmd_figures(args: argparse.Namespace) -> None:
    from verdict_aggregation.mtbench import figures

    for path in figures.make_figures(args.run, args.out or args.run / "figures"):
        print(path)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="verdict-aggregation mtbench", description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data/mtbench"))
    parser.add_argument("--run", type=Path, default=Path("runs/default"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch", help="download the pinned inputs").set_defaults(run_command=cmd_fetch)
    commands.add_parser("reproduce", help="recompute Table 5 of Zheng et al. 2023").set_defaults(run_command=cmd_reproduce)
    sample = commands.add_parser("sample", help="draw the calibration sample")
    sample.add_argument("--per-stratum", type=int, default=10)
    sample.add_argument("--seed", type=int, default=20261115)
    sample.add_argument("--consensus", type=int, default=None, metavar="K",
                        help="only items where at least K experts voted and all gave the same label; stratify by category")
    sample.add_argument("--total", type=int, default=50, help="with --consensus: items in the sample, split equally by category")
    sample.add_argument("--all", action="store_true", help="with --consensus: every consensus item instead of --total")
    sample.set_defaults(run_command=cmd_sample)
    shared = commands.add_parser("shared-errors", help="accuracy, shared mistakes and effective number of judges from votes.csv")
    shared.add_argument("--votes", type=Path, required=True)
    shared.add_argument("--truth", type=Path, required=True)
    shared.add_argument("--out", type=Path, required=True)
    shared.add_argument("--judgments", type=Path, default=None, help="folder with one run folder per judge, for a table of calls")
    shared.add_argument("--replicates", type=int, default=10000)
    shared.add_argument("--seed", type=int, default=20261222)
    shared.add_argument("--threshold", type=float, default=0.10,
                        help="practically relevant same-minus-cross-family gap in the both-wrong rate (decision rule)")
    shared.add_argument("--sample", type=Path, default=None,
                        help="the sample file; adds the difficulty, answer-order and answer-length checks and H1/H2 (PLAN_FULL.md)")
    shared.add_argument("--draws", type=int, default=2000, help="with --sample: curveball draws for the item-conditioned test")
    shared.set_defaults(run_command=cmd_shared_errors)
    hs3_sample = commands.add_parser("helpsteer3-sample", help="download HelpSteer3 and draw clear and close pairs")
    hs3_sample.add_argument("--hs3-data", type=Path, default=Path("data/helpsteer3"))
    hs3_sample.add_argument("--per-tier", type=int, default=200)
    hs3_sample.add_argument("--seed", type=int, default=20261223)
    hs3_sample.add_argument("--out", type=Path, required=True, help="sample file without the dataset text")
    hs3_sample.set_defaults(run_command=cmd_helpsteer3_sample)
    hs3_report = commands.add_parser("helpsteer3-report", help="shared mistakes on clear and close HelpSteer3 pairs from votes.csv")
    hs3_report.add_argument("--votes", type=Path, required=True)
    hs3_report.add_argument("--truth", type=Path, required=True)
    hs3_report.add_argument("--sample", type=Path, required=True)
    hs3_report.add_argument("--out", type=Path, required=True)
    hs3_report.add_argument("--replicates", type=int, default=10000)
    hs3_report.add_argument("--seed", type=int, default=20261223)
    hs3_report.set_defaults(run_command=cmd_helpsteer3_report)
    judging = commands.add_parser("judge", help="run the judge on the sample; rerun to resume")
    judging.add_argument("--model", required=True)
    judging.add_argument("--reasoning", default="low")
    judging.add_argument("--workers", type=int, default=4)
    judging.add_argument("--timeout", type=int, default=300)
    judging.add_argument("--limit", type=int, default=None, help="judge only the first N sampled items")
    judging.add_argument("--sample", type=Path, default=None, help="sample file shared by several judges; default RUN/sample.jsonl")
    judging.add_argument("--backend", choices=["hermes", "api"], default="hermes",
                         help="hermes: Hermes Agent with a Codex login; api: an OpenAI-compatible API set by JUDGE_* variables")
    judging.set_defaults(run_command=cmd_judge)
    export = commands.add_parser("export", help="write votes.csv and truth.csv for select-panel from a folder of judge runs")
    export.add_argument("--panel", type=Path, required=True, help="folder with one run folder per judge")
    export.add_argument("--sample", type=Path, required=True, help="the sample all judges were run on")
    export.add_argument("--out", type=Path, required=True)
    export.add_argument("--exclude", type=Path, default=None, help="leave out the items of this sample file")
    export.add_argument("--with-gpt4", action="store_true", help="add the GPT-4 verdicts that Zheng et al. released as one more judge")
    export.set_defaults(run_command=cmd_export)
    reporting = commands.add_parser("report", help="write report.md and report.json")
    reporting.add_argument("--replicates", type=int, default=2000)
    reporting.set_defaults(run_command=cmd_report)
    figures = commands.add_parser("figures", help="draw the figures of a run from its report.json and judgments.jsonl")
    figures.add_argument("--out", type=Path, default=None, help="directory for the PNG files; default RUN/figures")
    figures.set_defaults(run_command=cmd_figures)
    args = parser.parse_args(argv)
    args.run_command(args)


if __name__ == "__main__":
    main()
