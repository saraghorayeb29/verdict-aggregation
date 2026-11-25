# Verdict aggregation

## The problem

An eval often has several verdicts for one item: several crowd workers, several LLM judges, or several runs of one judge. A team must turn them into one verdict, and must decide how many verdicts to buy. Two questions decide the answer. Does a model of the voters beat a majority vote? What is one more vote worth when the voters make the same mistakes?

## How this repository answers it

- It implements majority vote (MV) and the Dawid-Skene model (D&S), and checks both against a published table: Table 6 of Zheng et al., [Truth Inference in Crowdsourcing](https://zhydhkcws.github.io/crowd_truth_inference/) (VLDB 2017), on four public crowd datasets.
- It simulates judge panels in which a set share of the errors is shared between the judges. It converts the result into a number of independent judges.
- It splits the run-to-run noise of a simulated eval into an item part, an agent part and a judge part, and compares designs that cost the same number of judge calls.
- It aggregates saved votes from a CSV file with either method.

The crowd results are measurements on real human votes. The panel and noise results are simulations. A simulation is a model with assumptions. It is not a measurement of real LLM judges.

## Findings

Accuracy is a percentage. A value with ± is a mean and a standard deviation. Every figure is written by `verdict-aggregation figures`.

### 1. The code reproduces the published table

![Published accuracy against this code for the 8 cells of Table 6](figures/reproduction.png)

All 8 accuracy cells match the paper. The authors' scoring rule breaks a tied item at random, and it gives a random label to a gold item that has no vote. So 4 cells are random. The error bar is the standard deviation over 1,000 seeded draws of that rule. A cell matches when the paper value is within two standard deviations. The largest difference is 0.19 points (S_Adult, D&S), where one standard deviation is 0.94 points.

| Dataset | Method | Accuracy, paper | Accuracy, this code | F1, paper | F1, this code | Items scored at random |
|---|---|---|---|---|---|---|
| D_Product | MV | 89.66 | 89.66 | 59.05 | 59.05 | 0 of 8315 |
| D_Product | D&S | 93.66 | 93.66 | 71.59 | 71.59 | 0 of 8315 |
| D_PosSent | MV | 93.31 | 93.35 ± 0.33 | 92.85 | 92.85 ± 0.36 | 43 of 1000 |
| D_PosSent | D&S | 96.00 | 96.00 | 95.66 | 95.66 | 0 of 1000 |
| S_Rel | MV | 54.19 | 54.11 ± 0.30 | n/a | n/a | 916 of 4460 |
| S_Rel | D&S | 61.30 | 61.30 | n/a | n/a | 0 of 4460 |
| S_Adult | MV | 36.04 | 36.19 ± 0.94 | n/a | n/a | 1195 of 1517 |
| S_Adult | D&S | 36.05 | 35.86 ± 0.94 | n/a | n/a | 1184 of 1517 |

### 2. On S_Adult the published accuracy measures missing votes, not the method

![S_Adult accuracy on all gold items against the gold items that have votes](figures/s_adult.png)

In the released files, 1,184 of the 1,517 gold items of S_Adult (78%) have no vote. The scoring rule gives each of them a random label out of 4. On all gold items both methods score about 36%. On the 333 gold items that have votes, MV scores 75.98% and D&S scores 74.47%. The 36% does not compare the two methods. It mostly counts random labels.

Limit: this describes the released files and the released scoring rule.

### 3. Dawid-Skene needs fewer votes than majority vote, from two votes per item

![Accuracy against votes per item for D_PosSent and S_Rel](figures/votes_per_item.png)

Each item keeps r votes, chosen at random. The band is one standard deviation over 30 subsamples. With one vote per item the two methods are within about 1.5 points, and MV is slightly ahead. From two or three votes D&S leads. On D_PosSent, D&S with 5 votes (91.09 ± 0.73) beats MV with 10 votes (87.63 ± 0.50). On S_Rel, D&S with 3 votes (56.06 ± 0.49) beats MV with 5 votes (53.38 ± 0.19).

Limit: these are crowd workers with different skill. D&S gains by learning who is reliable. Finding 4 shows that the gain disappears when the voters are equal.

### 4. Shared errors cap what a panel can reach

![Simulated majority-vote accuracy against panel size, by share of shared errors](figures/shared_errors.png)

A simulation. 1,000 items with three labels. Every judge is right on 70% of the items. The share of shared errors is the probability that a judge follows the panel instead of its own draw, both for which items it gets wrong and for which wrong label it gives. The band is one standard deviation over 30 repetitions.

- With independent errors, majority-vote accuracy rises from 69.6% with 1 judge to 99.2% with 15.
- With a 25% share it reaches 94.4% with 15 judges.
- With a 50% share it stays between 78.1% and 79.1% from 5 judges on. Judges 6 to 15 add nothing.
- With a 100% share every judge gives the same vote, and the panel scores like one judge.
- Two judges score like one judge at every share (69.8% against 69.6% with independent errors). A random tie-break removes the gain of the second vote.

Dawid-Skene is not drawn, because its line lies on the majority-vote line. With equal judges it has no reliable voter to find. At a 50% share and 15 judges, D&S scores 77.57 ± 1.35 and MV scores 78.18 ± 1.24. D&S helps when the judges differ and their errors are independent: with one judge at 90% and the others at 55%, a panel of 3 scores 88.97 ± 1.82 with D&S and 78.94 ± 1.22 with MV (`results/report.md`, section 4).

### 5. What n judges with shared errors are worth in independent judges

![The independent panel size with the same accuracy as n judges with shared errors](figures/effective_judges.png)

For each panel, the figure gives the size of the panel with independent errors that reaches the same majority-vote accuracy.

| Share of shared errors | 3 judges are worth | 5 judges | 9 judges | 15 judges |
|---|---|---|---|---|
| 0% | 3.0 | 5.0 | 9.0 | 15.0 |
| 25% | 2.8 | 4.2 | 6.0 | 7.7 |
| 50% | 2.1 | 2.5 | 2.6 | 2.4 |
| 75% | 1.4 | 1.3 | 1.1 | 1.2 |
| 100% | 1.0 | 1.1 | 1.0 | 1.2 |

Reading: at a 50% share, 15 judges are worth about 2.4 independent judges. Ten judges are worth 6.5 independent judges at a 25% share, 2.5 at a 50% share, and 1.1 to 1.2 at a 75% or 100% share. So the worth of ten runs of one judge depends on how many of its errors repeat from run to run. This repository does not measure that share for any real judge.

Assumptions behind the figure:

- It uses the simulation of finding 4: equal judges at 70% accuracy, three labels, 1,000 items, 30 repetitions, a fixed seed.
- The reference is the 0% line at odd panel sizes, with linear interpolation between them. Even sizes are left out of the reference, because the 0% line is flat between 1 and 2 judges.
- The figure shows odd panel sizes. The band repeats the computation at the mean accuracy minus and plus one standard deviation.
- The values of 1.1 to 1.2 at a 100% share are simulation noise around 1. The computation cannot return less than 1 or more than 15.

### 6. At an equal number of judge calls, more items narrow the interval most

![95% interval half-width of the pass rate for six designs with 900 judge calls](figures/noise_budget.png)

A simulation of a pass or fail eval. Each item gets several agent runs, and each answer gets several judge runs. A nested analysis of variance splits the variance of one verdict into an item part, an agent part and a judge part. The figure applies those parts to six designs that each cost 900 judge calls.

- 900 items with one run each give ± 3.3 points in both scenarios. 100 items with 9 runs each give ± 6.3 to ± 8.9 points.
- At a fixed number of items, the larger noise source decides where repeats go. When the agent is the noisier part, 300 items with 3 agent runs give ± 4.7 points, and 300 items with 3 judge runs give ± 5.3 points.
- When the judge is the noisier part, the two choices are equal: ± 4.3 points each. A new agent run also draws a new judge verdict, so it averages both sources.

Limit: the comparison counts judge calls only. An agent run usually costs more than a judge call, and a new item costs the work of writing it. The two scenarios are assumptions (`results/noise.md`), not measured evals. The bars carry no interval of their own: each half-width is computed from variance parts estimated once, on 20,000 simulated items.

## What this means for a judge panel

1. **Count independent judges, not judge calls.** In the simulation, a panel whose judges share half of their errors is worth about 2.5 independent judges at any size from 5 to 15. Limit: the share of shared errors of real LLM judges is not measured here.
2. **Do not stop at two judges.** With a random tie-break, two judges score like one judge at every share in the simulation. Limit: this holds for equal judges and a random tie-break. Larger even panels do gain: with independent errors, 4 judges score 85.2% and 3 judges score 81.5%.
3. **Use Dawid-Skene when judges differ in quality.** On the crowd data it reaches the accuracy of majority vote with about half the votes. Limit: it does not correct shared errors, and with equal judges it gives no gain.
4. **Spend extra calls on new items first.** Repeat the agent or the judge only when the item set cannot grow, and then repeat the noisier one. Limit: this follows from two simulated scenarios and from a cost model that counts judge calls only.

## How to run it

```
env -u PYTHONPATH python3 -m venv .venv
env -u PYTHONPATH .venv/bin/python -m pip install -e '.[test]'
env -u PYTHONPATH .venv/bin/python -m pytest -q
env -u PYTHONPATH .venv/bin/verdict-aggregation fetch
env -u PYTHONPATH .venv/bin/verdict-aggregation reproduce
env -u PYTHONPATH .venv/bin/verdict-aggregation figures --out figures
```

`fetch` downloads the published archive and checks its SHA-256. `reproduce` recomputes Table 6 and exits 1 on a mismatch. `figures` recomputes the data of every figure and writes the six PNG files. It needs the fetched data and takes about one minute. `report`, `psychometrics` and `noise` write the tables in `results/`.

### Aggregate saved votes

```
env -u PYTHONPATH .venv/bin/verdict-aggregation aggregate examples/votes.csv --method 'D&S'
```

The CSV header is `item,worker,label`. Each item and worker pair votes once. The example file is synthetic and is not a measurement of judges.

The JSON output holds a verdict, a posterior, the tied labels and an unvoted flag per item. `--seed` fixes the random choice among maxima (tolerance 1e-12), as in the scoring rule above. `--items` adds items with no vote. Those receive a random label from the `--labels` universe, or from the observed labels. A missing vote is not a negative vote. D&S runs 20 EM iterations from an initial quality of 0.7.

## Limits that change the interpretation

- The panel and noise results are simulations with stated assumptions. No LLM judge and no agent ran. They show what follows if judges share errors to a given degree. They do not show to what degree real judges do.
- The simulated judges are equal, at 70% accuracy, on three labels. Other accuracies and label counts give other numbers, and they are not simulated here.
- D&S estimates a confusion matrix per voter from the votes alone. It does not verify reliability against an independent reference. Shared errors can defeat both methods.
- The crowd datasets are human votes on classification tasks. They are not LLM verdicts on agent traces.
- `results/psychometrics.md` holds a GLAD item response model. It is a new implementation with its own optimiser. Its values are close to the paper and are not a reproduction of it.

## Sources

Data and reference code: Zheng et al., [Truth Inference in Crowdsourcing](https://zhydhkcws.github.io/crowd_truth_inference/), VLDB 2017. Methods: Dawid and Skene (1979), Whitehill et al. GLAD (2009), Krippendorff alpha (2011). The downloaded datasets stay out of Git. Detailed tables are in `results/`.
