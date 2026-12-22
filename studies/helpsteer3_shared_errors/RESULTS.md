# Results: do AI judges repeat each other's mistakes on harder, newer answer pairs?

I pushed [PLAN.md](PLAN.md) in commit 6e48286, before any model call. Every number here is in [results/results.md](results/results.md) or [results/results.json](results/results.json), except the call counts, reply lengths and order changes. One command regenerates both files from committed files:

```
sh studies/helpsteer3_shared_errors/regenerate.sh
```

## Short answer

Yes. On 400 HelpSteer3 pairs, 12 judges were worth 1.57 independent judges [1.47, 1.69]. With two judges per family, two judges from the same family were both wrong on 0.61 [0.55, 0.67] of the pairs where either was wrong, against 0.53 [0.47, 0.59] for two judges from different families. Mixing families helps a little, and most mistakes are still shared.

Half of these pairs are ones where the human raters had a slight preference, so some of the shared "mistakes" may be wrong human labels. The clear pairs should have less of that problem, and they give a similar picture.

## What ran

12 judges read 200 clear and 200 close pairs in both answer orders. Clear means 3 raters preferred the same answer and all scored it "better" or "much better". Close means 3 raters preferred the same answer and at least one scored it "slightly better".

The run made 9,602 calls: 9,600 planned, plus 2 replies from claude-opus-5-5 that had no verdict and were asked again. No call failed. Every judge has a verdict on every pair, so none was left out.

Intervals are 95% intervals from 10,000 bootstrap draws that resample conversations.

## Accuracy

| Judge | Clear | Close |
|---|---|---|
| gemini-4-neon | 0.91 [0.86, 0.94] | 0.68 [0.61, 0.74] |
| claude-opus-5 | 0.90 [0.85, 0.94] | 0.66 [0.59, 0.72] |
| claude-opus-5-5 | 0.89 [0.84, 0.93] | 0.67 [0.60, 0.73] |
| claude-opus-4-8 | 0.88 [0.83, 0.92] | 0.67 [0.60, 0.73] |
| gpt-5.6-sol | 0.88 [0.83, 0.92] | 0.61 [0.55, 0.68] |
| gemini-3.1-pro-preview | 0.84 [0.79, 0.89] | 0.63 [0.56, 0.70] |
| claude-opus-4-7 | 0.82 [0.77, 0.88] | 0.61 [0.54, 0.68] |
| gpt-6.1-sol | 0.85 [0.80, 0.90] | 0.58 [0.52, 0.65] |
| gpt-6-astra | 0.85 [0.80, 0.90] | 0.57 [0.51, 0.64] |
| gpt-6-luna | 0.81 [0.76, 0.87] | 0.61 [0.54, 0.68] |
| gpt-5-mini | 0.79 [0.73, 0.84] | 0.57 [0.50, 0.64] |
| claude-sonnet-4-6 | 0.75 [0.69, 0.81] | 0.47 [0.40, 0.54] |
| Majority vote of 12 | 0.91 [0.87, 0.94] | 0.67 [0.60, 0.73] |
| Majority vote of the balanced 6 | 0.90 [0.86, 0.94] | 0.66 [0.59, 0.72] |

The majority vote of 12 judges did no better than the best single judge: 0.79 against 0.79 over all 400 pairs.

A tie is always wrong here, because the raters never tied. claude-sonnet-4-6 lost the most this way: 113 of its 156 wrong verdicts are ties. It changed its verdict with the answer order on 96 pairs, and the rule turns that into a tie. It was the most accurate Claude judge on MT-bench, so the rule in the plan put it in the balanced panel.

## Shared mistakes, two judges per family

3 same-family and 12 cross-family pairs of judges.

| Measure | Clear | Close | Together |
|---|---|---|---|
| Both wrong, same family | 0.53 [0.41, 0.65] | 0.65 [0.58, 0.71] | 0.61 [0.55, 0.67] |
| Both wrong, cross family | 0.47 [0.35, 0.58] | 0.56 [0.49, 0.62] | 0.53 [0.47, 0.59] |
| Same minus cross | 0.07 [-0.02, 0.16] | 0.09 [0.04, 0.14] | 0.08 [0.04, 0.13] |
| Same wrong label, same family | 0.83 [0.71, 0.93] | 0.72 [0.65, 0.78] | 0.74 [0.68, 0.80] |
| Same wrong label, cross family | 0.84 [0.74, 0.92] | 0.69 [0.63, 0.75] | 0.73 [0.67, 0.78] |
| Effective number of judges, out of 6 | 1.49 [1.34, 1.73] | 1.57 [1.45, 1.72] | 1.48 [1.39, 1.59] |

"Both wrong" is the share of items where both judges are wrong among items where either is. "Same wrong label" is the share of those shared mistakes where the two judges gave the same wrong verdict.

On the clear pairs alone, the interval for the family gap includes zero. Judges make few mistakes there, so the estimate is less precise.

## Shared mistakes, all 12 judges

21 same-family and 45 cross-family pairs of judges.

| Measure | Clear | Close | Together |
|---|---|---|---|
| Both wrong, same family | 0.51 [0.41, 0.60] | 0.65 [0.59, 0.70] | 0.60 [0.55, 0.65] |
| Both wrong, cross family | 0.45 [0.34, 0.55] | 0.56 [0.49, 0.62] | 0.52 [0.47, 0.58] |
| Same minus cross | 0.06 [0.01, 0.10] | 0.09 [0.06, 0.13] | 0.08 [0.05, 0.11] |
| Same wrong label, same family | 0.81 [0.73, 0.88] | 0.73 [0.68, 0.78] | 0.75 [0.71, 0.79] |
| Same wrong label, cross family | 0.81 [0.72, 0.88] | 0.71 [0.65, 0.76] | 0.73 [0.68, 0.78] |
| Effective number of judges, out of 12 | 1.62 [1.44, 1.92] | 1.64 [1.51, 1.80] | 1.57 [1.47, 1.69] |

## The items that every judge missed

All 12 judges were wrong on 10 of the 200 clear pairs and 27 of the 200 close pairs.

| Pairs | Items | Mean strength of the raters' scores, 1 to 3 | Overall "slightly better" | "Better" | "Much better" |
|---|---|---|---|---|---|
| Clear, missed by all | 10 | 2.37 | 0 | 6 | 4 |
| Clear, the rest | 190 | 2.51 | 0 | 93 | 97 |
| Close, missed by all | 27 | 1.33 | 19 | 8 | 0 |
| Close, the rest | 173 | 1.46 | 99 | 74 | 0 |

On 19 of the 27 close pairs that every judge missed, the overall human preference was only "slightly better". When 12 judges agree against such a label, the label may be the mistake. If it is, every good judge looks wrong at once, and the both-wrong rate goes up. That may be part of why the both-wrong rates are higher on close pairs, and I cannot separate the two causes with this data. The close pairs therefore do not prove that judges share flaws.

The 10 clear pairs are stronger evidence, because three raters all said "better" or "much better" and every judge disagreed. Ten items is a small number, and raters can be wrong together too.

## Compared with MT-bench

On MT-bench, 13 judges were worth 1.61 independent judges [1.48, 1.78], with both-wrong rates of 0.52 in the same family and 0.47 across families. The clear HelpSteer3 pairs look much the same. The close pairs are harder, with lower accuracy for every judge, and the effective number of judges stays below 2 there as well. The family gap is in the same direction, and its interval here reaches higher than on MT-bench. This compares two studies side by side. The items, the human raters and the set of judges differ, so I did not pool them or test the difference.

## Limits

- The human label is less certain on close pairs, as described above.
- HelpSteer3 has been public since 2025 and may be in the judges' training data. It is newer than MT-bench, not free of contamination.
- Only pairs where 3 raters agreed on the better answer are included. Pairs with split raters are left out.
- The combined numbers mix clear and close pairs half and half, which is my design and not their natural share.
- The balanced panel has only 3 same-family pairs, one per family. The bootstrap resamples conversations, not judges, so the intervals say nothing about other models.
- claude-opus-4-7 and claude-sonnet-4-6 usually replied with the verdict marker alone (629 and 667 of their 800 replies), as they did on MT-bench.
- Human labels never tie, so the rule that turns an order change into a tie always counts as a mistake here. On MT-bench some ties were correct.

## Changes from the plan

- The committed judgments hold every verdict and the reply length, without the reply text. The plan did not say this. A few HelpSteer3 prompts have sexual content, and the judges' replies quote them, so I keep the replies out of the public repository. The verdicts exported from the full replies and from the committed files are identical.
- Nothing else changed.

## Source

Wang et al., "HelpSteer3-Preference: Open Human-Annotated Preference Data across Diverse Tasks and Languages", 2025, [arXiv:2505.11475](https://arxiv.org/abs/2505.11475). Dataset: [nvidia/HelpSteer3](https://huggingface.co/datasets/nvidia/HelpSteer3), CC-BY-4.0. `sample.jsonl` and `input/truth.csv` contain labels derived from it.
