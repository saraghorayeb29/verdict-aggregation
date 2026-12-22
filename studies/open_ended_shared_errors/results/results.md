# Shared mistakes among LLM judges on MT-bench consensus items

50 items in 40 question groups, 13 judges. 0 of 50 sampled items were left out because some judge had no verdict. Intervals are 95% percentile intervals over 10000 bootstrap draws (seed 20261222) that resample question groups, except where marked.

## Accuracy against the expert consensus

| Judge | Family | Items | Accuracy [95% CI] |
|---|---|---|---|
| gemini-3.1-pro-preview | Google | 50 | 0.94 [0.86, 1.00] |
| gemini-4-neon | Google | 50 | 0.94 [0.86, 1.00] |
| gpt-5.6-sol | OpenAI | 50 | 0.92 [0.83, 0.98] |
| claude-opus-5-5 | Anthropic | 50 | 0.90 [0.80, 0.98] |
| gpt-6.1-sol | OpenAI | 50 | 0.90 [0.81, 0.98] |
| claude-opus-4-8 | Anthropic | 50 | 0.88 [0.78, 0.96] |
| claude-opus-5 | Anthropic | 50 | 0.88 [0.78, 0.96] |
| claude-sonnet-4-6 | Anthropic | 50 | 0.86 [0.75, 0.94] |
| claude-opus-4-7 | Anthropic | 50 | 0.84 [0.72, 0.94] |
| gpt-5-mini | OpenAI | 50 | 0.84 [0.73, 0.93] |
| gpt-6-astra | OpenAI | 50 | 0.84 [0.72, 0.94] |
| gpt-4-2023-released | OpenAI | 50 | 0.82 [0.70, 0.92] |
| gpt-6-luna | OpenAI | 50 | 0.82 [0.70, 0.92] |

Majority vote of all judges: 0.92 (a tied vote counts as a fraction). Best single judge: gemini-3.1-pro-preview 0.94. All judges wrong on 1 items, all right on 29.

## Same-family against cross-family pairs

Means over 26 same-family and 52 cross-family pairs; a pair whose rate is undefined in a draw is left out of that draw's mean.

| Measure | Same family | Cross family | Same minus cross |
|---|---|---|---|
| Both wrong, among items where either is wrong | 0.41 [0.21, 0.58] | 0.35 [0.15, 0.53] | 0.06 [-0.05, 0.17] |
| Same wrong label, among items where both are wrong | 0.93 [0.81, 1.00] | 0.89 [0.57, 1.00] | 0.04 [-0.05, 0.29] |
| Phi correlation of error vectors | 0.51 [0.27, 0.67] | 0.47 [0.25, 0.64] | 0.04 [-0.06, 0.15] |

## Effective number of judges

Kish formula on the mean pairwise phi of binary error vectors, as in Kohli (2026), section 3.3. 0 pairs have an undefined phi (a judge with no errors or no correct answers) and are left out of the mean.

| Quantity | Value [95% CI] |
|---|---|
| Judges | 13 |
| Mean pairwise phi | 0.48 [0.27, 0.65] |
| N_eff, Kish, item bootstrap as in Kohli (2026) | 1.92 [1.47, 3.05] |
| N_eff, Kish, question-group bootstrap | 1.92 [1.48, 3.10] |
| N_eff, eigenvalue (point estimate only, as in Kohli) | 1.88 |
| N_eff if every pair were as correlated as same-family pairs | 1.84 [1.44, 3.05] |
| N_eff if every pair were as correlated as cross-family pairs | 1.96 [1.49, 3.24] |
| Difference, cross minus same | 0.12 [-0.27, 0.72] |
| N_eff, best judge of each family (claude-opus-5-5, gemini-3.1-pro-preview, gpt-5.6-sol) | 1.58 [1.15, 2.45] |

## Decision rule

Same-minus-cross gap in the both-wrong rate: 0.06 [-0.05, 0.17]. Rule: the interval crosses +/-0.10: the pilot cannot tell; scale up to all consensus items.

## Calls

| Judge | Calls | Errors | No verdict marker | Median reply, characters | Items whose verdict changed with the order |
|---|---|---|---|---|---|
| claude-opus-4-7 | 100 | 0 | 0 | 5 | 6 of 50 |
| claude-opus-4-8 | 100 | 0 | 0 | 466 | 2 of 50 |
| claude-opus-5 | 100 | 0 | 0 | 445 | 2 of 50 |
| claude-opus-5-5 | 100 | 0 | 0 | 1048 | 1 of 50 |
| claude-sonnet-4-6 | 100 | 0 | 0 | 5 | 5 of 50 |
| gemini-3.1-pro-preview | 100 | 0 | 0 | 692 | 0 of 50 |
| gemini-4-neon | 100 | 0 | 0 | 791 | 1 of 50 |
| gpt-5-mini | 100 | 0 | 0 | 746 | 2 of 50 |
| gpt-5.6-sol | 100 | 0 | 0 | 510 | 2 of 50 |
| gpt-6-astra | 100 | 0 | 0 | 515 | 4 of 50 |
| gpt-6-luna | 100 | 0 | 0 | 363 | 5 of 50 |
| gpt-6.1-sol | 100 | 0 | 0 | 508 | 3 of 50 |

## Every pair

| Judges | Same family | Either wrong | Both wrong | Both-wrong rate | Same wrong label | Phi |
|---|---|---|---|---|---|---|
| claude-opus-4-7 + claude-opus-4-8 | yes | 10 | 4 | 0.40 [0.10, 0.73] | 1.00 [1.00, 1.00] | 0.51 [0.11, 0.83] |
| claude-opus-4-7 + claude-opus-5 | yes | 10 | 4 | 0.40 [0.10, 0.75] | 1.00 [1.00, 1.00] | 0.51 [0.11, 0.83] |
| claude-opus-4-7 + claude-opus-5-5 | yes | 10 | 3 | 0.30 [0.00, 0.62] | 1.00 [1.00, 1.00] | 0.40 [-0.06, 0.75] |
| claude-opus-4-7 + claude-sonnet-4-6 | yes | 10 | 5 | 0.50 [0.17, 0.83] | 0.80 [0.33, 1.00] | 0.61 [0.24, 0.89] |
| claude-opus-4-8 + claude-opus-5 | yes | 7 | 5 | 0.71 [0.33, 1.00] | 1.00 [1.00, 1.00] | 0.81 [0.48, 1.00] |
| claude-opus-4-8 + claude-opus-5-5 | yes | 7 | 4 | 0.57 [0.17, 1.00] | 1.00 [1.00, 1.00] | 0.70 [0.29, 1.00] |
| claude-opus-4-8 + claude-sonnet-4-6 | yes | 10 | 3 | 0.30 [0.00, 0.62] | 1.00 [1.00, 1.00] | 0.38 [-0.07, 0.74] |
| claude-opus-5 + claude-opus-5-5 | yes | 7 | 4 | 0.57 [0.17, 1.00] | 1.00 [1.00, 1.00] | 0.70 [0.29, 1.00] |
| claude-opus-5 + claude-sonnet-4-6 | yes | 9 | 4 | 0.44 [0.12, 0.80] | 0.75 [0.00, 1.00] | 0.56 [0.15, 0.87] |
| claude-opus-5-5 + claude-sonnet-4-6 | yes | 9 | 3 | 0.33 [0.00, 0.67] | 1.00 [1.00, 1.00] | 0.44 [-0.06, 0.80] |
| gemini-3.1-pro-preview + gemini-4-neon | yes | 3 | 3 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| gpt-4-2023-released + gpt-5-mini | yes | 12 | 5 | 0.42 [0.12, 0.71] | 0.60 [0.00, 1.00] | 0.51 [0.14, 0.80] |
| gpt-4-2023-released + gpt-5.6-sol | yes | 10 | 3 | 0.30 [0.00, 0.62] | 0.67 [0.00, 1.00] | 0.44 [-0.05, 0.75] |
| gpt-4-2023-released + gpt-6-astra | yes | 13 | 4 | 0.31 [0.07, 0.58] | 1.00 [1.00, 1.00] | 0.36 [-0.01, 0.69] |
| gpt-4-2023-released + gpt-6-luna | yes | 13 | 5 | 0.38 [0.12, 0.67] | 0.80 [0.33, 1.00] | 0.46 [0.09, 0.76] |
| gpt-4-2023-released + gpt-6.1-sol | yes | 11 | 3 | 0.27 [0.00, 0.57] | 1.00 [1.00, 1.00] | 0.36 [-0.07, 0.70] |
| gpt-5-mini + gpt-5.6-sol | yes | 9 | 3 | 0.33 [0.00, 0.67] | 1.00 [1.00, 1.00] | 0.47 [-0.04, 0.80] |
| gpt-5-mini + gpt-6-astra | yes | 13 | 3 | 0.23 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.26 [-0.11, 0.59] |
| gpt-5-mini + gpt-6-luna | yes | 11 | 6 | 0.55 [0.25, 0.85] | 0.67 [0.20, 1.00] | 0.65 [0.31, 0.90] |
| gpt-5-mini + gpt-6.1-sol | yes | 11 | 2 | 0.18 [0.00, 0.44] | 1.00 [1.00, 1.00] | 0.22 [-0.12, 0.58] |
| gpt-5.6-sol + gpt-6-astra | yes | 10 | 2 | 0.20 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.27 [-0.10, 0.63] |
| gpt-5.6-sol + gpt-6-luna | yes | 9 | 4 | 0.44 [0.12, 0.80] | 1.00 [1.00, 1.00] | 0.63 [0.35, 0.87] |
| gpt-5.6-sol + gpt-6.1-sol | yes | 7 | 2 | 0.29 [0.00, 0.67] | 1.00 [1.00, 1.00] | 0.39 [-0.07, 0.81] |
| gpt-6-astra + gpt-6-luna | yes | 13 | 4 | 0.31 [0.08, 0.58] | 1.00 [1.00, 1.00] | 0.36 [-0.00, 0.68] |
| gpt-6-astra + gpt-6.1-sol | yes | 8 | 5 | 0.62 [0.25, 1.00] | 1.00 [1.00, 1.00] | 0.76 [0.48, 1.00] |
| gpt-6-luna + gpt-6.1-sol | yes | 11 | 3 | 0.27 [0.00, 0.57] | 1.00 [1.00, 1.00] | 0.36 [-0.07, 0.69] |
| claude-opus-4-7 + gemini-3.1-pro-preview | no | 9 | 2 | 0.22 [0.00, 0.56] | 1.00 [1.00, 1.00] | 0.35 [-0.08, 0.69] |
| claude-opus-4-7 + gemini-4-neon | no | 9 | 2 | 0.22 [0.00, 0.56] | 1.00 [1.00, 1.00] | 0.35 [-0.08, 0.69] |
| claude-opus-4-7 + gpt-4-2023-released | no | 13 | 4 | 0.31 [0.07, 0.58] | 0.75 [0.00, 1.00] | 0.36 [-0.00, 0.69] |
| claude-opus-4-7 + gpt-5-mini | no | 11 | 5 | 0.45 [0.15, 0.75] | 0.80 [0.33, 1.00] | 0.55 [0.19, 0.84] |
| claude-opus-4-7 + gpt-5.6-sol | no | 10 | 2 | 0.20 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.27 [-0.10, 0.63] |
| claude-opus-4-7 + gpt-6-astra | no | 14 | 2 | 0.14 [0.00, 0.36] | 1.00 [1.00, 1.00] | 0.11 [-0.18, 0.44] |
| claude-opus-4-7 + gpt-6-luna | no | 12 | 5 | 0.42 [0.13, 0.71] | 1.00 [1.00, 1.00] | 0.51 [0.14, 0.80] |
| claude-opus-4-7 + gpt-6.1-sol | no | 12 | 1 | 0.08 [0.00, 0.27] | 1.00 [1.00, 1.00] | 0.04 [-0.18, 0.38] |
| claude-opus-4-8 + gemini-3.1-pro-preview | no | 6 | 3 | 0.50 [0.00, 1.00] | 0.67 [0.00, 1.00] | 0.68 [0.39, 1.00] |
| claude-opus-4-8 + gemini-4-neon | no | 6 | 3 | 0.50 [0.00, 1.00] | 0.67 [0.00, 1.00] | 0.68 [0.39, 1.00] |
| claude-opus-4-8 + gpt-4-2023-released | no | 11 | 4 | 0.36 [0.09, 0.67] | 0.75 [0.00, 1.00] | 0.47 [0.08, 0.78] |
| claude-opus-4-8 + gpt-5-mini | no | 9 | 5 | 0.56 [0.20, 0.89] | 1.00 [1.00, 1.00] | 0.68 [0.32, 0.93] |
| claude-opus-4-8 + gpt-5.6-sol | no | 7 | 3 | 0.43 [0.00, 0.83] | 1.00 [1.00, 1.00] | 0.57 [-0.03, 0.90] |
| claude-opus-4-8 + gpt-6-astra | no | 10 | 4 | 0.40 [0.10, 0.73] | 1.00 [1.00, 1.00] | 0.51 [0.12, 0.82] |
| claude-opus-4-8 + gpt-6-luna | no | 10 | 5 | 0.50 [0.17, 0.82] | 1.00 [1.00, 1.00] | 0.63 [0.27, 0.89] |
| claude-opus-4-8 + gpt-6.1-sol | no | 8 | 3 | 0.38 [0.00, 0.75] | 1.00 [1.00, 1.00] | 0.49 [-0.04, 0.86] |
| claude-opus-5 + gemini-3.1-pro-preview | no | 6 | 3 | 0.50 [0.00, 1.00] | 0.67 [0.00, 1.00] | 0.68 [0.39, 1.00] |
| claude-opus-5 + gemini-4-neon | no | 6 | 3 | 0.50 [0.00, 1.00] | 0.67 [0.00, 1.00] | 0.68 [0.39, 1.00] |
| claude-opus-5 + gpt-4-2023-released | no | 10 | 5 | 0.50 [0.17, 0.83] | 0.80 [0.33, 1.00] | 0.63 [0.27, 0.89] |
| claude-opus-5 + gpt-5-mini | no | 9 | 5 | 0.56 [0.20, 0.89] | 0.80 [0.33, 1.00] | 0.68 [0.32, 0.93] |
| claude-opus-5 + gpt-5.6-sol | no | 7 | 3 | 0.43 [0.00, 0.83] | 1.00 [1.00, 1.00] | 0.57 [-0.03, 0.90] |
| claude-opus-5 + gpt-6-astra | no | 10 | 4 | 0.40 [0.10, 0.73] | 1.00 [1.00, 1.00] | 0.51 [0.11, 0.82] |
| claude-opus-5 + gpt-6-luna | no | 9 | 6 | 0.67 [0.33, 1.00] | 1.00 [1.00, 1.00] | 0.79 [0.54, 1.00] |
| claude-opus-5 + gpt-6.1-sol | no | 8 | 3 | 0.38 [0.00, 0.75] | 1.00 [1.00, 1.00] | 0.49 [-0.04, 0.86] |
| claude-opus-5-5 + gemini-3.1-pro-preview | no | 6 | 2 | 0.33 [0.00, 0.80] | 1.00 [1.00, 1.00] | 0.48 [-0.05, 0.88] |
| claude-opus-5-5 + gemini-4-neon | no | 6 | 2 | 0.33 [0.00, 0.80] | 1.00 [1.00, 1.00] | 0.48 [-0.05, 0.88] |
| claude-opus-5-5 + gpt-4-2023-released | no | 9 | 5 | 0.56 [0.20, 0.89] | 0.80 [0.33, 1.00] | 0.71 [0.43, 0.93] |
| claude-opus-5-5 + gpt-5-mini | no | 9 | 4 | 0.44 [0.11, 0.80] | 1.00 [1.00, 1.00] | 0.58 [0.19, 0.88] |
| claude-opus-5-5 + gpt-5.6-sol | no | 6 | 3 | 0.50 [0.00, 1.00] | 1.00 [1.00, 1.00] | 0.64 [-0.02, 1.00] |
| claude-opus-5-5 + gpt-6-astra | no | 10 | 3 | 0.30 [0.00, 0.62] | 1.00 [1.00, 1.00] | 0.40 [-0.06, 0.74] |
| claude-opus-5-5 + gpt-6-luna | no | 10 | 4 | 0.40 [0.10, 0.73] | 1.00 [1.00, 1.00] | 0.54 [0.16, 0.83] |
| claude-opus-5-5 + gpt-6.1-sol | no | 8 | 2 | 0.25 [0.00, 0.60] | 1.00 [1.00, 1.00] | 0.33 [-0.09, 0.73] |
| claude-sonnet-4-6 + gemini-3.1-pro-preview | no | 8 | 2 | 0.25 [0.00, 0.60] | 1.00 [1.00, 1.00] | 0.38 [-0.07, 0.76] |
| claude-sonnet-4-6 + gemini-4-neon | no | 8 | 2 | 0.25 [0.00, 0.60] | 1.00 [1.00, 1.00] | 0.38 [-0.07, 0.76] |
| claude-sonnet-4-6 + gpt-4-2023-released | no | 12 | 4 | 0.33 [0.08, 0.62] | 0.50 [0.00, 1.00] | 0.41 [0.04, 0.73] |
| claude-sonnet-4-6 + gpt-5-mini | no | 11 | 4 | 0.36 [0.09, 0.67] | 1.00 [1.00, 1.00] | 0.45 [0.07, 0.78] |
| claude-sonnet-4-6 + gpt-5.6-sol | no | 8 | 3 | 0.38 [0.00, 0.75] | 1.00 [1.00, 1.00] | 0.52 [-0.04, 0.86] |
| claude-sonnet-4-6 + gpt-6-astra | no | 13 | 2 | 0.15 [0.00, 0.38] | 1.00 [1.00, 1.00] | 0.14 [-0.16, 0.47] |
| claude-sonnet-4-6 + gpt-6-luna | no | 11 | 5 | 0.45 [0.15, 0.77] | 0.80 [0.33, 1.00] | 0.56 [0.21, 0.85] |
| claude-sonnet-4-6 + gpt-6.1-sol | no | 11 | 1 | 0.09 [0.00, 0.30] | 1.00 [1.00, 1.00] | 0.06 [-0.17, 0.40] |
| gemini-3.1-pro-preview + gpt-4-2023-released | no | 10 | 2 | 0.20 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.32 [-0.08, 0.66] |
| gemini-3.1-pro-preview + gpt-5-mini | no | 9 | 2 | 0.22 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.35 [-0.08, 0.69] |
| gemini-3.1-pro-preview + gpt-5.6-sol | no | 6 | 1 | 0.17 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.24 [-0.09, 0.70] |
| gemini-3.1-pro-preview + gpt-6-astra | no | 8 | 3 | 0.38 [0.00, 0.75] | 0.67 [0.00, 1.00] | 0.58 [0.32, 0.86] |
| gemini-3.1-pro-preview + gpt-6-luna | no | 9 | 3 | 0.33 [0.00, 0.67] | 0.67 [0.00, 1.00] | 0.54 [0.29, 0.80] |
| gemini-3.1-pro-preview + gpt-6.1-sol | no | 6 | 2 | 0.33 [0.00, 0.80] | 0.50 [0.00, 1.00] | 0.48 [-0.05, 0.88] |
| gemini-4-neon + gpt-4-2023-released | no | 10 | 2 | 0.20 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.32 [-0.08, 0.66] |
| gemini-4-neon + gpt-5-mini | no | 9 | 2 | 0.22 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.35 [-0.08, 0.69] |
| gemini-4-neon + gpt-5.6-sol | no | 6 | 1 | 0.17 [0.00, 0.50] | 1.00 [1.00, 1.00] | 0.24 [-0.09, 0.70] |
| gemini-4-neon + gpt-6-astra | no | 8 | 3 | 0.38 [0.00, 0.75] | 0.67 [0.00, 1.00] | 0.58 [0.32, 0.86] |
| gemini-4-neon + gpt-6-luna | no | 9 | 3 | 0.33 [0.00, 0.67] | 0.67 [0.00, 1.00] | 0.54 [0.29, 0.80] |
| gemini-4-neon + gpt-6.1-sol | no | 6 | 2 | 0.33 [0.00, 0.80] | 0.50 [0.00, 1.00] | 0.48 [-0.05, 0.88] |
