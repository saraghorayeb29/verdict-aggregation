# Judge calibration

**A current LLM judge (`gpt-6.1-sol`) agrees with expert human labels on MT-Bench at Cohen's kappa 0.58 [0.46, 0.71], statistically indistinguishable from GPT-4's 0.55 [0.43, 0.66] on the same 121 items, more than three years later.** Ties are the weak class (recall 0.45), coding is the weakest category (kappa 0.37 [0.11, 0.63]), and the verdict survives an answer-order swap on 93% of items.

![Cohen's kappa overall and per category](runs/gpt-6.1-sol/figures/kappa.png)

```bash
pip install -e ".[test]" && make all     # tests, lint, Table 5 reproduction, report, figures; no model call
```

This repository is a re-runnable calibration protocol for an LLM judge against human labels. It answers one question: *how far can you trust this judge?* It reports chance-corrected agreement with clustered confidence intervals, precision and recall per class, the segments where the judge is weaker, and how often the verdict changes with the order of the answers. Before any of that it reproduces the published human-agreement table from the released votes, so a calibration cannot silently run on misread data.

## Results

Reference: majority vote of the expert human labelers released by Zheng et al. (2023). Sample: 160 MT-Bench items, stratified by category and turn, seeded. The run stopped at 243 of 320 judge calls to cap cost, so 121 items have a verdict in both answer orders; writing has 0 of 20 and roleplay 3 of 20, and the results say nothing about those two categories. Intervals are 95% percentile bootstrap over 2,000 replicates that resample *questions*, not items, because the two turns of one question are not independent.

| Judge | Items | Raw agreement [95% CI] | Cohen's kappa [95% CI] | Win P / R | Tie P / R |
|---|---|---|---|---|---|
| `gpt-6.1-sol` (this run) | 121 | 0.74 [0.66, 0.82] | **0.58 [0.46, 0.71]** | 0.77 / 0.80 | 0.56 / 0.45 |
| GPT-4 pairwise, 2023 release, same items | 121 | 0.71 [0.63, 0.79] | 0.55 [0.43, 0.66] | 0.80 / 0.73 | 0.43 / 0.60 |
| Always the most common human label | 121 | 0.46 | 0.00 | — | — |

Per category (`gpt-6.1-sol`, kappa [95% CI]): coding 0.37 [0.11, 0.63] · humanities 0.44 [0.07, 0.75] · math 0.44 [0.10, 0.82] · stem 0.62 [0.31, 0.90] · extraction 0.69 [0.35, 0.92] · reasoning 0.76 [0.45, 1.00]. Per turn: turn 1 0.54 [0.34, 0.73], turn 2 0.62 [0.44, 0.79].

![Confusion matrices](runs/gpt-6.1-sol/figures/confusion.png)

What the numbers say:

- **No measurable progress on agreement with humans since 2023.** The two kappa intervals overlap almost entirely. On this sample a 2026 judge and the 2023 GPT-4 verdicts are the same instrument. The ceiling is the reference itself: human labelers agree with each other on only 63–67% of vote pairs when ties count (Zheng et al., Table 5).
- **Ties are where judges and humans part.** `gpt-6.1-sol` calls 16 ties where humans call 20, and gets 9 of them; GPT-4 (2023) over-calls ties (28) and gets 12. The two judges fail in opposite directions on the same class.
- **Raw agreement hides the baseline.** A constant judge that always emits the most common human label scores 0.46 raw agreement. Report kappa.
- **Coding is the weak segment, but 20 items cannot prove it.** No category meets the drift-zone criterion (whole interval below the overall kappa). Halving the interval width needs about four times the items per category; see the extension below.
- **Position bias is small for this judge.** 113 of 121 items get the same verdict in both answer orders; of the 8 that differ, 5 move toward the first-shown answer and 3 toward the second.

![Position consistency](runs/gpt-6.1-sol/figures/position.png)

Full report with confusion matrices and coverage per category: [`runs/gpt-6.1-sol/report.md`](runs/gpt-6.1-sol/report.md). Machine-readable: [`report.json`](runs/gpt-6.1-sol/report.json). Every judge call, prompt and raw response: [`judgments.jsonl`](runs/gpt-6.1-sol/judgments.jsonl).

## The protocol

| Step | Command | Model call | What it guards against |
|---|---|---|---|
| 1 | `judge-calibration fetch` | no | Inputs drift. Human votes, questions and the unchanged FastChat judge prompts are pinned by commit and SHA-256. |
| 2 | `judge-calibration reproduce` | no | Misread data. Recomputes all 8 cells of Table 5 of Zheng et al. (2023) from the released votes and exits 1 on any mismatch. Runs in CI. |
| 3 | `judge-calibration --run R sample` | no | Cherry-picking. A seeded sample with the same number of items per category and turn, among items that have a human majority label. |
| 4 | `judge-calibration --run R judge --model M` | **yes** | Position bias. Every item is shown twice, once per answer order. A win counts only when the judge names the same model in both orders; a disagreement is a tie. This is FastChat's rule. Appends as it goes and resumes. |
| 5 | `judge-calibration --run R report` | no | Over-reading. Kappa with question-clustered bootstrap intervals, per-class precision and recall, drift zones per segment, position consistency, coverage table for a partial run. |
| 6 | `judge-calibration --run R figures` | no | Draws the three figures above from `report.json` and `judgments.jsonl`. |

Reproduction of Table 5, as printed by step 2:

| Turn | Pair | Setup | Paper | This code | Votes (paper / this code) |
|---|---|---|---|---|---|
| 1 | GPT-4 pairwise vs human | S1 | 66% | 66.0% | 1343 / 1343 |
| 1 | GPT-4 pairwise vs human | S2 | 85% | 84.6% | 859 / 859 |
| 1 | human vs human | S1 | 63% | 63.0% | 721 / 721 |
| 1 | human vs human | S2 | 81% | 81.0% | 479 / 479 |
| 2 | GPT-4 pairwise vs human | S1 | 66% | 65.7% | 1325 / 1325 |
| 2 | GPT-4 pairwise vs human | S2 | 85% | 84.6% | 864 / 864 |
| 2 | human vs human | S1 | 67% | 66.6% | 707 / 707 |
| 2 | human vs human | S2 | 82% | 81.9% | 474 / 474 |

S1 counts ties; S2 drops vote pairs where either side is a tie.

## Run it

```bash
python -m pip install -e ".[test]"
make check                      # ruff + pytest, no network
make reproduce                  # fetch pinned data, recompute Table 5 (exit 1 on mismatch)
make report figures             # recompute the committed run's report and figures from its judgments

# a new judge
judge-calibration --run runs/my-judge sample --per-stratum 10
judge-calibration --run runs/my-judge judge --model MODEL_NAME     # the only step that calls a model
judge-calibration --run runs/my-judge report
judge-calibration --run runs/my-judge figures
```

`report` on the committed run reproduces the committed `report.md` byte for byte; CI checks this with `git diff --exit-code`.

`judge` calls the model through [Hermes Agent](https://github.com/NousResearch/hermes-agent) with the `openai-codex` provider, one fresh session per call with user configuration, memory and rules off. `ask_hermes` in [`judge_calibration/judge.py`](judge_calibration/judge.py) is the one function to replace for another backend (an OpenAI-compatible client is a ten-line swap). The command stops after five failed calls in a row and resumes where it left off.

## Method notes

- **Reference.** The majority vote of the expert labelers. Of 1,633 items with expert votes, 1,451 have a majority; the rest are excluded. In this sample 68 of the 121 judged items have a single human vote, so the "majority" there is one person.
- **Kappa.** Cohen's kappa over three classes (first wins, second wins, tie), oriented by model name so a label does not depend on display order. Precision and recall pool the two win classes; a win for the wrong model is not a hit.
- **Intervals.** 2,000 percentile-bootstrap replicates resampling questions. Resampling items would treat the two turns of one question as independent and give intervals that are too narrow.
- **Drift zone.** A segment whose whole kappa interval lies below the overall kappa. None here; the criterion is deliberately conservative.
- **Partial run.** The coverage table in the report states exactly which categories the statistics cover. Nothing is extrapolated to the uncovered ones.

## Limitations

- 121 items; per-category intervals span 0.3–0.7 kappa and cannot rank categories.
- Writing and roleplay are not measured. Two categories of eight.
- One judge model, one prompt (FastChat's), one reasoning setting (`low`), temperature not pinned (FastChat uses 0). The system prompt and template are sent as one user message because the judge runs inside an agent session with its own system prompt.
- The reference is noisy by construction (human–human agreement 63–67%), which bounds attainable kappa well below 1.

## Suggested extension (not run)

Complete the sample and triple it for the weak segments: finish the 77 remaining calls, then add 40 items each to coding, math and humanities and re-run with temperature 0. About 320 pairwise calls of ~1.5k input tokens with `low` reasoning; roughly **$2–5 at current API prices** for a GPT-class judge, and about one hour wall-clock at 4 workers. That is enough to tell whether coding's kappa of 0.37 is a real drift zone or sampling noise, which is the result a judge-selection decision actually hinges on.

## Data and credits

- Human votes and GPT-4 verdicts: `lmsys/mt_bench_human_judgments` on Hugging Face, CC BY 4.0. `runs/gpt-6.1-sol/sample.jsonl` contains conversations from that dataset.
- Judge prompts, questions and reference answers: [FastChat](https://github.com/lm-sys/FastChat) at commit `587d5cf`, Apache-2.0.
- Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", NeurIPS 2023 Datasets and Benchmarks, [arXiv:2306.05685](https://arxiv.org/abs/2306.05685).

## License

MIT, see [`LICENSE`](LICENSE). The data keeps its own licences, named above. Cite with [`CITATION.cff`](CITATION.cff).
