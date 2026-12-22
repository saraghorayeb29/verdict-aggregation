# Results: do LLM judges share mistakes on open-ended answers? (full run, 446 items)

Plans: [PLAN.md](PLAN.md) (pilot, commit bb17174) and [PLAN_FULL.md](PLAN_FULL.md) (this run, commit d2ee586), both pushed before any model call of the run they describe. The pilot results are in [RESULTS.md](RESULTS.md). Every number below is in [full/results/results.md](full/results/results.md) and [full/results/results.json](full/results/results.json), or for the 396 new items in [full/new_items/results/](full/new_items/results/results.md). One command regenerates all of them and the figures from committed files:

```
verdict-aggregation mtbench fetch   # pinned MT-bench files, needed for the GPT-4 2023 verdicts
sh studies/open_ended_shared_errors/full/regenerate.sh
```

CI runs the same script and fails if any committed result changes.

## The question

When LLM judges compare two free-text answers, do judges from different model families share fewer mistakes than judges from the same family? And is this open-ended judging any less correlated than the fixed-form tasks (NLI classification, RewardBench) on which Kohli (2026, arXiv:2605.29800) found 9 frontier judges worth 1.94 to 2.48 independent votes?

## Hypotheses, as pre-registered in PLAN_FULL.md

- H1: open-ended judging is no less correlated than fixed-form judging. The Kish N_eff of the 13 judges is not above Kohli's upper value, 2.48. Supported when the whole 95% interval is at or below 2.48.
- H2: cross-family pairs share fewer mistakes than same-family pairs. Measured by D, the mean both-wrong rate of the 26 same-family pairs minus that of the 52 cross-family pairs, against a practical threshold of 0.10. Supported when the whole 95% interval of D is at or above 0.10; no practically relevant gap when the whole interval lies between -0.10 and 0.10.

## What ran

All 446 MT-bench items on which at least 2 expert humans voted and all of them agreed (196 first, 192 second, 58 tie; 80 questions; 218 first-turn and 228 second-turn items). The 13 judges and the protocol are those of the pilot: five GPT, five Claude and two Gemini models judged in 2026, plus the GPT-4 verdicts released with MT-bench in 2023; FastChat's unchanged pairwise prompt; every item judged in both answer orders, with a win counted only when it held in both orders; reasoning effort low.

The pilot's 1,200 calls on 50 of the 446 items were reused, and the 12 live judges were asked about the other 396 items. That took 9,506 new calls: 792 per judge, plus 2 for gpt-6-luna, whose first pass returned 2 replies without a verdict marker; both were asked again on the next resume, as the protocol says, and both then returned a verdict. No call failed with an HTTP error, timeout or rate limit, so nothing was rerun for infrastructure reasons, and every judge has a verdict on all 446 items. The run took 34 minutes. Two judges, claude-opus-4-7 and claude-sonnet-4-6, again usually replied with the verdict marker alone (median reply 5 characters).

All intervals are 95% percentile intervals from 10,000 bootstrap draws that resample the 80 questions, unless marked.

## Accuracy against the expert consensus

| Judge | Family | Accuracy [95% CI] |
|---|---|---|
| gemini-4-neon | Google | 0.89 [0.85, 0.92] |
| gemini-3.1-pro-preview | Google | 0.88 [0.84, 0.91] |
| claude-sonnet-4-6 | Anthropic | 0.86 [0.83, 0.89] |
| claude-opus-5 | Anthropic | 0.86 [0.82, 0.89] |
| claude-opus-5-5 | Anthropic | 0.86 [0.82, 0.89] |
| claude-opus-4-7 | Anthropic | 0.85 [0.82, 0.89] |
| claude-opus-4-8 | Anthropic | 0.85 [0.82, 0.89] |
| gpt-5.6-sol | OpenAI | 0.84 [0.80, 0.87] |
| gpt-6.1-sol | OpenAI | 0.83 [0.79, 0.87] |
| gpt-5-mini | OpenAI | 0.83 [0.78, 0.87] |
| gpt-6-astra | OpenAI | 0.83 [0.78, 0.87] |
| gpt-6-luna | OpenAI | 0.82 [0.77, 0.86] |
| gpt-4-2023-released | OpenAI | 0.80 [0.76, 0.85] |

Each judge was wrong on 51 to 87 items. Majority vote of all 13 judges scored 0.88, against 0.89 for the best single judge. All 13 judges were right on 276 items and all were wrong on 13.

## Shared mistakes, same family against cross family

| Measure | Same family | Cross family | Same minus cross |
|---|---|---|---|
| Both wrong, among items where either is wrong | 0.52 [0.46, 0.58] | 0.47 [0.40, 0.54] | 0.05 [0.02, 0.08] |
| Same wrong label, among items where both are wrong | 0.83 [0.78, 0.88] | 0.78 [0.71, 0.84] | 0.05 [0.02, 0.10] |
| Phi correlation of error vectors | 0.61 [0.55, 0.67] | 0.58 [0.51, 0.64] | 0.03 [0.00, 0.07] |

When two judges from different families were both wrong, they gave the same wrong label 78% of the time; two judges picking a wrong label at random would agree 50% of the time.

## Effective number of judges

The 13 judges were worth 1.61 independent judges (Kish formula on the mean pairwise phi, as in Kohli 2026, section 3.3), with interval [1.48, 1.78] from the question bootstrap and [1.49, 1.76] from Kohli's item bootstrap. The eigenvalue check gives 1.60. The mean pairwise phi is 0.59 [0.53, 0.65]; Kohli reports 0.33 to 0.39 on the NLI datasets.

By family mix:

| Panel | N_eff [95% CI] |
|---|---|
| All 13 judges | 1.61 [1.48, 1.78] |
| 13 judges, if every pair were as correlated as same-family pairs | 1.56 [1.44, 1.71] |
| 13 judges, if every pair were as correlated as cross-family pairs | 1.64 [1.49, 1.82] |
| OpenAI only (6 judges) | 1.55 [1.43, 1.71] |
| Anthropic only (5 judges) | 1.38 [1.28, 1.51] |
| Google only (2 judges) | 1.14 [1.08, 1.21] |
| Best judge of each family (claude-sonnet-4-6, gemini-4-neon, gpt-5.6-sol) | 1.42 [1.30, 1.57] |
| 3 judges at the same-family mean phi | 1.35 [1.28, 1.43] |
| 3 judges at the cross-family mean phi | 1.39 [1.31, 1.48] |

The cross-minus-same difference for 13 judges is 0.08 [0.01, 0.17] effective judges.

## Outcomes of the hypotheses

H1 is supported. N_eff is 1.61 [1.48, 1.78], and the whole interval is below Kohli's upper value of 2.48; it is also below his lower value of 1.94. On these items, open-ended pairwise judging is at least as correlated as the fixed-form tasks Kohli studied. The judges, the number of judges and the tasks differ from Kohli's, so this compares our estimate with a published range; it is not a test of one shared quantity.

H2, in its practical form, is not supported. D is 0.05 [0.02, 0.08]. The whole interval lies inside the pre-registered band of -0.10 to 0.10, so there is no practically relevant family gap. The interval excludes zero, so same-family pairs do share somewhat more mistakes than cross-family pairs, by about 5 percentage points in the both-wrong rate.

## Item difficulty

The concern was that consensus items are clear-cut, so the few mistakes might fall on a handful of hard items that every judge fails, which would inflate the correlation without showing that judges think alike. Difficulty was defined from the item alone (category, turn, number of expert votes, whether the prompt carries a reference answer), not from judge outcomes.

Primary control, phi computed within the 16 strata of category x turn and pooled: mean within-stratum phi 0.58 [0.51, 0.65], N_eff 1.63 [1.48, 1.81], same minus cross 0.03 [0.00, 0.06]. These are almost the same as the unadjusted values (0.59, 1.61 and 0.03). Differences in difficulty between categories and turns explain almost none of the shared mistakes; H1 holds within strata, and the family gap in phi again lies inside -0.10 to 0.10 and excludes zero (its lower bound is 0.003).

Within single strata, the both-wrong gap (same minus cross) is 0.03 [-0.01, 0.07] on first-turn items and 0.07 [0.03, 0.11] on second-turn items; 0.05 [0.01, 0.09] on items with 2 expert votes and 0.03 [-0.03, 0.08] on items with 3 or more; 0.07 [0.02, 0.13] with a reference answer (math, reasoning, coding) and 0.03 [-0.01, 0.07] without. N_eff stays between 1.54 and 1.64 in all six of these strata. By category the gap ranges from -0.03 (stem) to 0.12 (reasoning), and every category interval includes values below 0.10; these strata have 41 to 64 items and are descriptive. The figure [full/results/strata.png](full/results/strata.png) shows each stratum.

Secondary control, conditioning on each item: of all pairs of judges wrong on the same item, 0.361 are same-family pairs. If errors were reshuffled among judges while every item keeps its number of erring judges and every judge its number of errors (2,000 curveball draws over the 157 items where some but not all judges are wrong), the share would be 0.356 [0.350, 0.362]; one-sided p = 0.066. Once item and judge error counts are fixed, same-family judges err together only slightly more than chance, and the excess is not significant at the 5% level.

## Answer order and answer length

Answer order. The 12 live judges changed their verdict with the answer order on 2% (gemini-4-neon, 10 of 446 items) to 9% (claude-sonnet-4-6, 42 of 446) of the items. Neither position dominated: on the 277 such cases across judges, the judge picked the first-shown answer in both orders 64 times and the second-shown answer 73 times, and the rest were one win and one tie. Such a change turns the verdict into a tie, which is wrong unless the consensus is a tie. These order-caused ties make up 167 of the 809 wrong verdicts of the 12 live judges (21%). The share is highest for the two judges that usually answered with the marker alone, claude-opus-4-7 (0.42 [0.28, 0.55]) and claude-sonnet-4-6 (0.43 [0.29, 0.56]), and 0.11 to 0.27 for the others.

Answer length (characters in the answer to the judged turn). The consensus winner is the longer answer in 0.75 [0.68, 0.81] of the items that have a winner, and each judge's wins pick the longer answer at about the same rate (0.68 to 0.74), so judges overall do not prefer length more than the experts did. Over all 13 judges, 0.35 [0.24, 0.45] of wrong verdicts pick the longer answer; per judge the share is 0.25 to 0.43, lowest for the two marker-only judges, whose wrong verdicts are more often ties. A breakdown added after the run: among the 309 wrong verdicts that name the other answer than the consensus winner, 0.36 [0.21, 0.52] pick the longer one, against 0.25 if such reversals ignored length (the consensus winner is the shorter answer in 25% of items); among the 320 verdicts that name a winner where the experts agreed on a tie, 0.62 [0.45, 0.79] pick the longer one, against 0.50 for a coin flip. Both point to a mild pull toward the longer answer in the mistakes, but both intervals include the length-blind value.

## The 396 new items alone

As a descriptive check, because the pilot items motivated the hypotheses, the same analysis on the 396 items not in the pilot gives the same picture: N_eff 1.58 [1.45, 1.76]; D 0.05 [0.02, 0.09]; within-stratum phi gap 0.04 [0.00, 0.07].

## Deviations from the plans

- After seeing the results I added to the answer-length section the breakdown of wrong verdicts into reversals of the consensus winner and wins on tie items, with a test. It was not in PLAN_FULL.md and is marked "added after the run" in results.md.
- After seeing the first figure I shortened its stratum labels so that the longest one is not cut off. No number changed.
- `results.md` still prints the pilot's decision rule ("do not scale up"), as PLAN_FULL.md says; it has no role in this run.
- No other deviation: the sample, judges, protocol, analysis set, measures and hypothesis rules are as written.

One exploratory remark, not planned and without an interval: the GPT-4 2023 verdicts were produced with a different model version and sampling setup, and its five same-family pairs have the lowest same-family both-wrong rates (0.27 to 0.42 in the pair table). Leaving out all pairs that include it, the mean of the per-pair both-wrong rates in the pair table is 0.56 for the 21 remaining same-family pairs and 0.48 for the 45 remaining cross-family pairs, a gap of 0.08. With GPT-4 2023 in, as pre-registered, the gap is 0.05.

## What this shows and what it does not

On 446 MT-bench items where experts agree, 13 LLM judges behave like fewer than two independent judges, and they share mistakes more than the NLI panel in Kohli (2026). Mixing model families helps only a little: a cross-family pair is both wrong on 47% of the items where either is wrong, against 52% for a same-family pair, and when both are wrong they usually give the same wrong label. The family gap is real but smaller than the 0.10 that the plan set as practically relevant, and it survives the difficulty control. A panel of the best judge of each family is worth 1.42 judges out of 3. For panel design on this kind of task, picking judges from different families is not enough to obtain independent votes.

The results describe these 13 judges on these items. Consensus items are easier than MT-bench as a whole (all judges are right on 276 of 446), and mistakes on contested items may be shared differently. The answers come from 2023 chatbots, the data and the GPT-4 verdicts have been public since 2023 and may be in the judges' training data, and GPT and Claude judges are judging older GPT and Claude answers. The families are unbalanced (6 OpenAI, 5 Anthropic, 2 Google), so the same-family mean is dominated by OpenAI and Anthropic pairs, and the OpenAI family includes GPT-4 2023, which was produced under a different setup. Answer length is a crude measure of verbosity. The difficulty strata use observable item features; mistakes could still cluster on items that are hard for reasons none of these features capture, which the item-conditioned test addresses only for the family comparison, not for N_eff.
