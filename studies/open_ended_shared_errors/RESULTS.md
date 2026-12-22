# Results: do LLM judges share mistakes on open-ended answers? (50-item pilot)

Plan: [PLAN.md](PLAN.md), committed and pushed in bb17174 before any model call. Every number below is in [results/results.md](results/results.md) and [results/results.json](results/results.json), which this command regenerates from the committed files:

```
verdict-aggregation mtbench export --panel studies/open_ended_shared_errors/judges \
  --sample studies/open_ended_shared_errors/sample.jsonl --out studies/open_ended_shared_errors/input --with-gpt4
verdict-aggregation mtbench shared-errors --votes studies/open_ended_shared_errors/input/votes.csv \
  --truth studies/open_ended_shared_errors/input/truth.csv --judgments studies/open_ended_shared_errors/judges \
  --out studies/open_ended_shared_errors/results
```

The export step needs the pinned MT-bench files (`verdict-aggregation mtbench fetch`) for the GPT-4 verdicts; the second step needs only committed files.

## The question

Kohli (2026) measured 9 frontier judges as worth about 2 independent votes on NLI classification, and Kim et al. (2025) found that models agree on wrong answers on multiple-choice leaderboards. Does the same happen when judges compare two free-text answers, as in MT-bench?

## What was run

50 MT-bench items where at least 2 expert humans voted and all of them agreed (6 or 7 per category, 40 questions; 26 second, 17 first, 7 tie). 12 judges each saw every item in both answer orders with FastChat's unchanged pairwise prompt at low reasoning effort, and a win counted only when it held in both orders. The GPT-4 verdicts released with MT-bench in 2023 are the 13th judge. Families: 6 OpenAI judges (including GPT-4), 5 Anthropic, 2 Google, so 26 same-family pairs and 52 cross-family pairs.

All 1,200 calls returned on the first pass: 100 per judge, 0 errors, 0 replies without a verdict marker, so no call was rerun and no item was dropped. Two judges, claude-opus-4-7 and claude-sonnet-4-6, usually replied with the verdict marker alone (median reply 5 characters) instead of an explanation followed by the verdict, which the prompt asks for. Their verdicts are scored like the others.

## Primary measures, as pre-registered

Intervals are 95% and resample the 40 questions (10,000 draws), unless marked.

1. Accuracy against the expert consensus ranges from 0.82 (gpt-4-2023-released and gpt-6-luna) to 0.94 (both Gemini judges). Every interval is wide, for example 0.94 [0.86, 1.00] and 0.82 [0.70, 0.92], and most overlap. Each judge is wrong on 3 to 9 of the 50 items.

2. Shared mistakes between pairs, averaged over pairs:

| Measure | Same family | Cross family | Same minus cross |
|---|---|---|---|
| Both wrong, among items where either is wrong | 0.41 [0.21, 0.58] | 0.35 [0.15, 0.53] | 0.06 [-0.05, 0.17] |
| Same wrong label, among items where both are wrong | 0.93 [0.81, 1.00] | 0.89 [0.57, 1.00] | 0.04 [-0.05, 0.29] |
| Phi correlation of error vectors | 0.51 [0.27, 0.67] | 0.47 [0.25, 0.64] | 0.04 [-0.06, 0.15] |

   Two judges that picked a wrong label at random would agree on about half of their shared errors; the observed rates are near 0.9 in both groups.

3. Effective number of independent judges, Kish formula on the mean pairwise phi of binary error vectors (Kohli 2026, section 3.3, equation 1): 1.92 for 13 judges, with interval [1.47, 3.05] from Kohli's item bootstrap and [1.48, 3.10] from the question bootstrap. The eigenvalue check gives 1.88. The mean pairwise phi is 0.48 [0.27, 0.65]; no pair had an undefined phi.

4. Same against cross family: the gaps in measure 2 are in the table above. If every pair were as correlated as the same-family pairs, the 13 judges would be worth 1.84 [1.44, 3.05] independent judges; if every pair were as correlated as the cross-family pairs, 1.96 [1.49, 3.24]; the difference is 0.12 [-0.27, 0.72]. The secondary measure, a panel of the most accurate judge from each family (claude-opus-5-5, gemini-3.1-pro-preview, gpt-5.6-sol), is worth 1.58 [1.15, 2.45] judges out of 3.

Descriptive: majority vote of all 13 judges scores 0.92, against 0.94 for the best single judge. All 13 judges are right on 29 items and all are wrong on 1.

## Decision rule

The rule looks at the same-minus-cross gap in the both-wrong rate, 0.06 [-0.05, 0.17], against a practically relevant gap of 0.10. The interval crosses 0.10, so the pilot cannot tell whether the family gap matters, and the rule says scale up to all 446 consensus items. That run needs about 10,700 calls and a new approval.

## Deviations from the plan

- After the run I added a table of calls per judge (`--judgments`: calls, errors, replies without a marker, median reply length, items whose verdict changed with the answer order) to the analysis command, with a test. It is descriptive and was not in the plan. The code for the pre-registered measures is unchanged since the plan commit, except that `results.json` now rounds floats to 6 decimals, because CI computed the eigenvalue with a different last digit; no reported number changed.
- No other deviation: the sample, judges, protocol, analysis set, measures and decision rule are as written.

## What the pilot shows and does not show

On these 50 items, the 13 judges behave much like the NLI panel in Kohli (2026): about 2 effective judges, and judges that are wrong together usually give the same wrong label. Cross-family pairs share mistakes almost as much as same-family pairs; the point estimate of the gap is 0.06 in the both-wrong rate and 0.04 in phi, close to the 0.047 phi gap Kohli reports.

The pilot is too small to settle the question. Each judge makes only 3 to 9 errors, so every pairwise rate rests on a handful of items, and the effective-judges interval runs from about 1.5 to 3.1. The interval for the family gap includes both zero and a gap large enough to matter. The two Gemini judges make the same 3 errors, which is one pair out of 26 same-family pairs and says little on its own.

Consensus items are the ones experts agree on, so they are easier than MT-bench as a whole (all judges are right on 29 of 50), and errors on contested items may be shared differently. The answers come from 2023 chatbots, the data have been public since 2023 and may be in the judges' training data, and GPT and Claude judges are judging older GPT and Claude answers, so a family preference could show up as a shared error. These results describe these 13 judges on this sample, not LLM judges in general.
