"""HelpSteer3 preference pairs: draw the sample and report shared mistakes on clear and on close pairs
(studies/helpsteer3_shared_errors/PLAN.md)."""
import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np

from verdict_aggregation import panel
from verdict_aggregation.mtbench import shared_errors

FILES = {"validation.jsonl.gz": (
    "https://huggingface.co/datasets/nvidia/HelpSteer3/resolve/f6d145777bcbde96137596340fab89793acd1031/preference/validation.jsonl.gz",
    "cd0d8b6efd7869a44c1b5ff91701232062555829b3c838abfd770d7dab6c7861")}
DOMAINS = ("general", "stem", "code")  # the dataset card says prompts in these three domains are in English
TIERS = ("clear", "close")
BALANCED = ["claude-opus-5", "claude-sonnet-4-6", "gemini-3.1-pro-preview", "gemini-4-neon", "gpt-5.6-sol", "gpt-6.1-sol"]
fmt = shared_errors.fmt


def tier(scores: list[int]) -> str | None:
    """clear: 3 raters on one side, all with |score| >= 2; close: 3 raters on one side, at least one |score| = 1."""
    if len(scores) != 3 or not (max(scores) < 0 or min(scores) > 0):
        return None
    return "clear" if min(map(abs, scores)) >= 2 else "close"


def render_context(context: list[dict]) -> str:
    """One user message as it is; a longer conversation as a transcript with FastChat's role headings."""
    if len(context) == 1:
        return context[0]["content"]
    return "\n\n".join(f"### {m['role'].capitalize()}:\n{m['content']}" for m in context)


def load_items(path: Path) -> list[dict]:
    """Every English pair in a tier, in the record format that `mtbench judge` and `mtbench export` read."""
    items, first_seen = [], {}
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle):
            row = json.loads(line)
            scores = [p["score"] for p in row["individual_preference"]]
            if row["domain"] not in DOMAINS or tier(scores) is None:
                continue
            question = render_context(row["context"])
            # pairs that share a conversation share a question_id, so the bootstrap resamples them together
            question_id = first_seen.setdefault(question, f"hs3-val-{line_number:04d}")
            answers = [[{"role": "user", "content": question}, {"role": "assistant", "content": row[key]}]
                       for key in ("response1", "response2")]
            items.append({"item_id": f"hs3-val-{line_number:04d}", "question_id": question_id, "category": row["domain"], "turn": 1,
                          "tier": tier(scores), "human": "first" if scores[0] < 0 else "second", "scores": scores,
                          "overall_preference": row["overall_preference"], "context_messages": len(row["context"]),
                          "conversation_first": answers[0], "conversation_second": answers[1]})
    return items


def proportional_allocation(available: dict[str, int], total: int) -> dict[str, int]:
    """Items per stratum in proportion to its size; leftover items go to the largest remainders (ties by name)."""
    total = min(total, sum(available.values()))
    exact = {name: total * count / sum(available.values()) for name, count in available.items()}
    share = {name: int(value) for name, value in exact.items()}
    for name in sorted(exact, key=lambda n: (share[n] - exact[n], n))[: total - sum(share.values())]:
        share[name] += 1
    return share


def draw(items: list[dict], per_tier: int, seed: int) -> list[dict]:
    """A seeded sample of per_tier items from each tier, stratified by domain in proportion."""
    rng, picked = np.random.default_rng(seed), []
    for name in TIERS:
        share = proportional_allocation(dict(sorted(Counter(i["category"] for i in items if i["tier"] == name).items())), per_tier)
        for domain, count in share.items():
            pool = [i for i in items if i["tier"] == name and i["category"] == domain]
            picked += [pool[k] for k in rng.choice(len(pool), count, replace=False)]
    return sorted(picked, key=lambda i: i["item_id"])


def write_jsonl(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def without_text(item: dict) -> dict:
    return {k: v for k, v in item.items() if not k.startswith("conversation_")}


def subset(data: panel.Verdicts, items: set[str], judges: list[str]) -> panel.Verdicts:
    rows = [k for k, item in enumerate(data.items) if item in items]
    columns = [data.judges.index(j) for j in judges]
    groups = np.unique(data.groups[rows], return_inverse=True)[1]
    return panel.Verdicts([data.items[k] for k in rows], judges, data.labels, data.truth[rows], groups, data.votes[np.ix_(rows, columns)])


def majority(data: panel.Verdicts, replicates: int, seed: int) -> dict:
    """Majority-vote accuracy with its interval; a tied vote counts as a fraction of a correct answer."""
    correct = panel.panel_correct(data, tuple(range(len(data.judges))), "MV")
    weights = np.vstack([np.ones((1, len(correct))), panel.bootstrap_draws(data.groups, replicates, seed)])
    return shared_errors.summarise(weights @ correct / weights.sum(axis=1))


def preference_strength(items: list[dict]) -> dict:
    """How strongly the raters preferred the better answer: mean |score| over raters and items, and the overall |score| counts."""
    overall = Counter(abs(i["overall_preference"]) for i in items)
    return {"items": len(items), "mean_abs_score": float(np.mean([np.abs(i["scores"]) for i in items])) if items else None,
            "overall_abs_counts": {str(k): overall[k] for k in (1, 2, 3)}}


def analyse(votes_path: Path, truth_path: Path, sample: list[dict], replicates: int, seed: int) -> dict:
    """The measures of shared_errors for each tier and for both, with all judges and with two judges per family."""
    data, dropped = panel.complete_items(panel.read_csvs(votes_path, truth_path))
    analysed = [i for i in sample if i["item_id"] in set(data.items)]
    result = {"items_dropped_incomplete": dropped, "replicates": replicates, "seed": seed, "sets": {}, "all_judges_wrong": {}}
    for name in (*TIERS, "both"):
        members = [i for i in analysed if name in (i["tier"], "both")]
        ids = {i["item_id"] for i in members}
        result["sets"][name] = {}
        for label, judges in (("all", data.judges), ("balanced", BALANCED)):
            part = subset(data, ids, judges)
            block = shared_errors.analyse_verdicts(part, replicates, seed)
            block.pop("decision")  # the pilot's scale-up rule has no role here
            block["majority_vote"] = majority(part, replicates, seed)
            result["sets"][name][label] = block
        part = subset(data, ids, data.judges)
        wrong = part.votes != part.truth[:, None]
        tie = part.votes == (part.labels.index("tie") if "tie" in part.labels else -1)
        result["sets"][name]["wrong_verdicts"] = {j: {"tie": int((wrong & tie)[:, k].sum()), "other_answer": int((wrong & ~tie)[:, k].sum())}
                                                  for k, j in enumerate(part.judges)}
        missed = {item for item, row in zip(part.items, wrong, strict=True) if row.all()}
        result["all_judges_wrong"][name] = {"item_ids": sorted(missed),
                                            "missed_by_all": preference_strength([i for i in members if i["item_id"] in missed]),
                                            "other_items": preference_strength([i for i in members if i["item_id"] not in missed])}
    return result


def markdown(result: dict) -> str:
    sets, names = result["sets"], (*TIERS, "both")
    head = {"clear": "Clear", "close": "Close", "both": "Both"}

    def table(rows: list[tuple[str, callable]], first: str) -> list[str]:
        return [f"| {first} | " + " | ".join(head[n] for n in names) + " |", "|---" * 4 + "|",
                *[f"| {label} | " + " | ".join(cell(sets[n]) for n in names) + " |" for label, cell in rows], ""]

    n_all = len(sets["both"]["all"]["judges"])
    judges = sorted(sets["both"]["all"]["judges"], key=lambda j: -j["accuracy"]["estimate"])
    accuracy = {n: {j["judge"]: j["accuracy"] for j in sets[n]["all"]["judges"]} for n in names}
    lines = ["# Shared mistakes among LLM judges on HelpSteer3 pairs", "",
             f"Items: {', '.join(str(sets[n]['all']['items']) + ' ' + n for n in names)}. {result['items_dropped_incomplete']} sampled items were "
             f"left out because some judge had no verdict. Intervals are 95% percentile intervals over {result['replicates']} bootstrap draws "
             f"(seed {result['seed']}) that resample conversations.", "",
             "## Accuracy against the human preference", "",
             "| Judge | " + " | ".join(head[n] for n in names) + " | Wrong verdicts: ties, other answer |", "|---|---|---|---|---|",
             *[f"| {j['judge']} | " + " | ".join(fmt(accuracy[n][j["judge"]]) for n in names)
               + " | {tie}, {other_answer} |".format(**sets["both"]["wrong_verdicts"][j["judge"]]) for j in judges],
             *[f"| {label} | " + " | ".join(fmt(sets[n][key]["majority_vote"]) for n in names) + " | |"
               for label, key in ((f"Majority vote, {n_all} judges", "all"), (f"Majority vote, {len(BALANCED)} balanced judges", "balanced"))], ""]
    for key, title in (("balanced", f"Two judges per family ({', '.join(BALANCED)})"), ("all", f"All {n_all} judges")):
        pairs = sets["both"][key]["family_pairs"]
        rows = [(f"{measure}, {side}", lambda s, m=m, side_key=side_key: fmt(s[key][m][side_key]))
                for m, measure in (("both_wrong", "Both wrong where either is wrong"), ("same_wrong_label", "Same wrong label where both are wrong"),
                                   ("phi", "Phi correlation of errors"))
                for side_key, side in (("same_family", "same family"), ("cross_family", "cross family"), ("same_minus_cross", "same minus cross"))]
        rows += [("Mean phi, all pairs", lambda s: fmt(s[key]["phi"]["all_pairs"])),
                 ("Effective number of judges", lambda s: fmt(s[key]["effective_judges"]["kish_group_bootstrap"])),
                 ("Items all these judges got right", lambda s: str(s[key]["descriptive"]["all_judges_right"])),
                 ("Items all these judges got wrong", lambda s: str(s[key]["descriptive"]["all_judges_wrong"]))]
        lines += [f"## {title}", "", f"{pairs['same']} same-family and {pairs['cross']} cross-family pairs.", "", *table(rows, "Measure")]
    lines += [f"## Human preference on the items that all {n_all} judges got wrong", "",
              "Overall preference is the dataset's combined score: 1 slightly better, 2 better, 3 much better.", "",
              "| Set | Items | Mean rater strength (1 to 3) | Overall 1 | Overall 2 | Overall 3 |", "|---|---|---|---|---|---|"]
    for n in names:
        for key, label in (("missed_by_all", "missed by all judges"), ("other_items", "other items")):
            s = result["all_judges_wrong"][n][key]
            mean = "n/a" if s["mean_abs_score"] is None else f"{s['mean_abs_score']:.2f}"
            lines.append(f"| {head[n]}, {label} | {s['items']} | {mean} | " + " | ".join(str(v) for v in s["overall_abs_counts"].values()) + " |")
    return "\n".join(lines) + "\n"


def write(result: dict, out: Path) -> str:
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(shared_errors.rounded(result), indent=1) + "\n")
    text = markdown(result)
    (out / "results.md").write_text(text)
    return text
