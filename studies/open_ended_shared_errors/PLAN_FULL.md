# Pre-registration addendum: the full run on all 446 consensus items

Written and committed before any model call of the full run. It extends [PLAN.md](PLAN.md), the plan of the 50-item pilot; everything in PLAN.md that this addendum does not change still holds. Every later departure from this addendum is listed in RESULTS_FULL.md as a deviation.

The pilot's pre-registered decision rule gave "scale up": the 95% interval of the same-family minus cross-family gap in the both-wrong rate, 0.06 [-0.05, 0.17], crosses the practical threshold of 0.10 ([RESULTS.md](RESULTS.md)). This addendum was written after the pilot results were known. The new checks below were tried on the pilot data only to test the code.

## Questions

Primary: do LLM judges from different model families share fewer mistakes than judges from the same family, on open-ended MT-bench answers where human experts agree?

Secondary: is open-ended judging any less correlated than the fixed-form tasks in Kohli (2026, arXiv:2605.29800), where 9 judges gave a Kish N_eff of 1.94 to 2.48?

## Hypotheses

H1. Open-ended judging is no less correlated than fixed-form judging: the Kish N_eff of the 13 judges is not above Kohli's upper value, 2.48. Test: the N_eff from the mean pairwise phi with its 95% question-group bootstrap interval (PLAN.md, measure 3). H1 is supported when the whole interval is at or below 2.48, rejected when the whole interval is above 2.48, and not settled otherwise. Kohli's judges, number of judges and tasks differ from ours, so this is a comparison with a published range, not a test of a shared parameter.

H2. Cross-family pairs share fewer mistakes than same-family pairs. Test: D, the mean both-wrong rate over the 26 same-family pairs minus the mean over the 52 cross-family pairs, with its 95% question-group bootstrap interval (PLAN.md, measure 4), against the practical threshold 0.10 of the pilot plan:

- whole interval at or above 0.10: H2 supported, with a practically relevant gap;
- whole interval inside (-0.10, 0.10): no practically relevant gap; H2 not supported in practical terms (the report says whether the interval also excludes zero);
- whole interval at or below -0.10: a practically relevant gap in the other direction;
- otherwise: unresolved.

## Sample

All 446 MT-bench items where at least 2 experts voted and all of them gave the same label: 196 first, 192 second, 58 tie; 80 questions; 218 first-turn and 228 second-turn items; 345 items with 2 expert votes and 101 with 3 or more. The file is written by

```
verdict-aggregation mtbench --run studies/open_ended_shared_errors/full sample --consensus 2 --all
```

and committed with this addendum as `full/sample.jsonl` (SHA-256 adac41d8e206d55be961797484ea09b89fb19d3d0d614f5b537b0f3a75e6f343). The `--all` option is new: it takes every consensus item instead of a stratified draw. The 50 pilot items are part of the 446, with identical records.

## Judges and protocol

The same 13 judges as the pilot (PLAN.md): 12 judged in 2026 plus the GPT-4 verdicts released in 2023, which cover all 446 items. The same protocol: FastChat's unchanged pairwise prompts, both answer orders, FastChat's consistency rule, reasoning effort low, 4 parallel workers per judge, the same API routes, the same retry rules (infrastructure failures rerun and never scored; at most 3 resumes for replies without a verdict marker), and no substitution of a judge that cannot complete.

The pilot judgments are reused. Each judge's pilot `judgments.jsonl` is copied into its folder for the full run before the run starts, and `mtbench judge` resumes, so it asks only for the 396 items without a verdict: 396 x 2 orders x 12 judges = 9,504 new calls. The committed `full/judges/<judge>/judgments.jsonl` therefore holds the pilot records followed by the new ones.

## Analysis set and primary measures

Unchanged from PLAN.md: complete cases, accuracy per judge, both-wrong and same-wrong-label rates per pair, mean phi and Kish N_eff (item and question-group bootstrap, eigenvalue check), same against cross family, and the best judge of each family. 10,000 question-group bootstrap draws, seed 20261222. Analysis command:

```
S=studies/open_ended_shared_errors/full
verdict-aggregation mtbench export --panel $S/judges --sample $S/sample.jsonl --out $S/input --with-gpt4
verdict-aggregation mtbench shared-errors --votes $S/input/votes.csv --truth $S/input/truth.csv \
  --judgments $S/judges --sample $S/sample.jsonl --out $S/results
```

The same two commands, with `--exclude studies/open_ended_shared_errors/sample.jsonl` added to `export` and output folders `$S/new_items/input` and `$S/new_items/results`, give the measures on the 396 items that were not in the pilot; this is descriptive.

The `--sample` option adds the checks below (`verdict_aggregation/mtbench/controls.py`, tested on synthetic data in `tests/test_controls.py`). The pilot's decision rule is still printed but has no further use.

## Item difficulty

Concern: consensus items may be clear-cut, so the few mistakes may sit on a handful of hard items that every judge fails, which would inflate the correlation of errors without saying anything about how judges think alike.

Difficulty is defined from the item alone, never from judge outcomes: MT-bench category (8), turn (1 or 2), number of expert votes (2, or 3 or more), and whether the prompt carries a reference answer (math, reasoning and coding).

Primary control: phi computed within strata of category x turn (16 strata, 20 to 37 items each) and pooled over strata. For each pair, the covariance and the two variances of the error indicators are computed around each stratum's own error rates and summed over strata before forming the correlation. Reported: the mean within-stratum phi over all pairs, same family, cross family and their difference, and the Kish N_eff from it, all with question-group bootstrap intervals. The both-wrong rate cannot be adjusted this way (it has no chance correction), so the within-stratum phi gap is the difficulty-adjusted counterpart of D. It is classified with the same threshold 0.10 and the same four outcomes as H2, and the within-stratum N_eff is compared with 2.48 as in H1. H1 and H2 are decided by the unadjusted measures above, which match Kohli's method and the pilot; the adjusted ones say whether the conclusion survives the difficulty control.

Secondary control, conditioning on the item itself: among all pairs of judges wrong on the same item (summed over items), the share that are same-family pairs, against its distribution when errors are reshuffled among judges with each item's number of erring judges and each judge's number of errors held fixed (curveball algorithm, 2,000 draws, seed 20261222). A share above the null range means same-family judges err together beyond what item difficulty and judge accuracy explain. One-sided p-value reported.

Also reported per stratum (turn, expert votes, reference prompt, category): items, errors per judge, the both-wrong rate same and cross family and their difference, the phi difference, and N_eff, each with question-group bootstrap intervals within the stratum's items. Category strata are small (41 to 64 items); they are descriptive.

## Answer order and answer length as causes of shared mistakes

Answer order, per judge with recorded calls (not the GPT-4 2023 verdicts, whose single-order calls are not in the committed files): the rate of items whose verdict changed with the answer order, with interval; on those items, how often the judge picked the first-shown or the second-shown answer in both orders; and the share of its wrong verdicts that are ties produced by such a change.

Answer length: the answer to the judged turn (turn 1: the first answer; turn 2: the second answer) in characters. Per judge: the share of its wrong verdicts that pick the longer answer (a wrong tie counts as not picking it), with interval; and, as a reference, the share of its win verdicts that pick the longer answer. Over all judges: the share of wrong verdicts that pick the longer answer, and the share of consensus winners that are the longer answer.

## Family mix

N_eff of each single-family panel (OpenAI 6, Anthropic 5, Google 2), and the Kish N_eff of a 3-judge panel at the same-family mean phi against a 3-judge panel at the cross-family mean phi.

## Reproducibility

All judgments, `votes.csv`, `truth.csv`, the sample and the results are committed under `studies/open_ended_shared_errors/full/`. A CI step reruns the analysis command and fails if any committed result differs. No endpoint, key, host name or driver script is committed.

## Threats to validity

Those of PLAN.md hold. In addition: the full run includes the 50 pilot items whose results motivated the hypotheses, so H2 is not tested on fresh data alone (the report also gives the results on the 396 new items as a descriptive check). The answer length is a crude measure of verbosity, and the consensus winner is usually the longer answer, so a preference for length and a correct verdict often coincide.
