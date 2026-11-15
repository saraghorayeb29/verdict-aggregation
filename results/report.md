# Results

Written by `verdict-aggregation report`. Accuracy and F1 are percentages. A value with ± is a mean and a standard deviation.

## 1. Reproduction of Table 6 of Zheng et al. (2017)

MV is majority voting. D&S is the Dawid-Skene model. The scoring rule of the authors breaks a tied item at random, and it gives a random label to a gold item that has no vote. The ± is the standard deviation over 1,000 seeded draws of that rule. A cell matches when the paper value is within two standard deviations.

| Dataset | Method | Accuracy, paper | Accuracy, this code | F1, paper | F1, this code | Items scored at random | Match |
|---|---|---|---|---|---|---|---|
| D_Product | MV | 89.66 | 89.66 | 59.05 | 59.05 | 0 of 8315 | yes |
| D_Product | D&S | 93.66 | 93.66 | 71.59 | 71.59 | 0 of 8315 | yes |
| D_PosSent | MV | 93.31 | 93.35 ± 0.33 | 92.85 | 92.85 ± 0.36 | 43 of 1000 | yes |
| D_PosSent | D&S | 96.00 | 96.00 | 95.66 | 95.66 | 0 of 1000 | yes |
| S_Rel | MV | 54.19 | 54.11 ± 0.30 | n/a | n/a | 916 of 4460 | yes |
| S_Rel | D&S | 61.30 | 61.30 | n/a | n/a | 0 of 4460 | yes |
| S_Adult | MV | 36.04 | 36.19 ± 0.94 | n/a | n/a | 1195 of 1517 | yes |
| S_Adult | D&S | 36.05 | 35.86 ± 0.94 | n/a | n/a | 1184 of 1517 | yes |

## 2. S_Adult on the items that have votes

In the released files, 1184 of the 1517 gold items of S_Adult have no vote. The scoring rule gives each of them a random label out of 4.

| Method | Accuracy, all gold items | Accuracy, gold items with votes |
|---|---|---|
| MV | 36.19 ± 0.94 | 75.98 |
| D&S | 35.86 ± 0.94 | 74.47 |

## 3. Accuracy against the number of votes per item

Each item keeps r votes, chosen at random. Mean and standard deviation over 30 repetitions.

| Dataset | Votes per item | MV | D&S |
|---|---|---|---|
| D_PosSent | 1 | 68.91 ± 1.73 | 67.84 ± 1.66 |
| D_PosSent | 3 | 76.61 ± 1.07 | 84.72 ± 1.21 |
| D_PosSent | 5 | 81.73 ± 0.91 | 91.09 ± 0.73 |
| D_PosSent | 10 | 87.63 ± 0.50 | 94.51 ± 0.50 |
| D_PosSent | 20 | 93.35 | 96.00 |
| S_Rel | 1 | 45.41 ± 0.59 | 43.89 ± 0.53 |
| S_Rel | 2 | 45.13 ± 0.44 | 51.13 ± 0.73 |
| S_Rel | 3 | 49.60 ± 0.41 | 56.06 ± 0.49 |
| S_Rel | 4 | 51.86 ± 0.33 | 58.77 ± 0.60 |
| S_Rel | 5 | 53.38 ± 0.19 | 60.46 ± 0.33 |

## 4. Simulated judge panels

A simulation, not a measurement of real judges. 1,000 items with three labels. Every judge votes on every item. Each judge is right on 70% of the items, except in the second scenario: one judge at 90% and the others at 55%. Mean and standard deviation over 30 repetitions.

| Scenario | Judges | MV | D&S |
|---|---|---|---|
| equal judges, independent errors | 3 | 81.29 ± 0.90 | 81.62 ± 0.99 |
| equal judges, independent errors | 5 | 88.84 ± 0.61 | 89.71 ± 0.79 |
| equal judges, independent errors | 10 | 96.92 ± 0.51 | 97.09 ± 0.54 |
| one strong judge, independent errors | 3 | 78.94 ± 1.22 | 88.97 ± 1.82 |
| one strong judge, independent errors | 5 | 80.18 ± 0.90 | 89.83 ± 0.83 |
| one strong judge, independent errors | 10 | 87.52 ± 0.91 | 92.88 ± 0.84 |
| equal judges, half of the errors shared | 3 | 76.32 ± 1.02 | 76.31 ± 1.34 |
| equal judges, half of the errors shared | 5 | 78.77 ± 0.88 | 78.74 ± 1.06 |
| equal judges, half of the errors shared | 10 | 78.91 ± 0.96 | 78.21 ± 1.02 |
| equal judges, all errors shared | 3 | 70.28 ± 1.31 | 70.28 ± 1.31 |
| equal judges, all errors shared | 5 | 70.10 ± 1.45 | 70.10 ± 1.45 |
| equal judges, all errors shared | 10 | 70.37 ± 1.71 | 70.37 ± 1.71 |
