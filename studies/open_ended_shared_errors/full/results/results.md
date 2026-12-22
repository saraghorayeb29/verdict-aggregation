# Shared mistakes among LLM judges on MT-bench consensus items

446 items in 80 question groups, 13 judges. 0 of 446 sampled items were left out because some judge had no verdict. Intervals are 95% percentile intervals over 10000 bootstrap draws (seed 20261222) that resample question groups, except where marked.

## Accuracy against the expert consensus

| Judge | Family | Items | Accuracy [95% CI] |
|---|---|---|---|
| gemini-4-neon | Google | 446 | 0.89 [0.85, 0.92] |
| gemini-3.1-pro-preview | Google | 446 | 0.88 [0.84, 0.91] |
| claude-sonnet-4-6 | Anthropic | 446 | 0.86 [0.83, 0.89] |
| claude-opus-5 | Anthropic | 446 | 0.86 [0.82, 0.89] |
| claude-opus-5-5 | Anthropic | 446 | 0.86 [0.82, 0.89] |
| claude-opus-4-7 | Anthropic | 446 | 0.85 [0.82, 0.89] |
| claude-opus-4-8 | Anthropic | 446 | 0.85 [0.82, 0.89] |
| gpt-5.6-sol | OpenAI | 446 | 0.84 [0.80, 0.87] |
| gpt-6.1-sol | OpenAI | 446 | 0.83 [0.79, 0.87] |
| gpt-5-mini | OpenAI | 446 | 0.83 [0.78, 0.87] |
| gpt-6-astra | OpenAI | 446 | 0.83 [0.78, 0.87] |
| gpt-6-luna | OpenAI | 446 | 0.82 [0.77, 0.86] |
| gpt-4-2023-released | OpenAI | 446 | 0.80 [0.76, 0.85] |

Majority vote of all judges: 0.88 (a tied vote counts as a fraction). Best single judge: gemini-4-neon 0.89. All judges wrong on 13 items, all right on 276.

## Same-family against cross-family pairs

Means over 26 same-family and 52 cross-family pairs; a pair whose rate is undefined in a draw is left out of that draw's mean.

| Measure | Same family | Cross family | Same minus cross |
|---|---|---|---|
| Both wrong, among items where either is wrong | 0.52 [0.46, 0.58] | 0.47 [0.40, 0.54] | 0.05 [0.02, 0.08] |
| Same wrong label, among items where both are wrong | 0.83 [0.78, 0.88] | 0.78 [0.71, 0.84] | 0.05 [0.02, 0.10] |
| Phi correlation of error vectors | 0.61 [0.55, 0.67] | 0.58 [0.51, 0.64] | 0.03 [0.00, 0.07] |

## Effective number of judges

Kish formula on the mean pairwise phi of binary error vectors, as in Kohli (2026), section 3.3. 0 pairs have an undefined phi (a judge with no errors or no correct answers) and are left out of the mean.

| Quantity | Value [95% CI] |
|---|---|
| Judges | 13 |
| Mean pairwise phi | 0.59 [0.53, 0.65] |
| N_eff, Kish, item bootstrap as in Kohli (2026) | 1.61 [1.49, 1.76] |
| N_eff, Kish, question-group bootstrap | 1.61 [1.48, 1.78] |
| N_eff, eigenvalue (point estimate only, as in Kohli) | 1.60 |
| N_eff if every pair were as correlated as same-family pairs | 1.56 [1.44, 1.71] |
| N_eff if every pair were as correlated as cross-family pairs | 1.64 [1.49, 1.82] |
| Difference, cross minus same | 0.08 [0.01, 0.17] |
| N_eff, best judge of each family (claude-sonnet-4-6, gemini-4-neon, gpt-5.6-sol) | 1.42 [1.30, 1.57] |

## Decision rule

Same-minus-cross gap in the both-wrong rate: 0.05 [0.02, 0.08]. Rule: the whole interval lies within +/-0.10: no practically relevant family gap; do not scale up.

## Calls

| Judge | Calls | Errors | No verdict marker | Median reply, characters | Items whose verdict changed with the order |
|---|---|---|---|---|---|
| claude-opus-4-7 | 892 | 0 | 0 | 5 | 33 of 446 |
| claude-opus-4-8 | 892 | 0 | 0 | 478 | 20 of 446 |
| claude-opus-5 | 892 | 0 | 0 | 431 | 24 of 446 |
| claude-opus-5-5 | 892 | 0 | 0 | 1063 | 16 of 446 |
| claude-sonnet-4-6 | 892 | 0 | 0 | 5 | 42 of 446 |
| gemini-3.1-pro-preview | 892 | 0 | 0 | 712 | 14 of 446 |
| gemini-4-neon | 892 | 0 | 0 | 830 | 10 of 446 |
| gpt-5-mini | 892 | 0 | 0 | 815 | 33 of 446 |
| gpt-5.6-sol | 892 | 0 | 0 | 540 | 16 of 446 |
| gpt-6-astra | 892 | 0 | 0 | 591 | 19 of 446 |
| gpt-6-luna | 894 | 0 | 2 | 413 | 34 of 446 |
| gpt-6.1-sol | 892 | 0 | 0 | 598 | 16 of 446 |

## Every pair

| Judges | Same family | Either wrong | Both wrong | Both-wrong rate | Same wrong label | Phi |
|---|---|---|---|---|---|---|
| claude-opus-4-7 + claude-opus-4-8 | yes | 88 | 43 | 0.49 [0.38, 0.60] | 0.79 [0.67, 0.90] | 0.60 [0.48, 0.71] |
| claude-opus-4-7 + claude-opus-5 | yes | 84 | 44 | 0.52 [0.41, 0.65] | 0.77 [0.64, 0.89] | 0.64 [0.51, 0.75] |
| claude-opus-4-7 + claude-opus-5-5 | yes | 87 | 41 | 0.47 [0.35, 0.61] | 0.80 [0.68, 0.91] | 0.58 [0.44, 0.72] |
| claude-opus-4-7 + claude-sonnet-4-6 | yes | 82 | 44 | 0.54 [0.42, 0.65] | 0.82 [0.69, 0.93] | 0.65 [0.53, 0.76] |
| claude-opus-4-8 + claude-opus-5 | yes | 76 | 53 | 0.70 [0.58, 0.81] | 0.92 [0.83, 1.00] | 0.79 [0.69, 0.88] |
| claude-opus-4-8 + claude-opus-5-5 | yes | 82 | 47 | 0.57 [0.47, 0.68] | 0.91 [0.83, 0.98] | 0.68 [0.58, 0.78] |
| claude-opus-4-8 + claude-sonnet-4-6 | yes | 86 | 41 | 0.48 [0.37, 0.59] | 0.85 [0.73, 0.95] | 0.59 [0.47, 0.69] |
| claude-opus-5 + claude-opus-5-5 | yes | 76 | 50 | 0.66 [0.55, 0.77] | 0.90 [0.82, 0.98] | 0.76 [0.66, 0.85] |
| claude-opus-5 + claude-sonnet-4-6 | yes | 80 | 44 | 0.55 [0.44, 0.66] | 0.82 [0.69, 0.92] | 0.66 [0.56, 0.76] |
| claude-opus-5-5 + claude-sonnet-4-6 | yes | 84 | 40 | 0.48 [0.36, 0.60] | 0.85 [0.73, 0.95] | 0.59 [0.46, 0.71] |
| gemini-3.1-pro-preview + gemini-4-neon | yes | 64 | 41 | 0.64 [0.52, 0.76] | 0.88 [0.77, 0.97] | 0.75 [0.65, 0.85] |
| gpt-4-2023-released + gpt-5-mini | yes | 116 | 49 | 0.42 [0.33, 0.53] | 0.71 [0.58, 0.83] | 0.50 [0.39, 0.62] |
| gpt-4-2023-released + gpt-5.6-sol | yes | 120 | 40 | 0.33 [0.24, 0.43] | 0.70 [0.54, 0.84] | 0.39 [0.27, 0.52] |
| gpt-4-2023-released + gpt-6-astra | yes | 130 | 35 | 0.27 [0.19, 0.36] | 0.71 [0.55, 0.88] | 0.29 [0.17, 0.42] |
| gpt-4-2023-released + gpt-6-luna | yes | 125 | 43 | 0.34 [0.26, 0.43] | 0.65 [0.51, 0.79] | 0.40 [0.28, 0.51] |
| gpt-4-2023-released + gpt-6.1-sol | yes | 124 | 39 | 0.31 [0.23, 0.40] | 0.67 [0.50, 0.82] | 0.36 [0.24, 0.48] |
| gpt-5-mini + gpt-5.6-sol | yes | 97 | 54 | 0.56 [0.45, 0.65] | 0.85 [0.76, 0.94] | 0.66 [0.56, 0.75] |
| gpt-5-mini + gpt-6-astra | yes | 112 | 44 | 0.39 [0.29, 0.49] | 0.86 [0.76, 0.95] | 0.47 [0.35, 0.58] |
| gpt-5-mini + gpt-6-luna | yes | 106 | 53 | 0.50 [0.40, 0.60] | 0.83 [0.73, 0.92] | 0.59 [0.49, 0.69] |
| gpt-5-mini + gpt-6.1-sol | yes | 106 | 48 | 0.45 [0.35, 0.55] | 0.88 [0.77, 0.97] | 0.54 [0.43, 0.65] |
| gpt-5.6-sol + gpt-6-astra | yes | 97 | 54 | 0.56 [0.44, 0.66] | 0.87 [0.79, 0.95] | 0.66 [0.54, 0.75] |
| gpt-5.6-sol + gpt-6-luna | yes | 93 | 61 | 0.66 [0.56, 0.75] | 0.90 [0.83, 0.97] | 0.75 [0.66, 0.83] |
| gpt-5.6-sol + gpt-6.1-sol | yes | 90 | 59 | 0.66 [0.54, 0.76] | 0.90 [0.83, 0.96] | 0.75 [0.65, 0.83] |
| gpt-6-astra + gpt-6-luna | yes | 102 | 57 | 0.56 [0.44, 0.67] | 0.89 [0.80, 0.97] | 0.66 [0.54, 0.76] |
| gpt-6-astra + gpt-6.1-sol | yes | 85 | 69 | 0.81 [0.73, 0.89] | 0.96 [0.90, 1.00] | 0.87 [0.82, 0.93] |
| gpt-6-luna + gpt-6.1-sol | yes | 97 | 60 | 0.62 [0.51, 0.72] | 0.90 [0.81, 0.98] | 0.71 [0.61, 0.80] |
| claude-opus-4-7 + gemini-3.1-pro-preview | no | 82 | 37 | 0.45 [0.34, 0.57] | 0.89 [0.79, 0.97] | 0.57 [0.44, 0.69] |
| claude-opus-4-7 + gemini-4-neon | no | 81 | 35 | 0.43 [0.32, 0.56] | 0.83 [0.71, 0.94] | 0.55 [0.42, 0.68] |
| claude-opus-4-7 + gpt-4-2023-released | no | 106 | 46 | 0.43 [0.32, 0.56] | 0.72 [0.57, 0.85] | 0.53 [0.40, 0.66] |
| claude-opus-4-7 + gpt-5-mini | no | 97 | 46 | 0.47 [0.38, 0.57] | 0.74 [0.60, 0.86] | 0.58 [0.47, 0.68] |
| claude-opus-4-7 + gpt-5.6-sol | no | 99 | 39 | 0.39 [0.29, 0.51] | 0.67 [0.50, 0.81] | 0.49 [0.35, 0.62] |
| claude-opus-4-7 + gpt-6-astra | no | 107 | 36 | 0.34 [0.25, 0.43] | 0.64 [0.47, 0.81] | 0.41 [0.29, 0.53] |
| claude-opus-4-7 + gpt-6-luna | no | 102 | 44 | 0.43 [0.34, 0.54] | 0.68 [0.52, 0.82] | 0.53 [0.41, 0.65] |
| claude-opus-4-7 + gpt-6.1-sol | no | 101 | 40 | 0.40 [0.30, 0.50] | 0.65 [0.50, 0.79] | 0.49 [0.37, 0.61] |
| claude-opus-4-8 + gemini-3.1-pro-preview | no | 79 | 41 | 0.52 [0.40, 0.64] | 0.80 [0.68, 0.91] | 0.64 [0.52, 0.76] |
| claude-opus-4-8 + gemini-4-neon | no | 78 | 39 | 0.50 [0.38, 0.63] | 0.87 [0.77, 0.97] | 0.62 [0.50, 0.75] |
| claude-opus-4-8 + gpt-4-2023-released | no | 112 | 41 | 0.37 [0.27, 0.47] | 0.71 [0.57, 0.84] | 0.45 [0.32, 0.58] |
| claude-opus-4-8 + gpt-5-mini | no | 91 | 53 | 0.58 [0.48, 0.68] | 0.81 [0.72, 0.90] | 0.69 [0.59, 0.78] |
| claude-opus-4-8 + gpt-5.6-sol | no | 90 | 49 | 0.54 [0.44, 0.65] | 0.84 [0.71, 0.94] | 0.65 [0.54, 0.75] |
| claude-opus-4-8 + gpt-6-astra | no | 102 | 42 | 0.41 [0.30, 0.52] | 0.79 [0.66, 0.90] | 0.51 [0.38, 0.62] |
| claude-opus-4-8 + gpt-6-luna | no | 97 | 50 | 0.52 [0.42, 0.61] | 0.84 [0.73, 0.93] | 0.62 [0.53, 0.71] |
| claude-opus-4-8 + gpt-6.1-sol | no | 97 | 45 | 0.46 [0.36, 0.57] | 0.78 [0.65, 0.89] | 0.57 [0.45, 0.67] |
| claude-opus-5 + gemini-3.1-pro-preview | no | 70 | 47 | 0.67 [0.57, 0.78] | 0.79 [0.68, 0.89] | 0.78 [0.69, 0.86] |
| claude-opus-5 + gemini-4-neon | no | 74 | 40 | 0.54 [0.42, 0.68] | 0.90 [0.80, 0.98] | 0.66 [0.54, 0.78] |
| claude-opus-5 + gpt-4-2023-released | no | 106 | 44 | 0.42 [0.31, 0.53] | 0.77 [0.66, 0.88] | 0.52 [0.40, 0.63] |
| claude-opus-5 + gpt-5-mini | no | 89 | 52 | 0.58 [0.48, 0.70] | 0.85 [0.75, 0.94] | 0.69 [0.59, 0.79] |
| claude-opus-5 + gpt-5.6-sol | no | 90 | 46 | 0.51 [0.40, 0.63] | 0.89 [0.78, 0.98] | 0.62 [0.50, 0.73] |
| claude-opus-5 + gpt-6-astra | no | 97 | 44 | 0.45 [0.34, 0.57] | 0.82 [0.69, 0.93] | 0.56 [0.44, 0.67] |
| claude-opus-5 + gpt-6-luna | no | 92 | 52 | 0.57 [0.46, 0.67] | 0.85 [0.74, 0.94] | 0.68 [0.58, 0.77] |
| claude-opus-5 + gpt-6.1-sol | no | 93 | 46 | 0.49 [0.39, 0.60] | 0.83 [0.70, 0.93] | 0.60 [0.50, 0.70] |
| claude-opus-5-5 + gemini-3.1-pro-preview | no | 73 | 44 | 0.60 [0.47, 0.73] | 0.86 [0.75, 0.95] | 0.72 [0.60, 0.83] |
| claude-opus-5-5 + gemini-4-neon | no | 68 | 46 | 0.68 [0.55, 0.80] | 0.93 [0.86, 1.00] | 0.78 [0.68, 0.88] |
| claude-opus-5-5 + gpt-4-2023-released | no | 110 | 40 | 0.36 [0.27, 0.47] | 0.78 [0.64, 0.89] | 0.45 [0.33, 0.57] |
| claude-opus-5-5 + gpt-5-mini | no | 91 | 50 | 0.55 [0.45, 0.66] | 0.80 [0.68, 0.91] | 0.66 [0.56, 0.76] |
| claude-opus-5-5 + gpt-5.6-sol | no | 84 | 52 | 0.62 [0.49, 0.76] | 0.87 [0.77, 0.95] | 0.73 [0.60, 0.84] |
| claude-opus-5-5 + gpt-6-astra | no | 94 | 47 | 0.50 [0.39, 0.61] | 0.83 [0.71, 0.93] | 0.61 [0.50, 0.71] |
| claude-opus-5-5 + gpt-6-luna | no | 95 | 49 | 0.52 [0.42, 0.62] | 0.86 [0.76, 0.94] | 0.63 [0.53, 0.73] |
| claude-opus-5-5 + gpt-6.1-sol | no | 90 | 49 | 0.54 [0.44, 0.65] | 0.82 [0.71, 0.91] | 0.66 [0.55, 0.76] |
| claude-sonnet-4-6 + gemini-3.1-pro-preview | no | 81 | 34 | 0.42 [0.31, 0.53] | 0.88 [0.75, 0.97] | 0.53 [0.41, 0.65] |
| claude-sonnet-4-6 + gemini-4-neon | no | 79 | 33 | 0.42 [0.30, 0.54] | 0.88 [0.76, 0.97] | 0.53 [0.40, 0.66] |
| claude-sonnet-4-6 + gpt-4-2023-released | no | 104 | 44 | 0.42 [0.33, 0.52] | 0.68 [0.55, 0.81] | 0.53 [0.42, 0.64] |
| claude-sonnet-4-6 + gpt-5-mini | no | 95 | 44 | 0.46 [0.37, 0.56] | 0.75 [0.60, 0.88] | 0.57 [0.47, 0.67] |
| claude-sonnet-4-6 + gpt-5.6-sol | no | 96 | 38 | 0.40 [0.28, 0.52] | 0.74 [0.58, 0.88] | 0.49 [0.35, 0.63] |
| claude-sonnet-4-6 + gpt-6-astra | no | 105 | 34 | 0.32 [0.23, 0.43] | 0.62 [0.44, 0.79] | 0.40 [0.27, 0.53] |
| claude-sonnet-4-6 + gpt-6-luna | no | 101 | 41 | 0.41 [0.30, 0.51] | 0.71 [0.55, 0.85] | 0.51 [0.38, 0.62] |
| claude-sonnet-4-6 + gpt-6.1-sol | no | 100 | 37 | 0.37 [0.27, 0.47] | 0.62 [0.45, 0.79] | 0.46 [0.34, 0.58] |
| gemini-3.1-pro-preview + gpt-4-2023-released | no | 102 | 39 | 0.38 [0.29, 0.48] | 0.87 [0.75, 0.97] | 0.49 [0.38, 0.60] |
| gemini-3.1-pro-preview + gpt-5-mini | no | 90 | 42 | 0.47 [0.36, 0.58] | 0.71 [0.57, 0.85] | 0.59 [0.47, 0.70] |
| gemini-3.1-pro-preview + gpt-5.6-sol | no | 85 | 42 | 0.49 [0.38, 0.61] | 0.71 [0.56, 0.85] | 0.62 [0.50, 0.73] |
| gemini-3.1-pro-preview + gpt-6-astra | no | 92 | 40 | 0.43 [0.33, 0.54] | 0.65 [0.48, 0.81] | 0.55 [0.45, 0.66] |
| gemini-3.1-pro-preview + gpt-6-luna | no | 91 | 44 | 0.48 [0.38, 0.59] | 0.66 [0.51, 0.80] | 0.61 [0.51, 0.71] |
| gemini-3.1-pro-preview + gpt-6.1-sol | no | 88 | 42 | 0.48 [0.38, 0.58] | 0.60 [0.44, 0.76] | 0.60 [0.50, 0.69] |
| gemini-4-neon + gpt-4-2023-released | no | 105 | 33 | 0.31 [0.22, 0.42] | 0.82 [0.68, 0.94] | 0.41 [0.29, 0.54] |
| gemini-4-neon + gpt-5-mini | no | 91 | 38 | 0.42 [0.31, 0.53] | 0.84 [0.72, 0.95] | 0.54 [0.42, 0.66] |
| gemini-4-neon + gpt-5.6-sol | no | 82 | 42 | 0.51 [0.38, 0.65] | 0.81 [0.67, 0.93] | 0.64 [0.52, 0.75] |
| gemini-4-neon + gpt-6-astra | no | 90 | 39 | 0.43 [0.32, 0.56] | 0.74 [0.60, 0.88] | 0.56 [0.43, 0.68] |
| gemini-4-neon + gpt-6-luna | no | 92 | 40 | 0.43 [0.32, 0.56] | 0.70 [0.57, 0.83] | 0.56 [0.44, 0.68] |
| gemini-4-neon + gpt-6.1-sol | no | 85 | 42 | 0.49 [0.38, 0.62] | 0.71 [0.57, 0.85] | 0.62 [0.51, 0.73] |

## Pre-registered hypotheses (PLAN_FULL.md)

H1, open-ended judging is no less correlated than fixed-form: N_eff 1.61 [1.48, 1.78] against Kohli's upper value 2.48. Outcome: supported: the whole interval is at or below Kohli's upper value 2.48. Within difficulty strata: N_eff 1.63 [1.48, 1.81], interval at or below 2.48.

H2, cross-family pairs share fewer mistakes: same-minus-cross both-wrong gap 0.05 [0.02, 0.08], threshold 0.10. Outcome: no practically relevant gap: the whole interval lies within +/-threshold (excludes zero). Within difficulty strata, phi gap 0.03 [0.00, 0.06]: no practically relevant gap: the whole interval lies within +/-threshold (excludes zero).

## Item difficulty

Primary control: phi computed within 16 strata (category x turn), pooled over strata. 0 pairs have an undefined within-stratum phi.

| Quantity | Value [95% CI] |
|---|---|
| Mean within-stratum phi, all pairs | 0.58 [0.51, 0.65] |
| Same family | 0.61 [0.54, 0.66] |
| Cross family | 0.57 [0.50, 0.64] |
| Same minus cross | 0.03 [0.00, 0.06] |
| N_eff, Kish, within strata | 1.63 [1.48, 1.81] |
| N_eff if every pair were like same-family pairs | 1.57 [1.45, 1.74] |
| N_eff if every pair were like cross-family pairs | 1.65 [1.50, 1.85] |

Shared mistakes within each stratum (question-group bootstrap within the stratum's items):

| Stratum | Items | Errors per judge, min to max | Both wrong, same | Both wrong, cross | Same minus cross | Phi, same minus cross | N_eff |
|---|---|---|---|---|---|---|---|
| turn: turn 1 | 218 | 24 to 39 | 0.52 [0.43, 0.61] | 0.49 [0.39, 0.59] | 0.03 [-0.01, 0.07] | 0.02 [-0.02, 0.05] | 1.57 [1.39, 1.82] |
| turn: turn 2 | 228 | 22 to 48 | 0.52 [0.45, 0.60] | 0.45 [0.37, 0.53] | 0.07 [0.03, 0.11] | 0.04 [0.00, 0.09] | 1.64 [1.48, 1.86] |
| expert_votes: 2 experts | 345 | 44 to 70 | 0.52 [0.46, 0.59] | 0.47 [0.40, 0.54] | 0.05 [0.01, 0.09] | 0.04 [0.00, 0.08] | 1.62 [1.47, 1.81] |
| expert_votes: 3 or more experts | 101 | 7 to 24 | 0.52 [0.38, 0.64] | 0.50 [0.33, 0.63] | 0.03 [-0.03, 0.08] | 0.01 [-0.04, 0.06] | 1.54 [1.34, 1.97] |
| reference_prompt: with reference answer (math, reasoning, coding) | 171 | 21 to 48 | 0.56 [0.48, 0.63] | 0.48 [0.38, 0.59] | 0.07 [0.02, 0.13] | 0.05 [0.00, 0.10] | 1.60 [1.42, 1.86] |
| reference_prompt: without reference answer | 275 | 29 to 46 | 0.49 [0.40, 0.58] | 0.46 [0.38, 0.56] | 0.03 [-0.01, 0.07] | 0.02 [-0.02, 0.06] | 1.62 [1.43, 1.87] |
| category: coding | 56 | 7 to 15 | 0.65 [0.53, 0.75] | 0.60 [0.43, 0.74] | 0.05 [-0.03, 0.13] | 0.01 [-0.04, 0.07] | 1.38 [1.23, 1.62] |
| category: extraction | 57 | 3 to 7 | 0.48 [0.12, 0.73] | 0.43 [0.17, 0.64] | 0.05 [-0.08, 0.13] | 0.05 [-0.10, 0.14] | 1.67 [1.09, 2.87] |
| category: humanities | 54 | 3 to 7 | 0.64 [0.00, 0.84] | 0.60 [0.00, 0.78] | 0.04 [-0.09, 0.07] | 0.03 [-0.07, 0.05] | 1.32 [1.13, 1.66] |
| category: math | 54 | 7 to 18 | 0.54 [0.37, 0.73] | 0.49 [0.28, 0.71] | 0.05 [-0.01, 0.12] | 0.03 [-0.01, 0.10] | 1.61 [1.24, 2.33] |
| category: reasoning | 61 | 4 to 18 | 0.51 [0.39, 0.57] | 0.38 [0.26, 0.54] | 0.12 [-0.03, 0.20] | 0.11 [-0.02, 0.22] | 1.82 [1.47, 2.28] |
| category: roleplay | 59 | 1 to 9 | 0.36 [0.14, 0.68] | 0.27 [0.06, 0.58] | 0.09 [0.01, 0.21] | 0.06 [-0.02, 0.15] | 2.10 [1.29, 4.92] |
| category: stem | 64 | 10 to 18 | 0.52 [0.38, 0.69] | 0.55 [0.42, 0.70] | -0.03 [-0.06, 0.01] | -0.04 [-0.08, 0.00] | 1.52 [1.28, 1.92] |
| category: writing | 41 | 6 to 10 | 0.50 [0.33, 0.71] | 0.46 [0.33, 0.73] | 0.04 [-0.07, 0.13] | 0.05 [-0.07, 0.15] | 1.77 [1.24, 2.53] |

Item-conditioned test (secondary): of all pairs of judges wrong on the same item, 0.361 are same-family pairs. With each item's number of erring judges and each judge's number of errors held fixed (2000 curveball draws over 157 items where some but not all judges are wrong), the expected share is 0.356 [0.350, 0.362]; one-sided p = 0.0660.

## Family mix

| Panel | N_eff [95% CI] |
|---|---|
| Anthropic only (5 judges) | 1.38 [1.28, 1.51] |
| Google only (2 judges) | 1.14 [1.08, 1.21] |
| OpenAI only (6 judges) | 1.55 [1.43, 1.71] |
| 3 judges at the same-family mean phi | 1.35 [1.28, 1.43] |
| 3 judges at the cross-family mean phi | 1.39 [1.31, 1.48] |

## Answer order

| Judge | Items whose verdict changed with the order | Rate [95% CI] | First shown both times | Second shown both times | Wrong verdicts | Wrong because the order changed the verdict | Share [95% CI] |
|---|---|---|---|---|---|---|---|
| claude-opus-4-7 | 33 of 446 | 0.07 [0.05, 0.10] | 6 | 7 | 65 | 27 | 0.42 [0.28, 0.55] |
| claude-opus-4-8 | 20 of 446 | 0.04 [0.03, 0.06] | 5 | 10 | 66 | 12 | 0.18 [0.09, 0.29] |
| claude-opus-5 | 24 of 446 | 0.05 [0.03, 0.08] | 4 | 1 | 63 | 10 | 0.16 [0.07, 0.26] |
| claude-opus-5-5 | 16 of 446 | 0.04 [0.02, 0.05] | 5 | 2 | 63 | 9 | 0.14 [0.06, 0.24] |
| claude-sonnet-4-6 | 42 of 446 | 0.09 [0.06, 0.13] | 10 | 11 | 61 | 26 | 0.43 [0.29, 0.56] |
| gemini-3.1-pro-preview | 14 of 446 | 0.03 [0.02, 0.05] | 4 | 3 | 54 | 9 | 0.17 [0.08, 0.26] |
| gemini-4-neon | 10 of 446 | 0.02 [0.01, 0.04] | 2 | 3 | 51 | 6 | 0.12 [0.04, 0.20] |
| gpt-5-mini | 33 of 446 | 0.07 [0.05, 0.10] | 9 | 6 | 78 | 21 | 0.27 [0.17, 0.38] |
| gpt-5.6-sol | 16 of 446 | 0.04 [0.02, 0.05] | 4 | 5 | 73 | 8 | 0.11 [0.05, 0.18] |
| gpt-6-astra | 19 of 446 | 0.04 [0.03, 0.06] | 0 | 10 | 78 | 12 | 0.15 [0.08, 0.24] |
| gpt-6-luna | 34 of 446 | 0.08 [0.05, 0.10] | 14 | 8 | 81 | 19 | 0.23 [0.14, 0.33] |
| gpt-6.1-sol | 16 of 446 | 0.04 [0.02, 0.05] | 1 | 7 | 76 | 8 | 0.11 [0.04, 0.18] |

## Answer length

Longer means more characters in the answer to the judged turn; 10 items have answers of equal length. Among the consensus labels that name a winner, 0.75 [0.68, 0.81] pick the longer answer. Over all judges, 0.35 [0.24, 0.45] of wrong verdicts pick the longer answer (a wrong tie counts as not picking it). Added after the run: among the 309 verdicts that name the other answer than the consensus winner, 0.36 [0.21, 0.52] pick the longer one; among the 320 verdicts that name a winner where the consensus is a tie, 0.62 [0.45, 0.79] do.

| Judge | Wrong verdicts | Wrong and name a winner | Wrong and pick the longer answer | Share of wrong [95% CI] | Wins that pick the longer answer [95% CI] |
|---|---|---|---|---|---|
| claude-opus-4-7 | 65 | 29 | 16 | 0.25 [0.14, 0.37] | 0.73 [0.66, 0.80] |
| claude-opus-4-8 | 66 | 52 | 28 | 0.42 [0.28, 0.57] | 0.73 [0.66, 0.79] |
| claude-opus-5 | 63 | 49 | 25 | 0.40 [0.26, 0.54] | 0.72 [0.66, 0.79] |
| claude-opus-5-5 | 63 | 51 | 27 | 0.43 [0.30, 0.57] | 0.72 [0.66, 0.78] |
| claude-sonnet-4-6 | 61 | 31 | 16 | 0.26 [0.15, 0.38] | 0.73 [0.66, 0.80] |
| gemini-3.1-pro-preview | 54 | 35 | 19 | 0.35 [0.21, 0.50] | 0.73 [0.66, 0.80] |
| gemini-4-neon | 51 | 37 | 22 | 0.43 [0.29, 0.58] | 0.73 [0.67, 0.80] |
| gpt-4-2023-released | 87 | 42 | 26 | 0.30 [0.19, 0.42] | 0.74 [0.67, 0.80] |
| gpt-5-mini | 78 | 55 | 33 | 0.42 [0.30, 0.55] | 0.74 [0.67, 0.80] |
| gpt-5.6-sol | 73 | 62 | 29 | 0.40 [0.27, 0.52] | 0.70 [0.64, 0.76] |
| gpt-6-astra | 78 | 63 | 23 | 0.29 [0.18, 0.41] | 0.68 [0.61, 0.75] |
| gpt-6-luna | 81 | 59 | 24 | 0.30 [0.18, 0.42] | 0.69 [0.63, 0.75] |
| gpt-6.1-sol | 76 | 64 | 24 | 0.32 [0.20, 0.44] | 0.68 [0.62, 0.74] |
