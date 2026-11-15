# Judge calibration

A calibration protocol for an LLM judge against human labels, written so that another person can run it again.

The protocol answers one question: how far can you trust this judge? It reports agreement with human labels above the chance level, precision and recall per class, the segments where the judge is weaker, and how often the verdict changes with the order of the answers.

The example calibrates `gpt-6.1-sol` as a pairwise judge on MT-bench, with the expert human votes that Zheng et al. released in 2023 as the reference.

## The protocol

1. `fetch` downloads the human votes, the questions and the unchanged FastChat judge prompts. Each file is pinned by commit and SHA-256.
2. `reproduce` recomputes Table 5 of Zheng et al. 2023 from the released votes. A calibration on data that the code reads wrongly is worthless, so this step runs in CI.
3. `sample` draws a seeded sample of items that have a human majority label, with the same number per category and turn.
4. `judge` shows each item to the judge twice, once per answer order. A win counts only when the judge names the same model in both orders. This is FastChat's rule.
5. `report` writes the statistics to `report.md` and `report.json`.

## Results

The full report is in [`runs/gpt-6.1-sol/report.md`](runs/gpt-6.1-sol/report.md).

The reproduction step matches all 8 cells of the published table, in the percentage and in the vote count.

The run stopped at 243 of 320 calls to limit its cost. The statistics cover the 121 items that have a verdict in both orders. Writing has 0 of 20 items and roleplay has 3 of 20, so the results say nothing about writing.

| Judge | Items | Raw agreement [95% CI] | Cohen's kappa [95% CI] |
|---|---|---|---|
| `gpt-6.1-sol` | 121 | 0.74 [0.66, 0.82] | 0.58 [0.46, 0.71] |
| GPT-4 pairwise, 2023 release, same items | 121 | 0.71 [0.63, 0.79] | 0.55 [0.43, 0.66] |

What the numbers show:

- The two kappa intervals overlap. This sample does not establish a difference between the two judges.
- Ties are the weak class. For `gpt-6.1-sol`, tie precision is 0.56 and tie recall is 0.45. Win precision is 0.77 and win recall is 0.80.
- A judge that always gives the most common human label scores 0.46 raw agreement and 0.00 kappa. Raw agreement alone hides that baseline.
- No category meets the drift zone criterion. Coding has the lowest kappa at 0.37 [0.11, 0.63]. With 20 items per category, the intervals are too wide to separate categories.
- The verdict is the same in both answer orders for 113 of 121 items (93%). Of the 8 that differ, 5 move toward the answer shown first and 3 toward the answer shown second.

## Run it

```bash
python -m pip install -e ".[test]"
python -m pytest -q

judge-calibration fetch
judge-calibration reproduce
judge-calibration --run runs/my-judge sample --per-stratum 10
judge-calibration --run runs/my-judge judge --model MODEL_NAME
judge-calibration --run runs/my-judge report
```

`fetch`, `reproduce`, `sample` and `report` make no model call. `report` on the committed run reproduces the committed report.

`judge` calls the model through [Hermes Agent](https://github.com/NousResearch/hermes-agent) with the `openai-codex` provider. Each call is a fresh session with user configuration, memory and rules off. `ask_hermes` in `judge_calibration/judge.py` is the one function to replace for another backend. The command appends each result at once, stops after five failed calls in a row, and resumes when you run it again.

## Method notes

- The reference is the majority vote of the expert labelers. Of 1,633 items with expert votes, 1,451 have a majority, and the rest are left out. In this sample, 68 of the 121 judged items have one human vote.
- The human labelers agree with each other on 63% to 67% of vote pairs when ties count (Zheng et al., Table 5). The reference is noisy, and that limits the agreement a judge can reach.
- Confidence intervals come from 2,000 bootstrap replicates that resample questions. Items that share a question are not independent, so resampling items would give intervals that are too narrow.
- A segment is a drift zone when its whole kappa interval is below the overall kappa.
- Precision and recall pool the two win labels into one class. A win for the wrong model is not a hit.

## Differences from the FastChat setup

- The system prompt and the prompt template are FastChat's, unchanged. They are sent together as one user message, because the judge runs inside a Hermes Agent session that has its own system prompt.
- The run does not set the temperature. FastChat sets it to 0.
- The reasoning setting is `low`.

## Data and credits

- Human votes and GPT-4 verdicts: `lmsys/mt_bench_human_judgments` on Hugging Face, CC BY 4.0. `runs/gpt-6.1-sol/sample.jsonl` contains conversations from that dataset.
- Judge prompts, questions and reference answers: [FastChat](https://github.com/lm-sys/FastChat) at commit `587d5cf`, Apache-2.0.
- Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", NeurIPS 2023, [arXiv:2306.05685](https://arxiv.org/abs/2306.05685).

## License

MIT. See [`LICENSE`](LICENSE). The data keeps its own licence, named above.
