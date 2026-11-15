# Verdict aggregation

When several judges vote on the same item, how do you turn the votes into one verdict?

I evaluate AI agents with panels of LLM judges, and the usual answer is a majority vote. The statistics literature has a second answer from 1979: the Dawid-Skene model, which learns how reliable each voter is and weights the votes. I wanted to know when the model is worth the extra work.

This repository does three things:

1. It implements majority voting and Dawid-Skene in about 50 lines of NumPy.
2. It reproduces the published results for both methods on four public crowdsourcing datasets, from Zheng et al., "Truth Inference in Crowdsourcing: Is the Problem Solved?" (VLDB 2017).
3. It simulates judge panels to test the case that matters for LLM judges: judges that make the same mistakes.

No step calls a model. The full results are in [`results/report.md`](results/report.md).

## What I found

### The published table reproduces

All 8 accuracy values and all 4 F1 values of Table 6 match. Four of the accuracy values match exactly. In the other four, the scoring rule of the authors makes random choices, and the published value is within two standard deviations of my result.

| Dataset | Method | Accuracy, paper | Accuracy, this code |
|---|---|---|---|
| D_Product | Majority vote | 89.66 | 89.66 |
| D_Product | Dawid-Skene | 93.66 | 93.66 |
| D_PosSent | Majority vote | 93.31 | 93.35 ± 0.33 |
| D_PosSent | Dawid-Skene | 96.00 | 96.00 |
| S_Rel | Majority vote | 54.19 | 54.11 ± 0.30 |
| S_Rel | Dawid-Skene | 61.30 | 61.30 |
| S_Adult | Majority vote | 36.04 | 36.19 ± 0.94 |
| S_Adult | Dawid-Skene | 36.05 | 35.86 ± 0.94 |

### One of the four results measures random guessing

The paper reports about 36% accuracy for every method on S_Adult, and it concludes that the methods perform alike there.

In the released files, 1,184 of the 1,517 gold items of S_Adult have no vote at all. The scoring code of the authors gives each of those items a random label out of four. So 78% of the scored items get a random label.

| Method | All 1,517 gold items | The 333 gold items that have votes |
|---|---|---|
| Majority vote | 36.19 | 75.98 |
| Dawid-Skene | 35.86 | 74.47 |

The arithmetic agrees: (333 × 0.7598 + 1,184 × 0.25) / 1,517 = 0.362.

I checked the raw source files in the archive (`gold.txt` and `labels.txt`), and the overlap is the same 333 items. This is a statement about the released archive. I have not asked the authors if their own copy of the data differs.

### Dawid-Skene needs more than one vote per item, then it wins

With one vote per item, the model has nothing to compare, and it is slightly worse than the majority. From three votes per item, it is ahead on both datasets I tested.

| Dataset | Votes per item | Majority vote | Dawid-Skene |
|---|---|---|---|
| D_PosSent | 1 | 68.91 ± 1.73 | 67.84 ± 1.66 |
| D_PosSent | 3 | 76.61 ± 1.07 | 84.72 ± 1.21 |
| D_PosSent | 5 | 81.73 ± 0.91 | 91.09 ± 0.73 |
| D_PosSent | 20 | 93.35 | 96.00 |
| S_Rel | 1 | 45.41 ± 0.59 | 43.89 ± 0.53 |
| S_Rel | 3 | 49.60 ± 0.41 | 56.06 ± 0.49 |
| S_Rel | 5 | 53.38 ± 0.19 | 60.46 ± 0.33 |

### Neither method fixes judges that share their mistakes

Crowd workers are different people. LLM judges are often the same model run several times, so their errors are not independent. The simulation gives each judge 70% accuracy and varies how much of the error is shared.

| Scenario | Judges | Majority vote | Dawid-Skene |
|---|---|---|---|
| Equal judges, independent errors | 3 | 81.29 ± 0.90 | 81.62 ± 0.99 |
| Equal judges, independent errors | 10 | 96.92 ± 0.51 | 97.09 ± 0.54 |
| One strong judge (90%) among weak ones (55%) | 3 | 78.94 ± 1.22 | 88.97 ± 1.82 |
| One strong judge (90%) among weak ones (55%) | 10 | 87.52 ± 0.91 | 92.88 ± 0.84 |
| Equal judges, half of the errors shared | 3 | 76.32 ± 1.02 | 76.31 ± 1.34 |
| Equal judges, half of the errors shared | 10 | 78.91 ± 0.96 | 78.21 ± 1.02 |
| Equal judges, all errors shared | 10 | 70.37 ± 1.71 | 70.37 ± 1.71 |

Three things follow:

- With equal, independent judges, the two methods are equal. The model has no reliability difference to learn.
- With judges of unequal quality, Dawid-Skene finds the strong judge. With 3 judges it gains 10 points.
- With shared errors, more judges stop helping. At half-shared errors, 10 judges score 79%, and 3 judges score 76%. With independent errors, 10 judges score 97%.

The third point is the one I take to my own work. Ten runs of one judge model are not ten opinions. The simulation is a model with assumptions, and it is not a measurement of real LLM judges.

## Run it

```bash
python -m pip install -e ".[test]"
python -m pytest -q

verdict-aggregation fetch       # downloads the datasets, checks the SHA-256
verdict-aggregation reproduce   # prints the table above, exits 1 on a mismatch
verdict-aggregation report      # runs every experiment, writes results/report.md
```

`report` takes about 30 seconds on a laptop. Every random step has a fixed seed, so a second run writes an identical file.

## Method notes

- **Dawid-Skene** gives each voter a confusion matrix: the chance of each vote for each true label. Expectation maximisation estimates the matrices and the true labels together. I use the settings of the authors: 20 iterations, and a start value of 0.7 on the diagonal.
- **Scoring** follows the code of the authors. A tied item gets a random label among the tied ones. Accuracy is the exact expected value of that rule, and ± is its standard deviation over 1,000 seeded draws.
- **F1** is for the label `1` on the two datasets with two labels.
- **Scope.** The paper compares 17 methods on 5 datasets. I reproduce 2 methods on the 4 datasets with categorical labels.

## Data and credits

- Datasets and reference code: Zheng, Li, Li, Shan and Cheng, [Truth Inference in Crowdsourcing: Is the Problem Solved?](https://zhydhkcws.github.io/crowd_truth_inference/), VLDB 2017. `fetch` downloads their archive, and this repository holds none of the data.
- Dawid and Skene, "Maximum Likelihood Estimation of Observer Error-Rates Using the EM Algorithm", Applied Statistics, 1979.
