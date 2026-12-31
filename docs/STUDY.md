# Verdict aggregation

If you ask several AI judges, are you getting several opinions or the same one repeated?

Many LLM evaluations end with a model that grades the answers (Zheng et al., 2023), and a common fix for one judge's bias is a panel. Verga et al. (2024) found that three smaller models from different families agreed with human judgments better than GPT-4 alone. A panel only helps if its judges make different mistakes, though. Kim et al. (2025) found that on one leaderboard, two models that are both wrong agree 60% of the time, and Kohli (2026) measured a panel of nine frontier judges as worth about two independent votes.

This repository measures that overlap and what it costs. It first reproduces all 8 accuracy cells of Table 6 in Zheng et al. (VLDB 2017), a standard comparison of vote-combining methods, and the replication shows that on the S_Adult dataset 78% of gold items have no vote, so the published accuracy mostly counts random labels. A simulation of judges that share half their errors puts 15 of them at about 2.4 independent judges, inside the 1.94 to 2.48 range Kohli measured across datasets and prompts. On MT-bench, the two judges here are both wrong on 40% of the items where either one is wrong. The panel tool is demonstrated on those two judges and 121 items, so it shows how the tool works, not which model families mix best.

The toolkit does three things:

- Picks a judge panel. Give it items with human labels and the verdicts of several judges, and it ranks every combination of up to five judges by accuracy and cost. It also reports how often each pair of judges gets the same items wrong, since a second judge that repeats the first one's mistakes adds little.
- Calibrates one judge against humans on MT-bench, with chance-corrected agreement, per-class results and an answer-order check.
- Compares two ways to combine votes, majority vote and the Dawid-Skene model, on four public crowdsourcing datasets, reproducing a published table first.

## Do judges share mistakes on open-ended answers?

I ran the same test on two sets of answer pairs. Each judge read two free-text answers to the same question, in both orders, and said which was better. I counted a judge as wrong when it disagreed with a label that all the human raters agreed on.

| | MT-bench | HelpSteer3 |
|---|---|---|
| Answer pairs | 446 | 400 |
| Judges | 13 | 12 |
| Accuracy of single judges | 0.80 to 0.89 | 0.61 to 0.79 |
| Accuracy of the majority vote | 0.88 | 0.79 [0.75, 0.83] |
| Judges are worth this many independent judges | 1.61 [1.48, 1.78] | 1.57 [1.47, 1.69] |
| Both wrong when either is wrong, same family | 0.52 [0.46, 0.58] | 0.60 [0.55, 0.65] |
| Both wrong when either is wrong, different families | 0.47 [0.40, 0.54] | 0.52 [0.47, 0.58] |

![How many independent judges each panel is worth](../figures/panel_worth.png)

Brackets are 95% intervals. In both studies a dozen judges carried about as much information as one or two independent ones, and the majority vote did no better than the best single judge. Judges from different families shared slightly fewer mistakes, but still about half of them.

**MT-bench.** The judges were five GPT, five Claude and two Gemini models, plus the GPT-4 verdicts released in 2023. These pairs were easy: all 13 judges were right on 276 of the 446. The answers come from 2023 chatbots and may be in the judges' training data. Plan: [`PLAN_FULL.md`](../studies/open_ended_shared_errors/PLAN_FULL.md). Results: [`RESULTS_FULL.md`](../studies/open_ended_shared_errors/RESULTS_FULL.md). A [50-item pilot](../studies/open_ended_shared_errors/RESULTS.md) came first.

**HelpSteer3.** I repeated the test on newer pairs, half of which were close calls for the human raters, with the same judges except GPT-4 2023. With two judges per family, so that no family dominates, the both-wrong rate was 0.61 [0.55, 0.67] in the same family and 0.53 [0.47, 0.59] across families. Plan: [`PLAN.md`](../studies/helpsteer3_shared_errors/PLAN.md). Results: [`RESULTS.md`](../studies/helpsteer3_shared_errors/RESULTS.md).

| HelpSteer3, two judges per family | Clear pairs (200) | Close pairs (200) |
|---|---|---|
| Accuracy of the majority vote | 0.90 [0.86, 0.94] | 0.66 [0.59, 0.72] |
| Both wrong, same family | 0.53 [0.41, 0.65] | 0.65 [0.58, 0.71] |
| Both wrong, different families | 0.47 [0.35, 0.58] | 0.56 [0.49, 0.62] |

The close pairs need care. There the human preference was often slight, so the label itself may be wrong, and then every good judge looks wrong at once. All 12 judges missed 27 of the 200 close pairs, and on 19 of those the overall human preference was only "slightly better". The clear pairs are the safer evidence, and they look much like MT-bench. HelpSteer3 has been public since 2025, so it may be in the training data too.

## Picking a judge panel

`select-panel` takes two CSV files: `votes.csv` with one row per item, judge and label, and `truth.csv` with the reference label of each item and an optional group column. Items in the same group are resampled together when computing confidence intervals. On MT-bench a group is one question, because its two turns are not independent.

For each panel it combines the verdicts by majority vote (or Dawid-Skene with `--method 'D&S'`) and scores the result against the reference. A tied vote counts as a fraction of a correct answer. Then it compares every panel with the best one on the same bootstrap draws. If the interval of the gap includes zero, the panel is marked as tied with the best, and the report names the cheapest such panel. That is usually the answer a team needs: the smallest panel the data cannot tell apart from the best one.

By default only items that every judge answered are used, so all panels are compared on the same items. The report says how many items were left out.

A small worked example uses the two judges whose verdicts are already in this repository: `gpt-6.1-sol` (judged in 2026, see below) and the GPT-4 verdicts that Zheng et al. released in 2023. Both have verdicts on 121 MT-bench items.

| Panel | Calls per item | Accuracy, % [95% CI] |
|---|---|---|
| `gpt-6.1-sol` | 2 | 74.4 [66.7, 81.7] |
| GPT-4 (2023) + `gpt-6.1-sol` | 4 | 72.7 [66.1, 79.2] |
| GPT-4 (2023) | 2 | 71.1 [63.4, 78.7] |

The three are tied: 121 items cannot separate them. The two judges also share many of their mistakes. On 40% of the items where at least one of them is wrong, both are, and when both are wrong they give the same wrong label 68% of the time. With two judges, majority vote only matters when they disagree, and then it falls back on a coin flip between their two labels, so adding GPT-4 to `gpt-6.1-sol` lowers accuracy slightly. Files: [`results/panel-example/`](../results/panel-example/).

Published work shows why this check matters. Verga et al. (2024) found that a panel of three smaller models from different families agreed with humans better than GPT-4 alone. Kohli (2026) found that nine frontier judges from seven families gave only about two independent votes' worth of information, because they get the same items wrong. Which way it goes depends on the judges and the task, so `select-panel` measures it on your own labelled items.

## Calibrating one judge on MT-bench

MT-bench (Zheng et al., 2023) shows a judge two answers to the same question and asks which is better, or whether they tie. The authors released the votes of expert human labelers and the verdicts of their GPT-4 judge, along with the judge prompt. The `mtbench` commands use those files to measure how closely a new judge agrees with the experts.

The steps, in order:

1. `fetch` downloads the human votes, the GPT-4 verdicts and FastChat's unchanged judge prompts, each pinned by commit and SHA-256.
2. `reproduce` recomputes Table 5 of the paper from the released votes and exits with an error on any mismatch. All 8 cells match. CI runs this step, so a calibration cannot quietly run on misread data.
3. `sample` draws a seeded sample with the same number of items per category and turn, from the 1,451 items that have a human majority label.
4. `judge` shows each item to the judge twice, once in each answer order. A win counts only when the judge picks the same answer both times, otherwise it is a tie. This is FastChat's rule, and it is the only step that calls a model.
5. `report` writes kappa with intervals that resample questions, precision and recall for wins and ties, weak segments, and how often the verdict changes with the answer order.

The committed run calibrates `gpt-6.1-sol` at low reasoning on a sample of 160 items. I stopped it at 243 of 320 calls to limit cost, so 121 items have a verdict in both orders. Writing (0 of 20 items) and roleplay (3 of 20) are not covered.

| Judge | Items | Raw agreement [95% CI] | Cohen's kappa [95% CI] |
|---|---|---|---|
| `gpt-6.1-sol` | 121 | 0.74 [0.66, 0.82] | 0.58 [0.46, 0.71] |
| GPT-4, 2023 release, same items | 121 | 0.71 [0.63, 0.79] | 0.55 [0.43, 0.66] |
| Always the most common human label | 121 | 0.46 | 0.00 |

![Cohen's kappa overall and per category](../runs/gpt-6.1-sol/figures/kappa.png)

The two judges are not distinguishable on this sample. The human labels themselves are noisy: the experts agree with each other on 63% to 67% of vote pairs when ties count, which caps how high any judge can score. Ties are the weak class for `gpt-6.1-sol`, with precision 0.56 and recall 0.45, against 0.77 and 0.80 for wins. Its verdict is the same in both answer orders on 113 of 121 items. Coding has the lowest kappa, 0.37 [0.11, 0.63], but with 20 items per category the intervals are too wide to rank categories.

The full report, with confusion matrices and coverage per category, is in [`runs/gpt-6.1-sol/report.md`](../runs/gpt-6.1-sol/report.md). Every prompt and raw response is in `judgments.jsonl` next to it. Running `report` on the committed run regenerates the committed report exactly.

## Majority vote against Dawid-Skene on crowd data

When several voters label the same item, majority vote treats them all as equally reliable. The Dawid-Skene model instead learns how reliable each voter is from the votes alone, and weights them accordingly. Zheng et al. compared these methods on public crowdsourcing datasets in [Truth Inference in Crowdsourcing](https://zhydhkcws.github.io/crowd_truth_inference/) (VLDB 2017). This repository reimplements both methods and checks them against their Table 6.

All 8 accuracy cells match. Four of them depend on a random rule in the authors' scoring, which breaks ties at random and gives a random label to gold items with no vote, so those cells are compared as a mean over 1,000 seeded draws. The largest difference is 0.19 points, against a standard deviation of 0.94.

| Dataset | Method | Accuracy, paper | Accuracy, this code | Items scored at random |
|---|---|---|---|---|
| D_Product | MV | 89.66 | 89.66 | 0 of 8315 |
| D_Product | D&S | 93.66 | 93.66 | 0 of 8315 |
| D_PosSent | MV | 93.31 | 93.35 ± 0.33 | 43 of 1000 |
| D_PosSent | D&S | 96.00 | 96.00 | 0 of 1000 |
| S_Rel | MV | 54.19 | 54.11 ± 0.30 | 916 of 4460 |
| S_Rel | D&S | 61.30 | 61.30 | 0 of 4460 |
| S_Adult | MV | 36.04 | 36.19 ± 0.94 | 1195 of 1517 |
| S_Adult | D&S | 36.05 | 35.86 ± 0.94 | 1184 of 1517 |

Two things came out of the replication.

On the S_Adult dataset, the published accuracy mostly measures missing votes. In the released files, 1,184 of the 1,517 gold items (78%) have no vote at all, so the scoring rule labels them at random out of four. That is why both methods score about 36%. On the 333 gold items that do have votes, majority vote scores 76.0% and Dawid-Skene 74.5%.

![S_Adult accuracy on all gold items and on the gold items that have votes](../figures/s_adult.png)

Dawid-Skene needs fewer votes than majority vote once there are at least two votes per item. On the D_PosSent dataset, Dawid-Skene with 5 votes per item (91.1%) beats majority vote with 10 (87.6%). The gain comes from learning which crowd workers are reliable, so it disappears when the voters are equally good.

![Accuracy against votes per item](../figures/votes_per_item.png)

## What simulations say

Two simulations sit alongside the measurements. They are models with stated assumptions, not measurements of real judges.

The first gives judge panels a set share of common errors. With equal judges that are each right 70% of the time and share half their errors, 15 judges are worth about 2.4 independent ones, and judges beyond the fifth add almost nothing. Real judges behave much the same way. Kohli (2026) measured between 1.94 and 2.48 effective votes for a panel of nine frontier LLMs, depending on the dataset and prompt, and Kim et al. (ICML 2025) found that on one leaderboard, two models that are both wrong give the same answer 60% of the time.

![Simulated panels counted in independent judges](../figures/effective_judges.png)

![Simulated majority-vote accuracy against panel size, by share of shared errors](../figures/shared_errors.png)

The second splits the run-to-run noise of a pass or fail eval into an item part, an agent part and a judge part, and compares designs that cost the same 900 judge calls. 900 items judged once give an interval of ±3.3 points, while 100 items judged nine times give ±6.3 to ±8.9. So extra calls usually buy more on new items than on repeats.

Both sets of tables are in [`results/report.md`](../results/report.md) and [`results/noise.md`](../results/noise.md), with their assumptions.

## Run it

Python 3.12 or later.

```bash
python -m venv .venv && .venv/bin/pip install -e '.[test]'
.venv/bin/python -m pytest -q

# crowd data: fetch, reproduce Table 6 (exits 1 on a mismatch), redraw the figures
.venv/bin/verdict-aggregation fetch
.venv/bin/verdict-aggregation reproduce
.venv/bin/verdict-aggregation figures --out figures

# MT-bench: fetch, reproduce Table 5, regenerate the committed calibration report
.venv/bin/verdict-aggregation mtbench fetch
.venv/bin/verdict-aggregation mtbench reproduce
.venv/bin/verdict-aggregation mtbench --run runs/gpt-6.1-sol report

# the panel example above, from committed files only
.venv/bin/verdict-aggregation mtbench export --panel runs --sample runs/gpt-6.1-sol/sample.jsonl \
    --out results/panel-example/input --with-gpt4
.venv/bin/verdict-aggregation select-panel results/panel-example/input/votes.csv \
    results/panel-example/input/truth.csv --max-size 2 --calls-per-verdict 2 --out results/panel-example

# the open-ended studies, from committed judgments (the first one also needs the mtbench fetch above)
PATH=".venv/bin:$PATH" sh studies/open_ended_shared_errors/full/regenerate.sh
PATH=".venv/bin:$PATH" sh studies/helpsteer3_shared_errors/regenerate.sh

# combine saved votes from any source (CSV with item,worker,label)
.venv/bin/verdict-aggregation aggregate examples/votes.csv --method 'D&S'
```

None of these commands calls a model. To judge with a new model:

```bash
.venv/bin/verdict-aggregation mtbench --run runs/my-judge sample --per-stratum 10
.venv/bin/verdict-aggregation mtbench --run runs/my-judge judge --model MODEL --backend api
.venv/bin/verdict-aggregation mtbench --run runs/my-judge report
```

`--backend api` calls any OpenAI-compatible endpoint set by `JUDGE_BASE_URL`, `JUDGE_API_KEY`, `JUDGE_API` (`chat` or `responses`) and `JUDGE_KEY_HEADER`. `--backend hermes` runs each call as a fresh [Hermes Agent](https://github.com/NousResearch/hermes-agent) session with a ChatGPT Codex login. Several judges can share one sample with `--sample`. The judge command saves each call as it goes, stops after five failures in a row and resumes where it left off.

## Limits

- The MT-bench calibration covers 121 items and six of eight categories, with one judge at one reasoning setting. The judge prompt is sent as a user message because the Hermes session has its own system prompt.
- The MT-bench human reference is noisy, and on many judged items it is a single person's vote.
- The crowd datasets are human votes on classification tasks, not LLM verdicts.
- The panel example has two judges, so it shows how the tool works, not which model families mix best.
- Dawid-Skene learns each voter's reliability from the votes alone. It cannot correct mistakes that all voters share.

## Sources

- Zheng, Chiang, Sheng et al. "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena." NeurIPS 2023 Datasets and Benchmarks Track. [arXiv:2306.05685](https://arxiv.org/abs/2306.05685). Human votes and GPT-4 verdicts from `lmsys/mt_bench_human_judgments` (CC BY 4.0); judge prompts, questions and reference answers from [FastChat](https://github.com/lm-sys/FastChat) at commit `587d5cf` (Apache-2.0).
- Wang, Zeng, Delalleau et al. "HelpSteer3-Preference: Open Human-Annotated Preference Data across Diverse Tasks and Languages." 2025. [arXiv:2505.11475](https://arxiv.org/abs/2505.11475). Human preferences from [`nvidia/HelpSteer3`](https://huggingface.co/datasets/nvidia/HelpSteer3) (CC BY 4.0).
- Zheng et al. "Truth Inference in Crowdsourcing: Is the Problem Solved?" PVLDB 10(5), 2017. [Paper](https://www.vldb.org/pvldb/vol10/p541-zheng.pdf). Crowd datasets and reference code from the [authors' page](https://zhydhkcws.github.io/crowd_truth_inference/).
- Verga, Hofstatter, Althammer et al. "Replacing Judges with Juries: Evaluating LLM Generations with a Panel of Diverse Models." 2024. [arXiv:2404.18796](https://arxiv.org/abs/2404.18796).
- Kohli. "Nine Judges, Two Effective Votes: Correlated Errors Undermine LLM Evaluation Panels." 2026. [arXiv:2605.29800](https://arxiv.org/abs/2605.29800).
- Kim, Garg, Peng et al. "Correlated Errors in Large Language Models." ICML 2025. [arXiv:2506.07962](https://arxiv.org/abs/2506.07962).
- Dawid, Skene. "Maximum Likelihood Estimation of Observer Error-Rates Using the EM Algorithm." Journal of the Royal Statistical Society, Series C (Applied Statistics) 28(1), 1979. [doi:10.2307/2346806](https://doi.org/10.2307/2346806).
- Whitehill et al. "Whose Vote Should Count More: Optimal Integration of Labels from Labelers of Unknown Expertise." NIPS 2009. [Paper](https://papers.nips.cc/paper/3644-whose-vote-should-count-more-optimal-integration-of-labels-from-labelers-of-unknown-expertise).

Downloaded data stays out of Git. `runs/gpt-6.1-sol/`, `results/panel-example/input/` and `studies/open_ended_shared_errors/` contain MT-bench conversations and labels under CC BY 4.0. `studies/helpsteer3_shared_errors/` contains labels derived from HelpSteer3 under CC BY 4.0, without the conversations.
