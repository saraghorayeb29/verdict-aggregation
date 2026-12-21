# Judge calibration report

Judge under calibration: `gpt-6.1-sol`, run through Hermes Agent. Reference: majority vote of expert human labelers on MT-bench.

## 1. Reproduction of the published result

Agreement as defined in Zheng et al. 2023, computed from the released votes and compared with their Table 5.

| Turn | Pair | Setup | Paper | This run | Votes (paper / this run) | Match |
|---|---|---|---|---|---|---|
| 1 | GPT-4 pairwise vs human | S1 | 66% | 66.0% | 1343 / 1343 | yes |
| 1 | GPT-4 pairwise vs human | S2 | 85% | 84.6% | 859 / 859 | yes |
| 1 | human vs human | S1 | 63% | 63.0% | 721 / 721 | yes |
| 1 | human vs human | S2 | 81% | 81.0% | 479 / 479 | yes |
| 2 | GPT-4 pairwise vs human | S1 | 66% | 65.7% | 1325 / 1325 | yes |
| 2 | GPT-4 pairwise vs human | S2 | 85% | 84.6% | 864 / 864 | yes |
| 2 | human vs human | S1 | 67% | 66.6% | 707 / 707 | yes |
| 2 | human vs human | S2 | 82% | 81.9% | 474 / 474 | yes |

## 2. Calibration on the sample

121 of 160 sampled items have a verdict in both answer orders. Intervals are 95% and resample questions.

| category | Sampled | Judged in both orders |
|---|---|---|
| coding | 20 | 20 |
| extraction | 20 | 20 |
| humanities | 20 | 18 |
| math | 20 | 20 |
| reasoning | 20 | 20 |
| roleplay | 20 | 3 |
| stem | 20 | 20 |
| writing | 20 | 0 |

### gpt-6.1-sol

- Items: 121
- Raw agreement: 0.74 [0.66, 0.82]
- Cohen's kappa: 0.58 [0.46, 0.71]
- A judge that always answers the most common human label scores 0.46 raw agreement and 0.00 kappa.

| | judge: first | judge: second | judge: tie |
|---|---|---|---|
| human: first | 47 | 6 | 3 |
| human: second | 7 | 34 | 4 |
| human: tie | 7 | 4 | 9 |

| Class | Precision | Recall |
|---|---|---|
| win | 0.77 (105 judge verdicts) | 0.80 (101 human labels) |
| tie | 0.56 (16 judge verdicts) | 0.45 (20 human labels) |

### GPT-4 pairwise, 2023 release, same items

- Items: 121
- Raw agreement: 0.71 [0.63, 0.79]
- Cohen's kappa: 0.55 [0.43, 0.66]
- A judge that always answers the most common human label scores 0.46 raw agreement and 0.00 kappa.

| | judge: first | judge: second | judge: tie |
|---|---|---|---|
| human: first | 42 | 5 | 9 |
| human: second | 6 | 32 | 7 |
| human: tie | 4 | 4 | 12 |

| Class | Precision | Recall |
|---|---|---|
| win | 0.80 (93 judge verdicts) | 0.73 (101 human labels) |
| tie | 0.43 (28 judge verdicts) | 0.60 (20 human labels) |

## 3. Drift zones

A segment is a drift zone when its whole kappa interval is below the overall kappa.

| category | Items | Raw agreement | Kappa [95% CI] | Drift zone |
|---|---|---|---|---|
| coding | 20 | 0.65 | 0.37 [0.11, 0.63] |  |
| humanities | 18 | 0.67 | 0.44 [0.07, 0.75] |  |
| math | 20 | 0.65 | 0.44 [0.10, 0.82] |  |
| stem | 20 | 0.80 | 0.62 [0.31, 0.90] |  |
| extraction | 20 | 0.80 | 0.69 [0.35, 0.92] |  |
| reasoning | 20 | 0.85 | 0.76 [0.45, 1.00] |  |
| roleplay | 3 | 1.00 | 1.00 [1.00, 1.00] |  |

| turn | Items | Raw agreement | Kappa [95% CI] | Drift zone |
|---|---|---|---|---|
| 1 | 60 | 0.72 | 0.54 [0.34, 0.73] |  |
| 2 | 61 | 0.77 | 0.62 [0.44, 0.79] |  |

## 4. Position consistency

- Same verdict in both answer orders: 113 of 121 items (93%).
- Of the 8 items that differ, the judge moved toward the answer shown first in 5 and toward the answer shown second in 3.
