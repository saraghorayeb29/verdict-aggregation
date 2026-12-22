"""Checks added for the full run (studies/open_ended_shared_errors/PLAN_FULL.md): item difficulty, answer order and
answer length as possible causes of shared mistakes, and the pre-registered hypotheses H1 and H2.

Difficulty is defined from the item alone (MT-bench category, turn, number of expert votes, whether the prompt carries
a reference answer), never from judge outcomes. Every bootstrap measure uses the same question-group weights as
shared_errors.analyse, so its intervals are comparable with the primary measures.
"""
import json
from itertools import combinations
from pathlib import Path

import numpy as np

from verdict_aggregation import panel
from verdict_aggregation.mtbench import judge, shared_errors
from verdict_aggregation.mtbench.shared_errors import kish, pair_means, summarise

KOHLI_UPPER = 2.48


def answer_length(conversation: list[dict], turn: int) -> int:
    """Characters of the answer to the judged turn (turn 1: the first answer; turn 2: the second answer)."""
    return len(conversation[2 * turn - 1]["content"])


def item_features(sample_path: Path, items: list[str]) -> dict[str, np.ndarray]:
    """Per analysed item, in the order of items: category, turn, expert votes, reference prompt, and which answer is longer."""
    rows = {r["item_id"]: r for r in (json.loads(line) for line in sample_path.read_text().splitlines() if line.strip())}
    picked = [rows[i] for i in items]
    first = np.array([answer_length(r["conversation_first"], r["turn"]) for r in picked])
    second = np.array([answer_length(r["conversation_second"], r["turn"]) for r in picked])
    return {
        "category": np.array([r["category"] for r in picked]),
        "turn": np.array([int(r["turn"]) for r in picked]),
        "expert_votes": np.array([int(r["human_votes"]) for r in picked]),
        "reference": np.array([r["category"] in judge.NEEDS_REFERENCE for r in picked]),
        "longer": np.where(first > second, "first", np.where(second > first, "second", "")),
    }


def strata(features: dict[str, np.ndarray]) -> np.ndarray:
    """The primary difficulty strata: MT-bench category x turn, as integer codes."""
    keys = [f"{c}|t{t}" for c, t in zip(features["category"], features["turn"], strict=True)]
    return np.unique(keys, return_inverse=True)[1]


def within_strata_phi(votes: np.ndarray, truth: np.ndarray, codes: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Pooled within-stratum phi per replicate: the covariance and variances of two judges' error indicators are
    computed around each stratum's own error rates and summed over strata (weighted by stratum size) before the
    correlation is formed. A shared mistake that only reflects both judges finding a stratum hard does not count."""
    weights = np.atleast_2d(weights).astype(float)
    error = (votes != truth[:, None]).astype(float)
    n_rep, n_judges = weights.shape[0], votes.shape[1]
    cov = np.zeros((n_rep, n_judges, n_judges))
    var = np.zeros((n_rep, n_judges))
    for code in np.unique(codes):
        keep = codes == code
        w, e = weights[:, keep], error[keep]
        total = w.sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            rate = np.where(total[:, None] > 0, (w @ e) / total[:, None], 0.0)
        both = np.einsum("rn,na,nb->rab", w, e, e)
        cov += both - total[:, None, None] * rate[:, :, None] * rate[:, None, :]
        var += total[:, None] * rate * (1 - rate)
    denom = np.sqrt(var[:, :, None] * var[:, None, :])
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(denom > 0, cov / denom, np.nan)


def subset_block(votes, truth, weights, families, pairs) -> dict:
    """Both-wrong rate, same-wrong-label rate and phi by family, and Kish N_eff, on a subset of items."""
    same = [(a, b) for a, b in pairs if families[a] == families[b]]
    cross = [(a, b) for a, b in pairs if families[a] != families[b]]
    m = shared_errors.measures(votes, truth, weights)
    block = {"items": int(len(truth)), "errors_per_judge": [int(x) for x in (votes != truth[:, None]).sum(axis=0)]}
    for name in ("both_wrong", "same_wrong_label", "phi"):
        s, c = pair_means(m[name], same), pair_means(m[name], cross)
        block[name] = {"same_family": summarise(s), "cross_family": summarise(c), "same_minus_cross": summarise(s - c)}
    block["phi"]["all_pairs"] = summarise(pair_means(m["phi"], pairs))
    block["kish"] = summarise(kish(pair_means(m["phi"], pairs), votes.shape[1]))
    block["pairs_undefined_phi"] = int(sum(np.isnan(m["phi"][0, a, b]) for a, b in pairs))
    return block


def curveball(rows: list[np.ndarray], trades: int, rng: np.random.Generator) -> None:
    """Curveball trades in place (Strona et al. 2014): each trade swaps a random share of the judges that only one of
    two items has, so every item keeps its number of erring judges and every judge its number of errors."""
    n = len(rows)
    for _ in range(trades):
        a, b = rng.choice(n, 2, replace=False)
        only_a, only_b = rows[a] & ~rows[b], rows[b] & ~rows[a]
        pool = np.flatnonzero(only_a | only_b)
        if len(pool) == 0 or not only_a.any() or not only_b.any():
            continue
        rng.shuffle(pool)
        k = int(only_a.sum())
        shared = rows[a] & rows[b]
        rows[a] = shared.copy()
        rows[b] = shared.copy()
        rows[a][pool[:k]] = True
        rows[b][pool[k:]] = True


def same_family_share(error: np.ndarray, same_mask: np.ndarray) -> float:
    """Among all pairs of judges wrong on the same item, summed over items, the share that are same-family pairs."""
    both = error.T.astype(float) @ error.astype(float)
    upper = np.triu(np.ones_like(both, dtype=bool), 1)
    total = both[upper].sum()
    return float(both[upper & same_mask].sum() / total) if total else float("nan")


def coerror_test(error: np.ndarray, families: list[str], draws: int = 2000, seed: int = 20261222) -> dict:
    """Item-conditioned test of H2: the observed same-family share of co-erring pairs against its distribution when
    errors are reshuffled among judges with every item's error count and every judge's error count held fixed."""
    same_mask = np.array([[fa == fb for fb in families] for fa in families])
    observed = same_family_share(error, same_mask)
    informative = [row.copy() for row in error if 0 < row.sum() < len(row)]
    fixed = error[[not (0 < row.sum() < len(row)) for row in error]]
    rng = np.random.default_rng(seed)
    curveball(informative, 10 * len(informative), rng)
    null = []
    for _ in range(draws):
        curveball(informative, len(informative), rng)
        null.append(same_family_share(np.vstack([np.array(informative), fixed]) if len(fixed) else np.array(informative), same_mask))
    null = np.array(null)
    return {"observed": observed, "null_mean": float(null.mean()),
            "null_range": [float(np.percentile(null, 2.5)), float(np.percentile(null, 97.5))],
            "p_one_sided": float((1 + (null >= observed).sum()) / (1 + len(null))),
            "items_informative": len(informative), "draws": draws, "seed": seed}


def order_effects(judges_dir: Path, items: list[str], judges: list[str], wrong: np.ndarray, weights: np.ndarray) -> list[dict]:
    """Per judge with recorded calls: the rate of items whose verdict changed with the answer order, which position it
    favoured on those items, and the share of its wrong verdicts that are ties caused by such a change."""
    index = {item: k for k, item in enumerate(items)}
    rows = []
    for j, name in enumerate(judges):
        path = judges_dir / name / "judgments.jsonl"
        if not path.exists():
            continue
        wide = judge.read_judgments(path).pivot(index="item_id", columns="order", values="verdict")
        flipped = np.zeros(len(items), dtype=bool)
        both_a = both_b = 0
        for item_id, row in wide.iterrows():
            if item_id not in index:
                continue
            _, changed = judge.combine(row.get("original"), row.get("swapped"))
            flipped[index[item_id]] = changed
            both_a += changed and row.get("original") == "A" and row.get("swapped") == "A"
            both_b += changed and row.get("original") == "B" and row.get("swapped") == "B"
        w = np.atleast_2d(weights).astype(float)
        rate = (w @ flipped) / w.sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            from_flip = (w @ (flipped & wrong[:, j])) / (w @ wrong[:, j])
        rows.append({"judge": name, "items": len(items), "order_changed": int(flipped.sum()),
                     "order_changed_rate": summarise(rate), "first_shown_both_orders": int(both_a),
                     "second_shown_both_orders": int(both_b), "wrong": int(wrong[:, j].sum()),
                     "wrong_from_order_change": int((flipped & wrong[:, j]).sum()),
                     "wrong_from_order_change_share": summarise(from_flip)})
    return rows


def verbosity(labels: np.ndarray, truth: np.ndarray, longer: np.ndarray, judges: list[str], weights: np.ndarray) -> dict:
    """Per judge, the share of wrong verdicts that pick the longer answer (ties in the denominator), and among all its
    win verdicts the share that pick the longer answer; the consensus labels give the reference share."""
    w = np.atleast_2d(weights).astype(float)
    wrong = labels != truth[:, None]
    picks_longer = (labels == longer[:, None]) & (longer[:, None] != "")
    wins = np.isin(labels, ["first", "second"])
    with np.errstate(divide="ignore", invalid="ignore"):
        wrong_longer = (w @ (wrong & picks_longer)) / (w @ wrong)
        wins_longer = (w @ (wins & picks_longer)) / (w @ wins)
        all_wrong_longer = (w @ (wrong & picks_longer).sum(axis=1)) / (w @ wrong.sum(axis=1))
        truth_wins = np.isin(truth, ["first", "second"])
        truth_longer = (w @ (truth_wins & (truth == longer))) / (w @ truth_wins)
        reversal = wrong & wins & truth_wins[:, None]
        reversal_longer = (w @ (reversal & picks_longer).sum(axis=1)) / (w @ reversal.sum(axis=1))
        tie_win = wins & (truth == "tie")[:, None]
        tie_win_longer = (w @ (tie_win & picks_longer).sum(axis=1)) / (w @ tie_win.sum(axis=1))
    return {
        "judges": [{"judge": name, "wrong": int(wrong[:, j].sum()), "wrong_pick_longer": int((wrong & picks_longer)[:, j].sum()),
                    "wrong_wins": int((wrong & wins)[:, j].sum()),
                    "wrong_pick_longer_share": summarise(wrong_longer[:, j]), "wins": int(wins[:, j].sum()),
                    "wins_pick_longer_share": summarise(wins_longer[:, j])} for j, name in enumerate(judges)],
        "all_judges_wrong_pick_longer_share": summarise(all_wrong_longer),
        "consensus_wins_longer_share": summarise(truth_longer),
        "reversals": int(reversal.sum()), "reversals_pick_longer_share": summarise(reversal_longer),
        "wins_on_tie_items": int(tie_win.sum()), "wins_on_tie_items_pick_longer_share": summarise(tie_win_longer),
        "items_equal_length": int((longer == "").sum()),
    }


def classify(ci: list[float], threshold: float) -> str:
    """Where a 95% interval of a same-minus-cross gap lies relative to zero and to a practical threshold."""
    low, high = ci
    if low >= threshold:
        return "practically relevant gap: the whole interval is at or above the threshold"
    if high <= -threshold:
        return "practically relevant gap in the other direction: the whole interval is at or below minus the threshold"
    if -threshold < low and high < threshold:
        zero = "excludes zero" if low > 0 or high < 0 else "includes zero"
        return f"no practically relevant gap: the whole interval lies within +/-threshold ({zero})"
    return "unresolved: the interval crosses the threshold"


def hypotheses(core: dict, within_kish: dict, within_gap: dict, threshold: float) -> dict:
    """H1 and H2 outcomes by the rules written in PLAN_FULL.md before the run."""
    neff = core["effective_judges"]["kish_group_bootstrap"]
    low, high = neff["ci"]
    if high <= KOHLI_UPPER:
        h1 = f"supported: the whole interval is at or below Kohli's upper value {KOHLI_UPPER}"
    elif low > KOHLI_UPPER:
        h1 = f"rejected: the whole interval is above Kohli's upper value {KOHLI_UPPER}, so open-ended judging is less correlated"
    else:
        h1 = f"not settled: the interval contains Kohli's upper value {KOHLI_UPPER}"
    wlow, whigh = within_kish["ci"]
    h1_within = ("at or below" if whigh <= KOHLI_UPPER else "above" if wlow > KOHLI_UPPER else "contains") + f" {KOHLI_UPPER}"
    gap = core["both_wrong"]["same_minus_cross"]
    h2 = classify(gap["ci"], threshold)
    supported = gap["ci"][0] >= threshold
    return {"kohli_upper": KOHLI_UPPER, "threshold": threshold,
            "H1": {"n_eff": neff, "outcome": h1, "within_strata_n_eff": within_kish,
                   "within_strata_interval": h1_within},
            "H2": {"both_wrong_gap": gap, "outcome": h2, "supported": bool(supported),
                   "within_strata_phi_gap": within_gap, "within_strata_outcome": classify(within_gap["ci"], threshold)}}


def analyse(core: dict, votes_path: Path, truth_path: Path, sample_path: Path, judges_dir: Path | None,
            replicates: int = 10000, seed: int = 20261222, threshold: float = 0.10, draws: int = 2000) -> dict:
    """All checks of PLAN_FULL.md on the complete-case items of shared_errors.analyse."""
    data, _ = panel.complete_items(panel.read_csvs(votes_path, truth_path))
    features = item_features(sample_path, data.items)
    families = [shared_errors.family(j) for j in data.judges]
    n_items, n_judges = len(data.items), len(data.judges)
    pairs = list(combinations(range(n_judges), 2))
    same = [(a, b) for a, b in pairs if families[a] == families[b]]
    cross = [(a, b) for a, b in pairs if families[a] != families[b]]
    weights = np.vstack([np.ones((1, n_items)), panel.bootstrap_draws(data.groups, replicates, seed)])
    labels = np.array(data.labels)[data.votes]
    truth = np.array(data.labels)[data.truth]
    error = data.votes != data.truth[:, None]

    codes = strata(features)
    phi_w = within_strata_phi(data.votes, data.truth, codes, weights)
    s, c, a = pair_means(phi_w, same), pair_means(phi_w, cross), pair_means(phi_w, pairs)
    within = {"strata": int(codes.max() + 1), "definition": "category x turn",
              "phi": {"all_pairs": summarise(a), "same_family": summarise(s), "cross_family": summarise(c),
                      "same_minus_cross": summarise(s - c)},
              "kish": summarise(kish(a, n_judges)),
              "kish_if_all_pairs_like_same_family": summarise(kish(s, n_judges)),
              "kish_if_all_pairs_like_cross_family": summarise(kish(c, n_judges)),
              "pairs_undefined_phi": int(sum(np.isnan(phi_w[0, x, y]) for x, y in pairs))}

    groups = {
        "turn": {f"turn {t}": features["turn"] == t for t in (1, 2)},
        "expert_votes": {"2 experts": features["expert_votes"] == 2, "3 or more experts": features["expert_votes"] >= 3},
        "reference_prompt": {"with reference answer (math, reasoning, coding)": features["reference"],
                             "without reference answer": ~features["reference"]},
        "category": {cat: features["category"] == cat for cat in sorted(set(features["category"]))},
    }
    by_stratum = {name: {label: subset_block(data.votes[mask], data.truth[mask], weights[:, mask], families, pairs)
                         for label, mask in parts.items()} for name, parts in groups.items()}

    phi_all = shared_errors.measures(data.votes, data.truth, weights)["phi"]
    family_panels = {}
    for fam in sorted(set(families)):
        members = [k for k in range(n_judges) if families[k] == fam]
        if len(members) >= 2:
            family_panels[fam] = {"judges": [data.judges[k] for k in members],
                                  "kish": summarise(kish(pair_means(phi_all, list(combinations(members, 2))), len(members)))}
    mix = {"kish_3_same_family_pairs": summarise(kish(pair_means(phi_all, same), 3)),
           "kish_3_cross_family_pairs": summarise(kish(pair_means(phi_all, cross), 3))}

    result = {
        "items": n_items, "judges": data.judges,
        "difficulty": {"within_strata": within, "by_stratum": by_stratum,
                       "coerror_test": coerror_test(error, families, draws, seed)},
        "family_mix": {"single_family_panels": family_panels, **mix},
        "position": order_effects(judges_dir, data.items, data.judges, error, weights) if judges_dir else [],
        "verbosity": verbosity(labels, truth, features["longer"], data.judges, weights),
    }
    result["hypotheses"] = hypotheses(core, within["kish"], within["phi"]["same_minus_cross"], threshold)
    return result


fmt = shared_errors.fmt


def markdown(result: dict) -> str:
    h, d = result["hypotheses"], result["difficulty"]
    w = d["within_strata"]
    lines = [
        "## Pre-registered hypotheses (PLAN_FULL.md)", "",
        f"H1, open-ended judging is no less correlated than fixed-form: N_eff {fmt(h['H1']['n_eff'])} against Kohli's upper "
        f"value {h['kohli_upper']}. Outcome: {h['H1']['outcome']}. Within difficulty strata: N_eff "
        f"{fmt(h['H1']['within_strata_n_eff'])}, interval {h['H1']['within_strata_interval']}.", "",
        f"H2, cross-family pairs share fewer mistakes: same-minus-cross both-wrong gap {fmt(h['H2']['both_wrong_gap'])}, "
        f"threshold {h['threshold']:.2f}. Outcome: {h['H2']['outcome']}. Within difficulty strata, phi gap "
        f"{fmt(h['H2']['within_strata_phi_gap'])}: {h['H2']['within_strata_outcome']}.", "",
        "## Item difficulty", "",
        f"Primary control: phi computed within {w['strata']} strata ({w['definition']}), pooled over strata. "
        f"{w['pairs_undefined_phi']} pairs have an undefined within-stratum phi.", "",
        "| Quantity | Value [95% CI] |", "|---|---|",
        f"| Mean within-stratum phi, all pairs | {fmt(w['phi']['all_pairs'])} |",
        f"| Same family | {fmt(w['phi']['same_family'])} |",
        f"| Cross family | {fmt(w['phi']['cross_family'])} |",
        f"| Same minus cross | {fmt(w['phi']['same_minus_cross'])} |",
        f"| N_eff, Kish, within strata | {fmt(w['kish'])} |",
        f"| N_eff if every pair were like same-family pairs | {fmt(w['kish_if_all_pairs_like_same_family'])} |",
        f"| N_eff if every pair were like cross-family pairs | {fmt(w['kish_if_all_pairs_like_cross_family'])} |", "",
        "Shared mistakes within each stratum (question-group bootstrap within the stratum's items):", "",
        "| Stratum | Items | Errors per judge, min to max | Both wrong, same | Both wrong, cross | Same minus cross | Phi, same minus cross | N_eff |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, parts in d["by_stratum"].items():
        for label, b in parts.items():
            lines.append(f"| {name}: {label} | {b['items']} | {min(b['errors_per_judge'])} to {max(b['errors_per_judge'])} | "
                         f"{fmt(b['both_wrong']['same_family'])} | {fmt(b['both_wrong']['cross_family'])} | "
                         f"{fmt(b['both_wrong']['same_minus_cross'])} | {fmt(b['phi']['same_minus_cross'])} | {fmt(b['kish'])} |")
    t = d["coerror_test"]
    lines += ["", f"Item-conditioned test (secondary): of all pairs of judges wrong on the same item, {t['observed']:.3f} are "
              f"same-family pairs. With each item's number of erring judges and each judge's number of errors held fixed "
              f"({t['draws']} curveball draws over {t['items_informative']} items where some but not all judges are wrong), "
              f"the expected share is {t['null_mean']:.3f} [{t['null_range'][0]:.3f}, {t['null_range'][1]:.3f}]; "
              f"one-sided p = {t['p_one_sided']:.4f}.", "",
              "## Family mix", "", "| Panel | N_eff [95% CI] |", "|---|---|"]
    for fam, block in result["family_mix"]["single_family_panels"].items():
        lines.append(f"| {fam} only ({len(block['judges'])} judges) | {fmt(block['kish'])} |")
    lines += [f"| 3 judges at the same-family mean phi | {fmt(result['family_mix']['kish_3_same_family_pairs'])} |",
              f"| 3 judges at the cross-family mean phi | {fmt(result['family_mix']['kish_3_cross_family_pairs'])} |", ""]
    if result["position"]:
        lines += ["## Answer order", "",
                  "| Judge | Items whose verdict changed with the order | Rate [95% CI] | First shown both times | Second shown both times | "
                  "Wrong verdicts | Wrong because the order changed the verdict | Share [95% CI] |", "|---|---|---|---|---|---|---|---|"]
        lines += [f"| {p['judge']} | {p['order_changed']} of {p['items']} | {fmt(p['order_changed_rate'])} | "
                  f"{p['first_shown_both_orders']} | {p['second_shown_both_orders']} | {p['wrong']} | "
                  f"{p['wrong_from_order_change']} | {fmt(p['wrong_from_order_change_share'])} |" for p in result["position"]]
        lines.append("")
    v = result["verbosity"]
    lines += ["## Answer length", "",
              f"Longer means more characters in the answer to the judged turn; {v['items_equal_length']} items have answers of "
              f"equal length. Among the consensus labels that name a winner, {fmt(v['consensus_wins_longer_share'])} pick the "
              f"longer answer. Over all judges, {fmt(v['all_judges_wrong_pick_longer_share'])} of wrong verdicts pick the "
              "longer answer (a wrong tie counts as not picking it). Added after the run: among the "
              f"{v['reversals']} verdicts that name the other answer than the consensus winner, "
              f"{fmt(v['reversals_pick_longer_share'])} pick the longer one; among the {v['wins_on_tie_items']} verdicts that name a "
              f"winner where the consensus is a tie, {fmt(v['wins_on_tie_items_pick_longer_share'])} do.", "",
              "| Judge | Wrong verdicts | Wrong and name a winner | Wrong and pick the longer answer | Share of wrong [95% CI] | "
              "Wins that pick the longer answer [95% CI] |", "|---|---|---|---|---|---|"]
    lines += [f"| {j['judge']} | {j['wrong']} | {j['wrong_wins']} | {j['wrong_pick_longer']} | {fmt(j['wrong_pick_longer_share'])} | "
              f"{fmt(j['wins_pick_longer_share'])} |" for j in v["judges"]]
    return "\n".join(lines) + "\n"


def figure(result: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = [(f"{label}", b["both_wrong"]["same_minus_cross"]) for parts in result["difficulty"]["by_stratum"].values()
            for label, b in parts.items() if b["both_wrong"]["same_minus_cross"]["estimate"] is not None]
    fig, ax = plt.subplots(figsize=(7, 0.32 * len(rows) + 1.2))
    for y, (label, s) in enumerate(rows):
        ax.errorbar(s["estimate"], y, xerr=[[s["estimate"] - s["ci"][0]], [s["ci"][1] - s["estimate"]]], fmt="o",
                    color="black", capsize=2, markersize=4)
    threshold = result["hypotheses"]["threshold"]
    for x in (-threshold, 0, threshold):
        ax.axvline(x, color="grey", linestyle=":" if x else "-", linewidth=0.8)
    ax.set_yticks(range(len(rows)), [r[0].split(" (")[0] for r in rows], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Same-family minus cross-family both-wrong rate, 95% CI")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
