# Plan: do AI judges repeat each other's mistakes on harder, newer answer pairs?

I wrote and pushed this plan before any model call of the study. RESULTS.md lists every later change.

## Question

On 446 MT-bench items, 13 judges were worth 1.61 independent judges, and two judges from different families shared mistakes almost as often as two from the same family ([RESULTS_FULL.md](../open_ended_shared_errors/RESULTS_FULL.md)). Those pairs were easy, the answers came from 2023 chatbots, and the families were unbalanced. Does the result hold on newer pairs, on pairs that humans found close, and with the same number of judges per family?

## Data

The preference subset of [nvidia/HelpSteer3](https://huggingface.co/datasets/nvidia/HelpSteer3) (Wang et al., 2025, [arXiv:2505.11475](https://arxiv.org/abs/2505.11475)), validation split, revision `f6d1457`, pinned by SHA-256. The dataset card gives the licence as CC-BY-4.0. Each pair has up to 3 human scores from -3 (response 1 much better) to 3 (response 2 much better).

I use pairs with 3 raters who all prefer the same response. That response is the reference label.

- Clear: all three scores are 2 or 3 in size. 684 English pairs exist.
- Close: at least one score is 1 in size ("slightly better"). 861 English pairs exist.

English means the general, STEM and code domains. The card says code prompts are in English; their language field names the programming language. I draw 200 clear and 200 close pairs with seed 20261223, in proportion to the domains: 119 general, 28 STEM and 53 code for clear; 111, 33 and 56 for close.

`sample.jsonl` holds ids, labels and scores. The licence allows sharing the text, but these are real users' chat messages, so I keep them out of the repository. `verdict-aggregation mtbench helpsteer3-sample --out studies/helpsteer3_shared_errors/sample.jsonl` downloads the pinned file and rebuilds the sample; the version with the text stays in the git-ignored `data` folder.

## Judges and protocol

The 12 live judges of the MT-bench run: gpt-6.1-sol, gpt-6-astra, gpt-6-luna, gpt-5.6-sol, gpt-5-mini; claude-opus-4-7, claude-opus-4-8, claude-opus-5, claude-opus-5-5, claude-sonnet-4-6; gemini-4-neon, gemini-3.1-pro-preview. The 2023 GPT-4 verdicts do not exist for this data.

- FastChat's unchanged `pair-v2` prompt, reasoning effort low, 4 parallel workers per judge.
- 184 of the 400 pairs come from longer conversations. For these the `[User Question]` field holds the whole conversation up to the last user message, with FastChat's `### User:` and `### Assistant:` headings. A single message goes in as it is.
- Both answer orders. A win counts only when it holds in both orders; otherwise the verdict is a tie. The human label is never a tie here, so a tie is always wrong.
- 400 x 2 x 12 = 9,600 calls. The first 5 pairs of the sample are a smoke test with all judges; I keep those verdicts.
- HTTP errors, timeouts and rate limits are rerun and never scored. A reply without a verdict is asked again at most 3 times. If a provider refuses the same request 3 times (HTTP 400, such as a content filter), I stop asking. A pair without a verdict from every judge is left out for all judges and counted.

## Measures

For clear, close, and both together, with 95% intervals from 10,000 bootstrap draws that resample conversations:

- accuracy of each judge and of the majority vote, and how many wrong verdicts are ties;
- the both-wrong rate (share of items where both judges are wrong among items where either is), for same-family and cross-family pairs, and the difference;
- the share of these shared mistakes with the same wrong label;
- the effective number of judges (Kish formula on the mean error correlation, as in the MT-bench study).

The main same-family against cross-family comparison uses two judges per family. The rule is the two highest MT-bench accuracies in each family in RESULTS_FULL.md, and the first one listed there when two are equal: gpt-5.6-sol and gpt-6.1-sol; claude-sonnet-4-6 and claude-opus-5 (equal with claude-opus-5-5, listed first); gemini-4-neon and gemini-3.1-pro-preview. That gives 3 same-family and 12 cross-family pairs. I report all 12 judges as well.

I compare with MT-bench in words only. There is no pass or fail threshold.

## What this cannot show

On close pairs the human label is itself less certain. If the label is wrong, every good judge looks wrong at once, and that raises the shared-error numbers. So shared "errors" on close pairs do not prove shared flaws in the judges. For the items that all 12 judges miss, I report how strong the human preference was.

HelpSteer3 has been public since 2025 and may be in the judges' training data. It is newer than MT-bench, not free of contamination. The combined result mixes clear and close pairs half and half by design, which is not their natural share.
