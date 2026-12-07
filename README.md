# Verdict aggregation

**A published crowdsourcing benchmark result is mostly a coin flip: in the released S_Adult data of Zheng et al. (VLDB 2017), 1,184 of the 1,517 gold items (78%) have no worker vote at all, the authors' scoring rule gives each of them a random label out of four, and the reported 36% accuracy for every method is 75–76% on the 333 voted items diluted by chance.** The arithmetic closes to two decimals: (333 × 0.760 + 1,184 × 0.25) / 1,517 = 0.362.

![S_Adult: 78% of gold items have no vote; the published 36% is 76% diluted by chance](results/figures/s_adult.png)

```bash
pip install -e ".[test]" && make audit     # downloads the public archive (SHA-256 pinned) and prints the derivation; no model call
```

The repository is about one question: *when several judges vote on the same item, how should the votes become one verdict?* It implements majority voting, the Dawid-Skene model (1979) and GLAD (2009) in plain NumPy, reproduces all 12 published values for MV and D&S in Table 6 of Zheng et al. on the four categorical datasets, finds the S_Adult problem on the way, and then asks the question that matters for LLM judges and that crowd data cannot answer: what happens when the voters share their mistakes.

## Results

### 1. The S_Adult accuracy in Table 6 scores random labels

Full derivation, re-runnable against the public archive: [`results/audit.md`](results/audit.md) · [`results/audit.json`](results/audit.json) · code: [`verdict_aggregation/audit.py`](verdict_aggregation/audit.py).

| Dataset | Labels | Gold items | With a vote | With no vote | Share with no vote |
|---|---|---|---|---|---|
| D_Product | 2 | 8,315 | 8,315 | 0 | 0% |
| D_PosSent | 2 | 1,000 | 1,000 | 0 | 0% |
| S_Rel | 4 | 4,460 | 4,460 | 0 | 0% |
| **S_Adult** | 4 | 1,517 | 333 | **1,184** | **78.0%** |

| Method | Paper | This code, same scoring rule, all 1,517 gold items | This code, the 333 gold items that have votes | Share of the published score that is random labels |
|---|---|---|---|---|
| Majority vote | 36.04 | 36.19 ± 0.94 | **75.98** | 54% |
| Dawid-Skene | 36.05 | 35.86 ± 0.94 | **74.47** | 54% |

The published values sit within two standard deviations of the random rule's expectation. The paper reads the result as a property of the methods: "on S_Adult, the performance of different methods are similar" (§6.3.1), and the low single-label accuracies are explained as "the methods for single-label tasks are more sensitive to workers with low qualities" (§6.3.4). Both statements describe 1,184 coin flips. The paper's own plots corroborate this: in Figure 5(b) all ten methods stay between 30% and 38% at every redundancy level, and in Figure 8(b) revealing up to 50% of the gold labels as a hidden test still leaves every method under 40%; no amount of modelling moves a score whose majority is random. The unvoted items are not a random subset either: 458 of them are label 3 (X) against 49 among voted items, so the voted-only accuracy is the accuracy on what the crowd actually saw, not a forecast for the full set. The same 333/1,184 split is present in the authors' raw `gold.txt` and `labels.txt` before their conversion script wrote the CSVs, and the paper's Table 5 (11,040 tasks, 1,517 truth, 92,721 answers) matches the archive exactly. This is a statement about the released archive; the authors have not been asked whether their own copy differs.

### 2. The rest of Table 6 reproduces

All 8 accuracy and 4 F1 values for MV and D&S match. Four accuracy values match exactly; the other four involve the authors' random tie-breaking and match within two standard deviations of its expectation (± is the sd over 1,000 seeded draws of that rule). CI recomputes this table and fails on any mismatch.

| Dataset | Method | Accuracy, paper | Accuracy, this code | F1, paper | F1, this code |
|---|---|---|---|---|---|
| D_Product | MV | 89.66 | 89.66 | 59.05 | 59.05 |
| D_Product | D&S | 93.66 | 93.66 | 71.59 | 71.59 |
| D_PosSent | MV | 93.31 | 93.35 ± 0.33 | 92.85 | 92.85 ± 0.36 |
| D_PosSent | D&S | 96.00 | 96.00 | 95.66 | 95.66 |
| S_Rel | MV | 54.19 | 54.11 ± 0.30 | – | – |
| S_Rel | D&S | 61.30 | 61.30 | – | – |
| S_Adult | MV | 36.04 | 36.19 ± 0.94 | – | – |
| S_Adult | D&S | 36.05 | 35.86 ± 0.94 | – | – |

GLAD (new implementation, own optimiser) lands within 1.8 points of the paper on every dataset: 92.81 / 94.80 / 51.87 / 36.19 against 92.20 / 95.20 / 53.59 / 36.47. Close, not a reproduction. Details and the item-difficulty analysis: [`results/psychometrics.md`](results/psychometrics.md).

### 3. Dawid-Skene needs three or more votes per item, then it wins by 7–9 points

![Accuracy against votes per item](results/figures/redundancy.png)

With one vote per item the model has nothing to compare and is slightly worse than the majority. From three votes it leads on both datasets tested (D_PosSent: 84.7 vs 76.6; S_Rel: 56.1 vs 49.6; mean over 30 random subsamples, sd ≤ 1.2). A panel of three LLM judges is exactly at this threshold.

### 4. Neither method survives judges that share their mistakes (simulation)

![Simulated judge panels](results/figures/panels.png)

Crowd workers are different people. LLM judges are often one model run several times, so their errors are correlated. The simulation gives each judge 70% accuracy on 1,000 three-label items and varies how much of the error is shared:

| Scenario | 3 judges, MV | 10 judges, MV | 10 judges, D&S |
|---|---|---|---|
| Equal judges, independent errors | 81.3 ± 0.9 | 96.9 ± 0.5 | 97.1 ± 0.5 |
| One judge at 90% among judges at 55% | 78.9 ± 1.2 | 87.5 ± 0.9 | 92.9 ± 0.8 |
| Equal judges, half of the errors shared | 76.3 ± 1.0 | 78.9 ± 1.0 | 78.2 ± 1.0 |
| Equal judges, all errors shared | 70.3 ± 1.3 | 70.4 ± 1.7 | 70.4 ± 1.7 |

With independent errors ten judges reach 97%. With half the errors shared, ten judges reach 79% and three reach 76%; the extra seven buy three points. Dawid-Skene helps only where there is a reliability difference to learn (one strong judge: +10 points at 3 judges). Ten runs of one judge model are not ten opinions. This is a model with assumptions, not a measurement of real LLM judges; the extension below is the measurement.

### 5. Run-to-run noise: repeat the agent, the judge, or add items? (simulation)

![Noise designs](results/figures/noise.png)

`variance.py` splits the variance of a pass/fail verdict into item, agent-run and judge-run parts with a nested ANOVA, then prices five ways to spend judge calls. When the agent is the noisy part, three judge runs per answer narrow a 100-item interval from ±9.8 to ±9.2 points; three agent runs narrow it to ±8.2. When the judge is the noisy part, both reach ±7.4. 300 fresh items judged once reach ±5.7 in either case for the same 300 calls. New items beat repeats whenever the item set is not fixed. Krippendorff's alpha between judge runs and an item-clustered bootstrap are reported alongside. Tables: [`results/noise.md`](results/noise.md).

## Run it

```bash
python -m pip install -e ".[test]"
make check          # ruff + pytest, no network
make reproduce      # fetch the archive (SHA-256 pinned), recompute Table 6, exit 1 on a mismatch
make audit          # the S_Adult derivation, writes results/audit.md and audit.json
make all            # everything above plus report, psychometrics, noise and figures; about one minute, no model call
```

Every random step is seeded; a second run writes identical files, and CI checks that with `git diff --exit-code` on `results/`.

| Command | Writes | Seconds |
|---|---|---|
| `verdict-aggregation fetch` | `data/` (not committed) | download |
| `verdict-aggregation reproduce` | stdout, exit code | 2 |
| `verdict-aggregation audit` | `results/audit.md`, `results/audit.json` | 2 |
| `verdict-aggregation report` | `results/report.md` (Table 6, S_Adult, redundancy, panels) | 30 |
| `verdict-aggregation psychometrics` | `results/psychometrics.md` (GLAD) | 10 |
| `verdict-aggregation noise` | `results/noise.md` | 2 |
| `verdict-aggregation figures` | `results/figures/*.png` | 35 |

## Method notes

- **Dawid-Skene.** Each voter has a confusion matrix; EM estimates matrices and true labels together. Settings of the authors: 20 iterations, diagonal start value 0.7. About 30 lines in [`methods.py`](verdict_aggregation/methods.py).
- **GLAD.** One ability per voter, one ease per item, P(correct) = logistic(ability × ease), EM with gradient ascent in the M-step and a normal prior on both parameters. [`irt.py`](verdict_aggregation/irt.py).
- **Scoring.** Follows the released code of the authors: a tied item gets a random label among the tied ones, and a gold item with no vote gets a random label among all labels. Accuracy is reported as the exact expectation of that rule; ± is its sd over 1,000 seeded draws. A paper value "matches" when it lies within two sd of the expectation, plus rounding.
- **F1** is for label `1` on the two binary datasets.
- **Scope.** The paper compares 17 methods on 5 datasets; this reproduces MV and D&S on the 4 categorical ones and re-implements GLAD.

## Limitations

- The judge-panel and noise results are simulations with stated assumptions. They show the shape of the problem, not the size of it for any real judge.
- The S_Adult finding concerns the archive as released on the authors' project page. It does not say what happened in the authors' own pipeline.
- Only two datasets have enough votes per item for the redundancy curve.

## Suggested extension (not run)

Replace the simulated panel with a real one. The released archive carries item IDs, not item text, so the natural substrate is a public labelled set that has text: for example 1,000 items of a sentiment benchmark with gold labels (SST-2 validation is 872 items). Run one LLM judge ten times at temperature 1 and five different judge models once, measure the error correlation between runs and between models directly, and feed the real votes into MV, D&S and GLAD. 1,000 items × 15 calls × ~300 tokens is roughly 4.5M tokens; **about $5–15 at current small-model prices**, under an hour at modest concurrency. That turns section 4 from a model into a measurement and answers the question practitioners actually have: how many independent opinions is one model run ten times worth.

## Data and credits

- Datasets and reference code: Zheng, Li, Li, Shan and Cheng, [Truth Inference in Crowdsourcing: Is the Problem Solved?](https://zhydhkcws.github.io/crowd_truth_inference/), PVLDB 10(5), 2017. `fetch` downloads their archive; this repository holds none of the data.
- Dawid and Skene, "Maximum Likelihood Estimation of Observer Error-Rates Using the EM Algorithm", Applied Statistics 28(1), 1979.
- Whitehill, Ruvolo, Wu, Bergsma and Movellan, "Whose Vote Should Count More: Optimal Integration of Labels from Labelers of Unknown Expertise", NIPS 2009.
- Krippendorff, "Computing Krippendorff's Alpha-Reliability", 2011. The test uses the worked example of that paper.

## License

MIT, see [`LICENSE`](LICENSE). The datasets keep the terms of their authors. Cite with [`CITATION.cff`](CITATION.cff).
