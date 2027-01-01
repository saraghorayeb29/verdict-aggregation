"""Do judges share mistakes? The pre-registered measures of studies/open_ended_shared_errors/PLAN.md.

Input is votes.csv (item, judge, label) and truth.csv (item, label, group) as written by `mtbench export`.
Every measure is a function of per-item weights, so the point estimate (all weights 1) and each bootstrap
replicate (weights = how often an item is drawn) go through the same code.
"""
import json
import warnings
from itertools import combinations
from pathlib import Path

import numpy as np

from verdict_aggregation import panel

FAMILIES = (
    ("gpt-", "OpenAI"),
    ("claude-", "Anthropic"),
    ("gemini-", "Google"),
    ("llama-", "Meta"),
    ("deepseek-", "DeepSeek"),
    ("qwen-", "Alibaba"),
    ("mistral-", "Mistral"),
    ("command-", "Cohere"),
)


def family(judge: str) -> str:
    """Model family from the judge name prefix."""
    for prefix, name in FAMILIES:
        if judge.startswith(prefix):
            return name
    raise ValueError(f"no family for judge {judge!r}")


def kish(mean_phi, n_judges: int):
    """Kish effective number of judges, n / (1 + (n - 1) * mean pairwise phi) (Kohli 2026, section 3.3, eq. 1)."""
    return n_judges / (1 + (n_judges - 1) * np.asarray(mean_phi, dtype=float))


def eigenvalue_neff(phi: np.ndarray) -> float | None:
    """n / largest eigenvalue of the phi matrix (Kohli 2026, section 3.3); None when some phi is undefined."""
    matrix = phi.copy()
    np.fill_diagonal(matrix, 1.0)
    if np.isnan(matrix).any():
        return None
    return float(len(matrix) / np.linalg.eigvalsh(matrix).max())


def measures(votes: np.ndarray, truth: np.ndarray, weights: np.ndarray) -> dict[str, np.ndarray]:
    """Per replicate (rows of weights): accuracy per judge, and per judge pair the both-wrong rate among items where
    either is wrong, the same-wrong-label rate among items where both are wrong, and the phi correlation of the two
    binary error vectors. Undefined values (zero denominators) are nan."""
    weights = np.atleast_2d(weights).astype(float)
    error = (votes != truth[:, None]).astype(float)
    total = weights.sum(axis=1)
    wrong = weights @ error
    both = np.einsum("rn,na,nb->rab", weights, error, error)
    same_label = (votes[:, :, None] == votes[:, None, :]) * error[:, :, None] * error[:, None, :]
    same = np.einsum("rn,nab->rab", weights, same_label)
    either = wrong[:, :, None] + wrong[:, None, :] - both
    rate = wrong / total[:, None]
    variance = rate * (1 - rate)
    with np.errstate(divide="ignore", invalid="ignore"):
        both_rate = np.where(either > 0, both / either, np.nan)
        same_rate = np.where(both > 0, same / both, np.nan)
        cov = both / total[:, None, None] - rate[:, :, None] * rate[:, None, :]
        denom = np.sqrt(variance[:, :, None] * variance[:, None, :])
        phi = np.where(denom > 0, cov / denom, np.nan)
    return {"accuracy": 1 - rate, "both_wrong": both_rate, "same_wrong_label": same_rate, "phi": phi}


def pair_means(values: np.ndarray, pairs: list[tuple[int, int]]) -> np.ndarray:
    """Mean over the listed pairs per replicate, ignoring undefined pairs."""
    stacked = np.stack([values[:, a, b] for a, b in pairs], axis=1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(stacked, axis=1)


def summarise(values: np.ndarray) -> dict:
    """Point estimate is values[0]; the interval is the 2.5 and 97.5 percentiles of the remaining replicates."""
    boot = values[1:]
    defined = boot[~np.isnan(boot)]
    point = None if np.isnan(values[0]) else float(values[0])
    ci = [float(np.percentile(defined, 2.5)), float(np.percentile(defined, 97.5))] if len(defined) else [None, None]
    return {"estimate": point, "ci": ci, "replicates_undefined": int(len(boot) - len(defined))}


def decide(ci: list[float], threshold: float) -> dict:
    """Pre-registered rule: scale up when the 95% interval of the same-minus-cross gap in the both-wrong rate holds
    both a value smaller than the threshold in size and a value at least that large, so the pilot cannot say
    whether the family gap is practically relevant."""
    low, high = ci
    within = -threshold < low and high < threshold
    beyond = low >= threshold or high <= -threshold
    if within:
        verdict = f"the whole interval lies within +/-{threshold:.2f}: no practically relevant family gap; do not scale up"
    elif beyond:
        verdict = f"the whole interval lies beyond {threshold:.2f} in size: a practically relevant family gap; do not scale up"
    else:
        verdict = f"the interval crosses +/-{threshold:.2f}: the pilot cannot tell; scale up to all consensus items"
    return {"threshold": threshold, "ci": ci, "scale_up": not (within or beyond), "verdict": verdict}


def analyse(votes_path: Path, truth_path: Path, replicates: int = 10000, seed: int = 20261222,
            threshold: float = 0.10) -> dict:
    return analyse_verdicts(panel.read_csvs(votes_path, truth_path), replicates, seed, threshold)


def analyse_verdicts(full: panel.Verdicts, replicates: int = 10000, seed: int = 20261222, threshold: float = 0.10) -> dict:
    coverage = {j: int((full.votes[:, k] >= 0).sum()) for k, j in enumerate(full.judges)}
    data, dropped = panel.complete_items(full)
    n_items, n_judges = len(data.items), len(data.judges)
    families = [family(j) for j in data.judges]
    pairs = list(combinations(range(n_judges), 2))
    same_pairs = [(a, b) for a, b in pairs if families[a] == families[b]]
    cross_pairs = [(a, b) for a, b in pairs if families[a] != families[b]]

    ones = np.ones((1, n_items))
    group_weights = np.vstack([ones, panel.bootstrap_draws(data.groups, replicates, seed)])
    item_weights = np.vstack([ones, panel.bootstrap_draws(np.arange(n_items), replicates, seed + 1)])
    by_group = measures(data.votes, data.truth, group_weights)
    by_item = measures(data.votes, data.truth, item_weights)

    def family_contrast(name: str) -> dict:
        same, cross = pair_means(by_group[name], same_pairs), pair_means(by_group[name], cross_pairs)
        return {"same_family": summarise(same), "cross_family": summarise(cross), "same_minus_cross": summarise(same - cross)}

    mean_phi_group = pair_means(by_group["phi"], pairs)
    phi_same, phi_cross = pair_means(by_group["phi"], same_pairs), pair_means(by_group["phi"], cross_pairs)
    point_phi = by_group["phi"][0]
    accuracy = by_group["accuracy"]
    best_per_family = {}
    for k, name in enumerate(data.judges):
        current = best_per_family.get(families[k])
        if current is None or accuracy[0, k] > accuracy[0, current]:
            best_per_family[families[k]] = k
    one_per_family = sorted(best_per_family.values())
    sub_pairs = list(combinations(one_per_family, 2))

    majority = panel.panel_correct(data, tuple(range(n_judges)), "MV")
    error = data.votes != data.truth[:, None]
    both_contrast = family_contrast("both_wrong")
    result = {
        "items": n_items, "groups": int(data.groups.max() + 1), "items_dropped_incomplete": dropped,
        "items_in_truth": len(full.items), "coverage": coverage, "replicates": replicates, "seed": seed,
        "judges": [{"judge": j, "family": families[k], "accuracy": summarise(accuracy[:, k])} for k, j in enumerate(data.judges)],
        "pairs": [{"judges": [data.judges[a], data.judges[b]], "same_family": families[a] == families[b],
                   "both_wrong_items": int((error[:, a] & error[:, b]).sum()),
                   "either_wrong_items": int((error[:, a] | error[:, b]).sum()),
                   "both_wrong": summarise(by_group["both_wrong"][:, a, b]),
                   "same_wrong_label": summarise(by_group["same_wrong_label"][:, a, b]),
                   "phi": summarise(by_group["phi"][:, a, b])} for a, b in pairs],
        "family_pairs": {"same": len(same_pairs), "cross": len(cross_pairs)},
        "both_wrong": both_contrast,
        "same_wrong_label": family_contrast("same_wrong_label"),
        "phi": {"all_pairs": summarise(mean_phi_group), **family_contrast("phi"),
                "pairs_undefined": int(sum(np.isnan(point_phi[a, b]) for a, b in pairs))},
        "effective_judges": {
            "n_judges": n_judges,
            "kish_item_bootstrap": summarise(kish(pair_means(by_item["phi"], pairs), n_judges)),
            "kish_group_bootstrap": summarise(kish(mean_phi_group, n_judges)),
            "eigenvalue": eigenvalue_neff(point_phi),
            "kish_if_all_pairs_like_same_family": summarise(kish(phi_same, n_judges)),
            "kish_if_all_pairs_like_cross_family": summarise(kish(phi_cross, n_judges)),
            "cross_minus_same_family_kish": summarise(kish(phi_cross, n_judges) - kish(phi_same, n_judges)),
            "one_per_family": {"judges": [data.judges[k] for k in one_per_family],
                               "kish": summarise(kish(pair_means(by_group["phi"], sub_pairs), len(one_per_family)))},
        },
        "descriptive": {"all_judges_wrong": int(error.all(axis=1).sum()), "all_judges_right": int((~error).all(axis=1).sum()),
                        "majority_vote_accuracy": float(majority.mean()),
                        "best_single_judge": data.judges[int(np.argmax(accuracy[0]))],
                        "best_single_accuracy": float(accuracy[0].max())},
        "decision": decide(both_contrast["same_minus_cross"]["ci"], threshold),
    }
    return result


def calls_summary(judges_dir: Path) -> list[dict]:
    """Per judge folder: recorded calls, calls with an error, replies without a verdict marker, the median reply length
    in characters, and the share of items whose verdict changed with the answer order (judged a tie by the rule)."""
    from verdict_aggregation.mtbench import judge

    rows = []
    for folder in sorted(p for p in judges_dir.iterdir() if (p / "judgments.jsonl").exists()):
        records = [json.loads(line) for line in (folder / "judgments.jsonl").read_text().splitlines() if line.strip()]
        latest = judge.read_judgments(folder / "judgments.jsonl")
        wide = latest.pivot(index="item_id", columns="order", values="verdict")
        flipped = [judge.combine(r.get("original"), r.get("swapped"))[1] for r in wide.to_dict("records")]
        lengths = sorted(len(r.get("response") or "") for r in records if not r.get("error"))
        rows.append({"judge": folder.name, "calls": len(records), "errors": sum(1 for r in records if r.get("error")),
                     "no_verdict_marker": sum(1 for r in records if not r.get("error") and not r.get("verdict")),
                     "median_reply_chars": lengths[len(lengths) // 2] if lengths else None,
                     "order_dependent_items": int(sum(flipped)), "items": len(wide)})
    return rows


def fmt(summary: dict, scale: float = 1.0, digits: int = 2) -> str:
    if summary["estimate"] is None:
        return "undefined"
    low, high = summary["ci"]
    return f"{summary['estimate'] * scale:.{digits}f} [{low * scale:.{digits}f}, {high * scale:.{digits}f}]"


def markdown(result: dict) -> str:
    neff = result["effective_judges"]
    eigen = "undefined" if neff["eigenvalue"] is None else f"{neff['eigenvalue']:.2f}"
    contrast_rows = []
    for key, label in (("both_wrong", "Both wrong, among items where either is wrong"),
                       ("same_wrong_label", "Same wrong label, among items where both are wrong"),
                       ("phi", "Phi correlation of error vectors")):
        block = result[key]
        contrast_rows.append(f"| {label} | {fmt(block['same_family'])} | {fmt(block['cross_family'])} | "
                             f"{fmt(block['same_minus_cross'])} |")
    judges = sorted(result["judges"], key=lambda j: -j["accuracy"]["estimate"])
    pairs = sorted(result["pairs"], key=lambda p: (not p["same_family"], p["judges"]))
    lines = [
        "# Shared mistakes among LLM judges on MT-bench consensus items", "",
        f"{result['items']} items in {result['groups']} question groups, {len(result['judges'])} judges. "
        f"{result['items_dropped_incomplete']} of {result['items_in_truth']} sampled items were left out because some judge "
        f"had no verdict. Intervals are 95% percentile intervals over {result['replicates']} bootstrap draws "
        f"(seed {result['seed']}) that resample question groups, except where marked.", "",
        "## Accuracy against the expert consensus", "",
        "| Judge | Family | Items | Accuracy [95% CI] |", "|---|---|---|---|",
        *[f"| {j['judge']} | {j['family']} | {result['coverage'][j['judge']]} | {fmt(j['accuracy'])} |" for j in judges], "",
        f"Majority vote of all judges: {result['descriptive']['majority_vote_accuracy']:.2f} "
        f"(a tied vote counts as a fraction). Best single judge: {result['descriptive']['best_single_judge']} "
        f"{result['descriptive']['best_single_accuracy']:.2f}. All judges wrong on {result['descriptive']['all_judges_wrong']} "
        f"items, all right on {result['descriptive']['all_judges_right']}.", "",
        "## Same-family against cross-family pairs", "",
        f"Means over {result['family_pairs']['same']} same-family and {result['family_pairs']['cross']} cross-family pairs; "
        "a pair whose rate is undefined in a draw is left out of that draw's mean.", "",
        "| Measure | Same family | Cross family | Same minus cross |", "|---|---|---|---|", *contrast_rows, "",
        "## Effective number of judges", "",
        "Kish formula on the mean pairwise phi of binary error vectors, as in Kohli (2026), section 3.3. "
        f"{result['phi']['pairs_undefined']} pairs have an undefined phi (a judge with no errors or no correct answers) "
        "and are left out of the mean.", "",
        "| Quantity | Value [95% CI] |", "|---|---|",
        f"| Judges | {neff['n_judges']} |",
        f"| Mean pairwise phi | {fmt(result['phi']['all_pairs'])} |",
        f"| N_eff, Kish, item bootstrap as in Kohli (2026) | {fmt(neff['kish_item_bootstrap'])} |",
        f"| N_eff, Kish, question-group bootstrap | {fmt(neff['kish_group_bootstrap'])} |",
        f"| N_eff, eigenvalue (point estimate only, as in Kohli) | {eigen} |",
        f"| N_eff if every pair were as correlated as same-family pairs | {fmt(neff['kish_if_all_pairs_like_same_family'])} |",
        f"| N_eff if every pair were as correlated as cross-family pairs | {fmt(neff['kish_if_all_pairs_like_cross_family'])} |",
        f"| Difference, cross minus same | {fmt(neff['cross_minus_same_family_kish'])} |",
        f"| N_eff, best judge of each family ({', '.join(neff['one_per_family']['judges'])}) | {fmt(neff['one_per_family']['kish'])} |", "",
        "## Decision rule", "",
        f"Same-minus-cross gap in the both-wrong rate: {fmt(result['both_wrong']['same_minus_cross'])}. "
        f"Rule: {result['decision']['verdict']}.", "",
        *([ "## Calls", "",
            "| Judge | Calls | Errors | No verdict marker | Median reply, characters | Items whose verdict changed with the order |",
            "|---|---|---|---|---|---|",
            *[f"| {c['judge']} | {c['calls']} | {c['errors']} | {c['no_verdict_marker']} | {c['median_reply_chars']} | "
              f"{c['order_dependent_items']} of {c['items']} |" for c in result["calls"]], ""] if result.get("calls") else []),
        "## Every pair", "",
        "| Judges | Same family | Either wrong | Both wrong | Both-wrong rate | Same wrong label | Phi |", "|---|---|---|---|---|---|---|",
        *[f"| {' + '.join(p['judges'])} | {'yes' if p['same_family'] else 'no'} | {p['either_wrong_items']} | "
          f"{p['both_wrong_items']} | {fmt(p['both_wrong'])} | {fmt(p['same_wrong_label'])} | {fmt(p['phi'])} |" for p in pairs],
    ]
    return "\n".join(lines) + "\n"


def figure(result: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    for ax, key, title in ((axes[0], "both_wrong", "Both wrong, among items\nwhere either is wrong"),
                           (axes[1], "phi", "Phi correlation of errors")):
        for x, same in ((0, True), (1, False)):
            values = [p[key]["estimate"] for p in result["pairs"] if p["same_family"] == same and p[key]["estimate"] is not None]
            jitter = np.linspace(-0.15, 0.15, len(values)) if len(values) > 1 else [0]
            ax.scatter(x + np.asarray(jitter), values, s=14, alpha=0.6, color="tab:blue" if same else "tab:orange")
            ax.hlines(np.mean(values), x - 0.25, x + 0.25, color="black")
        ax.set_xticks([0, 1], ["same family", "cross family"])
        ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def rounded(value, digits: int = 6):
    """Floats rounded to 6 decimals, so results.json is the same across platforms whose linear algebra differs in the last bits."""
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v, digits) for v in value]
    return value


def write(result: dict, out: Path) -> str:
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(rounded(result), indent=1) + "\n")
    text = markdown(result)
    if result.get("controls"):
        from verdict_aggregation.mtbench import controls

        text += "\n" + controls.markdown(result["controls"])
        controls.figure(result["controls"], out / "strata.png")
    (out / "results.md").write_text(text)
    figure(result, out / "pairs.png")
    return text
