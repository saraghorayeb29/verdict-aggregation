# Pre-registered plan: do LLM judges share mistakes on open-ended answers?

Written and committed before any model call of this study. Every later departure from this plan is listed in RESULTS.md as a deviation.

## Question

Do LLM judges from different model families make the same mistakes on open-ended answers, the way they do on fixed-answer tasks?

Published evidence comes from fixed-form tasks. Kohli (2026, arXiv:2605.29800, "Nine Judges, Two Effective Votes") found that 9 frontier judges from 7 families gave about 2 effective votes on three NLI datasets (Kish N_eff 2.18 to 2.48, mean pairwise phi 0.33 to 0.39) and 1.99 on RewardBench. Kim et al. (ICML 2025, arXiv:2506.07962) found correlated errors across models on multiple-choice leaderboards. arXiv:2612.05742 ("Second Opinions or Echoes?", introduction) states that "these findings come from fixed-form tasks such as classification and multiple choice"; that paper then studies peer review, a task without a known answer, and finds correlated scoring errors among LLM reviewers from different families. MT-bench pairwise judging (Zheng et al., 2023) is open-ended: the judge reads two free-text answers to the same question and says which is better or that they tie.

## Data and ground truth

MT-bench expert human votes (`data/mtbench/human.parquet`, pinned by SHA-256 in `verdict_aggregation/mtbench/data.py`), oriented by model name so a label does not depend on display order.

Ground truth: only items where at least 2 experts voted and all of them gave the same label (first, second or tie). On 2026-12-22 there are 446 such items from 80 questions: 196 first, 192 second, 58 tie; 41 to 64 per category.

Sample: `verdict-aggregation mtbench --run studies/open_ended_shared_errors sample --consensus 2 --total 50 --seed 20261222`, committed with this plan as `sample.jsonl`. It draws the same number of items per category (6), and the 2 remaining items go to the two categories with the most consensus items (stem and reasoning get 7). The drawn sample has 50 items from 40 questions: 26 second, 17 first, 7 tie; 29 first-turn and 21 second-turn items.

## Judges

13 judges in 3 families.

| Family | Judges |
|---|---|
| OpenAI | gpt-6.1-sol, gpt-6-astra, gpt-6-luna, gpt-5.6-sol, gpt-5-mini, and the GPT-4 verdicts released by Zheng et al. in 2023 (`gpt-4-2023-released`) |
| Anthropic | claude-opus-4-7, claude-opus-4-8, claude-opus-5, claude-opus-5-5, claude-sonnet-4-6 |
| Google | gemini-4-neon, gemini-3.1-pro-preview |

This gives 78 judge pairs: 26 same-family pairs and 52 cross-family pairs. The 12 new judges cost 50 items x 2 answer orders x 12 judges = 1,200 calls. The GPT-4 verdicts cost nothing; all 50 sampled items have one.

## Protocol

- FastChat's unchanged pairwise prompts (`pair-v2`, and `pair-math-v1` with the GPT-4 reference answer for math, reasoning and coding; multi-turn variants for turn 2), as implemented in `mtbench judge`.
- Each item is judged in both answer orders. A win counts only when the judge picks the same answer in both orders; otherwise the verdict is a tie (FastChat's rule, `judge.combine`).
- Reasoning effort low, 4 parallel workers per judge, provider default temperature. GPT models through the Responses API; Claude and Gemini through an OpenAI-compatible chat completions endpoint.
- Infrastructure failures (HTTP errors, timeouts, rate limits) are rerun until the call succeeds and are never scored. A reply without a verdict marker is retried by the same resume (the judge command re-asks every call without a parsed verdict), at most 3 resumes per judge after the first pass. A call still without a verdict after that leaves the item without a verdict for that judge.
- If a judge cannot complete, it is reported and the analysis runs without it. No model is substituted.
- `mtbench export --with-gpt4` writes `votes.csv` and `truth.csv`; group = question.

## Analysis set

Items with a combined verdict from every judge (complete cases, as `select-panel` does by default). The number of dropped items and each judge's coverage are reported.

## Primary measures

All intervals are 95% percentile intervals from 10,000 bootstrap draws (seed 20261222) that resample question groups, because the items of one question (two turns, several model pairs) are not independent. A judge's label is wrong when it differs from the consensus label (three classes).

1. Accuracy of each judge against the consensus label, with its interval.
2. For every judge pair: the both-wrong rate, the share of items where both are wrong among items where at least one is wrong; and the same-wrong-label rate, the share of items where they give the same wrong label among items where both are wrong. For reference, two judges that each pick one of the two wrong labels at random would agree on 50% of their shared errors.
3. The effective number of independent judges, computed exactly as Kohli (2026), section 3.3: binary error vector per judge, phi coefficient (Pearson correlation of the binary vectors) for every pair, mean pairwise phi, then Kish N_eff = n / (1 + (n - 1) x mean phi) (their equation 1). The eigenvalue check, n divided by the largest eigenvalue of the phi matrix, is reported as a point estimate. Interval: Kohli's item bootstrap (10,000 draws resampling items) and, as the primary interval here, the question-group bootstrap. A pair with undefined phi (a judge with no errors, or no correct answers, on the analysis set) is left out of the mean; the count is reported.
4. Same-family against cross-family pairs: the mean both-wrong rate, mean same-wrong-label rate and mean phi over the 26 same-family pairs and over the 52 cross-family pairs, and the difference same minus cross, each with its interval. For N_eff, the Kish value at n = 13 computed from the same-family mean phi and from the cross-family mean phi, and their difference. Secondary, following Kohli section 5.3: N_eff of a panel of the most accurate judge of each family.

Descriptive only: majority-vote accuracy of all 13 judges against the best single judge, and the number of items all judges get wrong. Our mean phi and N_eff are compared descriptively with Kohli's ranges; the judges, the number of judges and the task differ, so this is not a test.

The analysis is one committed command, `verdict-aggregation mtbench shared-errors`, written and tested on synthetic data before the run (`tests/test_shared_errors.py`).

## Decision rule for scaling to all 446 consensus items

Let D be the same-family minus cross-family difference in the mean both-wrong rate, and take 0.10 (10 percentage points) as a practically relevant gap: a difference of that size would change the advice on whether to mix families in a panel. Scale up to all 446 consensus items (about 10,700 calls for 12 judges, which needs a new approval) when the 95% interval of D crosses +0.10 or -0.10, so the pilot cannot tell whether the gap is practically relevant. Do not scale up when the whole interval lies inside (-0.10, 0.10), which shows no practically relevant family gap, or when the whole interval lies at or beyond 0.10 in size, which already shows one. The command prints the outcome.

## Threats to validity

- Contamination: MT-bench questions, answers and the GPT-4 verdicts have been public since 2023 and may be in the training data of every judge.
- Old answers: the answers come from 2023 chatbots (GPT-4, GPT-3.5, Claude v1, Vicuna, Alpaca, LLaMA). Judging them may be easier, and differ in kind, from judging current models.
- Self-preference: GPT and Claude judges compare answers that include older GPT and Claude models; a family preference would show up as a shared, family-specific error.
- Selection of easy items: consensus items are the ones experts agree on, so error rates will be lower than on all items and some judges may have very few errors, which makes phi unstable or undefined.
- Small pilot: 50 items in 40 questions. Intervals will be wide; the pilot is meant to size a larger run, not to settle the question.
- Unbalanced families: 6 OpenAI, 5 Anthropic and 2 Google judges, so the same-family mean is dominated by OpenAI and Anthropic pairs, and the GPT-4 verdicts were produced in 2023 with a different model version and sampling setup.
- Ties: the consistency rule turns order-dependent wins into ties, so a tie verdict mixes real ties with position effects.
