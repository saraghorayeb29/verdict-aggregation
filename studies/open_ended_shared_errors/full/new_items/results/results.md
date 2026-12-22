# Shared mistakes among LLM judges on MT-bench consensus items

396 items in 78 question groups, 13 judges. 0 of 396 sampled items were left out because some judge had no verdict. Intervals are 95% percentile intervals over 10000 bootstrap draws (seed 20261222) that resample question groups, except where marked.

## Accuracy against the expert consensus

| Judge | Family | Items | Accuracy [95% CI] |
|---|---|---|---|
| gemini-4-neon | Google | 396 | 0.88 [0.84, 0.91] |
| gemini-3.1-pro-preview | Google | 396 | 0.87 [0.83, 0.91] |
| claude-sonnet-4-6 | Anthropic | 396 | 0.86 [0.83, 0.89] |
| claude-opus-4-7 | Anthropic | 396 | 0.86 [0.82, 0.89] |
| claude-opus-5 | Anthropic | 396 | 0.86 [0.82, 0.89] |
| claude-opus-5-5 | Anthropic | 396 | 0.85 [0.82, 0.89] |
| claude-opus-4-8 | Anthropic | 396 | 0.85 [0.81, 0.88] |
| gpt-5.6-sol | OpenAI | 396 | 0.83 [0.78, 0.86] |
| gpt-5-mini | OpenAI | 396 | 0.82 [0.78, 0.86] |
| gpt-6-astra | OpenAI | 396 | 0.82 [0.78, 0.87] |
| gpt-6.1-sol | OpenAI | 396 | 0.82 [0.78, 0.86] |
| gpt-6-luna | OpenAI | 396 | 0.82 [0.77, 0.86] |
| gpt-4-2023-released | OpenAI | 396 | 0.80 [0.76, 0.85] |

Majority vote of all judges: 0.88 (a tied vote counts as a fraction). Best single judge: gemini-4-neon 0.88. All judges wrong on 12 items, all right on 247.

## Same-family against cross-family pairs

Means over 26 same-family and 52 cross-family pairs; a pair whose rate is undefined in a draw is left out of that draw's mean.

| Measure | Same family | Cross family | Same minus cross |
|---|---|---|---|
| Both wrong, among items where either is wrong | 0.53 [0.47, 0.60] | 0.48 [0.41, 0.55] | 0.05 [0.02, 0.09] |
| Same wrong label, among items where both are wrong | 0.82 [0.77, 0.88] | 0.77 [0.70, 0.83] | 0.05 [0.01, 0.10] |
| Phi correlation of error vectors | 0.62 [0.56, 0.69] | 0.59 [0.52, 0.66] | 0.03 [0.00, 0.07] |

## Effective number of judges

Kish formula on the mean pairwise phi of binary error vectors, as in Kohli (2026), section 3.3. 0 pairs have an undefined phi (a judge with no errors or no correct answers) and are left out of the mean.

| Quantity | Value [95% CI] |
|---|---|
| Judges | 13 |
| Mean pairwise phi | 0.60 [0.53, 0.67] |
| N_eff, Kish, item bootstrap as in Kohli (2026) | 1.58 [1.46, 1.74] |
| N_eff, Kish, question-group bootstrap | 1.58 [1.45, 1.76] |
| N_eff, eigenvalue (point estimate only, as in Kohli) | 1.57 |
| N_eff if every pair were as correlated as same-family pairs | 1.53 [1.41, 1.69] |
| N_eff if every pair were as correlated as cross-family pairs | 1.61 [1.46, 1.80] |
| Difference, cross minus same | 0.08 [0.01, 0.17] |
| N_eff, best judge of each family (claude-sonnet-4-6, gemini-4-neon, gpt-5.6-sol) | 1.40 [1.28, 1.55] |

## Decision rule

Same-minus-cross gap in the both-wrong rate: 0.05 [0.02, 0.09]. Rule: the whole interval lies within +/-0.10: no practically relevant family gap; do not scale up.

## Every pair

| Judges | Same family | Either wrong | Both wrong | Both-wrong rate | Same wrong label | Phi |
|---|---|---|---|---|---|---|
| claude-opus-4-7 + claude-opus-4-8 | yes | 78 | 39 | 0.50 [0.38, 0.63] | 0.77 [0.62, 0.90] | 0.61 [0.48, 0.73] |
| claude-opus-4-7 + claude-opus-5 | yes | 74 | 40 | 0.54 [0.42, 0.67] | 0.75 [0.61, 0.88] | 0.65 [0.53, 0.77] |
| claude-opus-4-7 + claude-opus-5-5 | yes | 77 | 38 | 0.49 [0.37, 0.63] | 0.79 [0.66, 0.91] | 0.60 [0.47, 0.73] |
| claude-opus-4-7 + claude-sonnet-4-6 | yes | 72 | 39 | 0.54 [0.42, 0.67] | 0.82 [0.69, 0.93] | 0.65 [0.53, 0.77] |
| claude-opus-4-8 + claude-opus-5 | yes | 69 | 48 | 0.70 [0.57, 0.82] | 0.92 [0.81, 1.00] | 0.79 [0.68, 0.88] |
| claude-opus-4-8 + claude-opus-5-5 | yes | 75 | 43 | 0.57 [0.45, 0.70] | 0.91 [0.81, 0.98] | 0.68 [0.56, 0.79] |
| claude-opus-4-8 + claude-sonnet-4-6 | yes | 76 | 38 | 0.50 [0.38, 0.62] | 0.84 [0.71, 0.95] | 0.61 [0.49, 0.73] |
| claude-opus-5 + claude-opus-5-5 | yes | 69 | 46 | 0.67 [0.54, 0.80] | 0.89 [0.80, 0.97] | 0.77 [0.65, 0.87] |
| claude-opus-5 + claude-sonnet-4-6 | yes | 71 | 40 | 0.56 [0.45, 0.68] | 0.82 [0.70, 0.94] | 0.68 [0.56, 0.78] |
| claude-opus-5-5 + claude-sonnet-4-6 | yes | 75 | 37 | 0.49 [0.37, 0.62] | 0.84 [0.71, 0.95] | 0.61 [0.47, 0.73] |
| gemini-3.1-pro-preview + gemini-4-neon | yes | 61 | 38 | 0.62 [0.49, 0.75] | 0.87 [0.75, 0.97] | 0.73 [0.62, 0.83] |
| gpt-4-2023-released + gpt-5-mini | yes | 104 | 44 | 0.42 [0.32, 0.53] | 0.73 [0.58, 0.85] | 0.50 [0.38, 0.63] |
| gpt-4-2023-released + gpt-5.6-sol | yes | 110 | 37 | 0.34 [0.24, 0.44] | 0.70 [0.54, 0.85] | 0.39 [0.26, 0.53] |
| gpt-4-2023-released + gpt-6-astra | yes | 117 | 31 | 0.26 [0.18, 0.36] | 0.68 [0.48, 0.86] | 0.29 [0.15, 0.42] |
| gpt-4-2023-released + gpt-6-luna | yes | 112 | 38 | 0.34 [0.25, 0.43] | 0.63 [0.47, 0.79] | 0.39 [0.28, 0.50] |
| gpt-4-2023-released + gpt-6.1-sol | yes | 113 | 36 | 0.32 [0.23, 0.42] | 0.64 [0.45, 0.81] | 0.36 [0.23, 0.49] |
| gpt-5-mini + gpt-5.6-sol | yes | 88 | 51 | 0.58 [0.48, 0.68] | 0.84 [0.74, 0.94] | 0.68 [0.58, 0.76] |
| gpt-5-mini + gpt-6-astra | yes | 99 | 41 | 0.41 [0.31, 0.52] | 0.85 [0.74, 0.95] | 0.50 [0.37, 0.61] |
| gpt-5-mini + gpt-6-luna | yes | 95 | 47 | 0.49 [0.39, 0.59] | 0.85 [0.76, 0.94] | 0.59 [0.48, 0.69] |
| gpt-5-mini + gpt-6.1-sol | yes | 95 | 46 | 0.48 [0.38, 0.59] | 0.87 [0.76, 0.97] | 0.58 [0.46, 0.68] |
| gpt-5.6-sol + gpt-6-astra | yes | 87 | 52 | 0.60 [0.49, 0.70] | 0.87 [0.77, 0.95] | 0.69 [0.59, 0.78] |
| gpt-5.6-sol + gpt-6-luna | yes | 84 | 57 | 0.68 [0.58, 0.77] | 0.89 [0.82, 0.96] | 0.77 [0.68, 0.85] |
| gpt-5.6-sol + gpt-6.1-sol | yes | 83 | 57 | 0.69 [0.58, 0.79] | 0.89 [0.82, 0.96] | 0.77 [0.68, 0.85] |
| gpt-6-astra + gpt-6-luna | yes | 89 | 53 | 0.60 [0.48, 0.71] | 0.89 [0.79, 0.96] | 0.69 [0.58, 0.79] |
| gpt-6-astra + gpt-6.1-sol | yes | 77 | 64 | 0.83 [0.75, 0.90] | 0.95 [0.89, 1.00] | 0.89 [0.83, 0.94] |
| gpt-6-luna + gpt-6.1-sol | yes | 86 | 57 | 0.66 [0.55, 0.77] | 0.89 [0.80, 0.98] | 0.75 [0.65, 0.84] |
| claude-opus-4-7 + gemini-3.1-pro-preview | no | 73 | 35 | 0.48 [0.36, 0.60] | 0.89 [0.78, 0.97] | 0.59 [0.47, 0.71] |
| claude-opus-4-7 + gemini-4-neon | no | 72 | 33 | 0.46 [0.33, 0.60] | 0.82 [0.69, 0.94] | 0.58 [0.44, 0.71] |
| claude-opus-4-7 + gpt-4-2023-released | no | 93 | 42 | 0.45 [0.33, 0.58] | 0.71 [0.56, 0.85] | 0.56 [0.42, 0.69] |
| claude-opus-4-7 + gpt-5-mini | no | 86 | 41 | 0.48 [0.38, 0.58] | 0.73 [0.58, 0.86] | 0.58 [0.47, 0.69] |
| claude-opus-4-7 + gpt-5.6-sol | no | 89 | 37 | 0.42 [0.30, 0.54] | 0.65 [0.47, 0.81] | 0.51 [0.38, 0.65] |
| claude-opus-4-7 + gpt-6-astra | no | 93 | 34 | 0.37 [0.27, 0.47] | 0.62 [0.44, 0.79] | 0.45 [0.32, 0.57] |
| claude-opus-4-7 + gpt-6-luna | no | 90 | 39 | 0.43 [0.33, 0.54] | 0.64 [0.47, 0.80] | 0.53 [0.41, 0.65] |
| claude-opus-4-7 + gpt-6.1-sol | no | 89 | 39 | 0.44 [0.34, 0.55] | 0.64 [0.49, 0.79] | 0.54 [0.42, 0.66] |
| claude-opus-4-8 + gemini-3.1-pro-preview | no | 73 | 38 | 0.52 [0.40, 0.65] | 0.82 [0.69, 0.93] | 0.64 [0.51, 0.75] |
| claude-opus-4-8 + gemini-4-neon | no | 72 | 36 | 0.50 [0.38, 0.63] | 0.89 [0.78, 0.97] | 0.62 [0.49, 0.74] |
| claude-opus-4-8 + gpt-4-2023-released | no | 101 | 37 | 0.37 [0.26, 0.49] | 0.70 [0.56, 0.84] | 0.45 [0.30, 0.59] |
| claude-opus-4-8 + gpt-5-mini | no | 82 | 48 | 0.59 [0.48, 0.69] | 0.79 [0.68, 0.90] | 0.69 [0.59, 0.79] |
| claude-opus-4-8 + gpt-5.6-sol | no | 83 | 46 | 0.55 [0.44, 0.67] | 0.83 [0.69, 0.94] | 0.66 [0.54, 0.77] |
| claude-opus-4-8 + gpt-6-astra | no | 92 | 38 | 0.41 [0.30, 0.52] | 0.76 [0.62, 0.89] | 0.51 [0.37, 0.62] |
| claude-opus-4-8 + gpt-6-luna | no | 87 | 45 | 0.52 [0.42, 0.61] | 0.82 [0.70, 0.93] | 0.62 [0.52, 0.71] |
| claude-opus-4-8 + gpt-6.1-sol | no | 89 | 42 | 0.47 [0.37, 0.58] | 0.76 [0.63, 0.88] | 0.57 [0.46, 0.68] |
| claude-opus-5 + gemini-3.1-pro-preview | no | 64 | 44 | 0.69 [0.58, 0.80] | 0.80 [0.68, 0.91] | 0.79 [0.69, 0.87] |
| claude-opus-5 + gemini-4-neon | no | 68 | 37 | 0.54 [0.42, 0.68] | 0.92 [0.82, 1.00] | 0.66 [0.53, 0.78] |
| claude-opus-5 + gpt-4-2023-released | no | 96 | 39 | 0.41 [0.30, 0.52] | 0.77 [0.64, 0.89] | 0.50 [0.37, 0.63] |
| claude-opus-5 + gpt-5-mini | no | 80 | 47 | 0.59 [0.47, 0.70] | 0.85 [0.75, 0.94] | 0.70 [0.58, 0.80] |
| claude-opus-5 + gpt-5.6-sol | no | 83 | 43 | 0.52 [0.39, 0.65] | 0.88 [0.76, 0.98] | 0.63 [0.49, 0.75] |
| claude-opus-5 + gpt-6-astra | no | 87 | 40 | 0.46 [0.35, 0.57] | 0.80 [0.67, 0.92] | 0.56 [0.44, 0.68] |
| claude-opus-5 + gpt-6-luna | no | 83 | 46 | 0.55 [0.45, 0.66] | 0.83 [0.71, 0.93] | 0.66 [0.57, 0.76] |
| claude-opus-5 + gpt-6.1-sol | no | 85 | 43 | 0.51 [0.40, 0.62] | 0.81 [0.68, 0.93] | 0.61 [0.51, 0.72] |
| claude-opus-5-5 + gemini-3.1-pro-preview | no | 67 | 42 | 0.63 [0.50, 0.75] | 0.86 [0.74, 0.95] | 0.74 [0.62, 0.84] |
| claude-opus-5-5 + gemini-4-neon | no | 62 | 44 | 0.71 [0.58, 0.83] | 0.93 [0.85, 1.00] | 0.81 [0.71, 0.89] |
| claude-opus-5-5 + gpt-4-2023-released | no | 101 | 35 | 0.35 [0.25, 0.46] | 0.77 [0.62, 0.90] | 0.42 [0.29, 0.55] |
| claude-opus-5-5 + gpt-5-mini | no | 82 | 46 | 0.56 [0.45, 0.68] | 0.78 [0.65, 0.90] | 0.67 [0.55, 0.77] |
| claude-opus-5-5 + gpt-5.6-sol | no | 78 | 49 | 0.63 [0.48, 0.78] | 0.86 [0.75, 0.95] | 0.73 [0.60, 0.85] |
| claude-opus-5-5 + gpt-6-astra | no | 84 | 44 | 0.52 [0.41, 0.64] | 0.82 [0.69, 0.93] | 0.63 [0.52, 0.74] |
| claude-opus-5-5 + gpt-6-luna | no | 85 | 45 | 0.53 [0.43, 0.64] | 0.84 [0.74, 0.94] | 0.64 [0.53, 0.74] |
| claude-opus-5-5 + gpt-6.1-sol | no | 82 | 47 | 0.57 [0.45, 0.70] | 0.81 [0.69, 0.91] | 0.68 [0.56, 0.79] |
| claude-sonnet-4-6 + gemini-3.1-pro-preview | no | 73 | 32 | 0.44 [0.33, 0.55] | 0.88 [0.74, 0.97] | 0.55 [0.42, 0.67] |
| claude-sonnet-4-6 + gemini-4-neon | no | 71 | 31 | 0.44 [0.31, 0.57] | 0.87 [0.75, 0.97] | 0.55 [0.41, 0.69] |
| claude-sonnet-4-6 + gpt-4-2023-released | no | 92 | 40 | 0.43 [0.33, 0.55] | 0.70 [0.56, 0.83] | 0.54 [0.43, 0.66] |
| claude-sonnet-4-6 + gpt-5-mini | no | 84 | 40 | 0.48 [0.38, 0.58] | 0.72 [0.56, 0.87] | 0.59 [0.48, 0.69] |
| claude-sonnet-4-6 + gpt-5.6-sol | no | 88 | 35 | 0.40 [0.28, 0.53] | 0.71 [0.55, 0.87] | 0.50 [0.35, 0.64] |
| claude-sonnet-4-6 + gpt-6-astra | no | 92 | 32 | 0.35 [0.24, 0.46] | 0.59 [0.40, 0.78] | 0.43 [0.30, 0.57] |
| claude-sonnet-4-6 + gpt-6-luna | no | 90 | 36 | 0.40 [0.30, 0.51] | 0.69 [0.53, 0.85] | 0.50 [0.37, 0.62] |
| claude-sonnet-4-6 + gpt-6.1-sol | no | 89 | 36 | 0.40 [0.30, 0.52] | 0.61 [0.43, 0.79] | 0.50 [0.37, 0.63] |
| gemini-3.1-pro-preview + gpt-4-2023-released | no | 92 | 37 | 0.40 [0.30, 0.51] | 0.86 [0.74, 0.97] | 0.51 [0.39, 0.63] |
| gemini-3.1-pro-preview + gpt-5-mini | no | 81 | 40 | 0.49 [0.39, 0.61] | 0.70 [0.55, 0.84] | 0.61 [0.50, 0.72] |
| gemini-3.1-pro-preview + gpt-5.6-sol | no | 79 | 41 | 0.52 [0.40, 0.63] | 0.71 [0.55, 0.85] | 0.64 [0.53, 0.74] |
| gemini-3.1-pro-preview + gpt-6-astra | no | 84 | 37 | 0.44 [0.34, 0.54] | 0.65 [0.47, 0.82] | 0.55 [0.44, 0.66] |
| gemini-3.1-pro-preview + gpt-6-luna | no | 82 | 41 | 0.50 [0.39, 0.62] | 0.66 [0.50, 0.81] | 0.62 [0.51, 0.73] |
| gemini-3.1-pro-preview + gpt-6.1-sol | no | 82 | 40 | 0.49 [0.38, 0.59] | 0.60 [0.44, 0.77] | 0.61 [0.50, 0.70] |
| gemini-4-neon + gpt-4-2023-released | no | 95 | 31 | 0.33 [0.23, 0.44] | 0.81 [0.66, 0.94] | 0.42 [0.28, 0.55] |
| gemini-4-neon + gpt-5-mini | no | 82 | 36 | 0.44 [0.33, 0.56] | 0.83 [0.70, 0.94] | 0.56 [0.44, 0.68] |
| gemini-4-neon + gpt-5.6-sol | no | 76 | 41 | 0.54 [0.41, 0.67] | 0.80 [0.66, 0.93] | 0.67 [0.55, 0.77] |
| gemini-4-neon + gpt-6-astra | no | 82 | 36 | 0.44 [0.32, 0.56] | 0.75 [0.59, 0.89] | 0.56 [0.43, 0.68] |
| gemini-4-neon + gpt-6-luna | no | 83 | 37 | 0.45 [0.33, 0.57] | 0.70 [0.56, 0.85] | 0.57 [0.45, 0.68] |
| gemini-4-neon + gpt-6.1-sol | no | 79 | 40 | 0.51 [0.38, 0.63] | 0.72 [0.58, 0.86] | 0.63 [0.52, 0.74] |

## Pre-registered hypotheses (PLAN_FULL.md)

H1, open-ended judging is no less correlated than fixed-form: N_eff 1.58 [1.45, 1.76] against Kohli's upper value 2.48. Outcome: supported: the whole interval is at or below Kohli's upper value 2.48. Within difficulty strata: N_eff 1.61 [1.46, 1.80], interval at or below 2.48.

H2, cross-family pairs share fewer mistakes: same-minus-cross both-wrong gap 0.05 [0.02, 0.09], threshold 0.10. Outcome: no practically relevant gap: the whole interval lies within +/-threshold (excludes zero). Within difficulty strata, phi gap 0.04 [0.00, 0.07]: no practically relevant gap: the whole interval lies within +/-threshold (excludes zero).

## Item difficulty

Primary control: phi computed within 16 strata (category x turn), pooled over strata. 0 pairs have an undefined within-stratum phi.

| Quantity | Value [95% CI] |
|---|---|
| Mean within-stratum phi, all pairs | 0.59 [0.52, 0.66] |
| Same family | 0.61 [0.54, 0.68] |
| Cross family | 0.58 [0.50, 0.65] |
| Same minus cross | 0.04 [0.00, 0.07] |
| N_eff, Kish, within strata | 1.61 [1.46, 1.80] |
| N_eff if every pair were like same-family pairs | 1.55 [1.42, 1.73] |
| N_eff if every pair were like cross-family pairs | 1.63 [1.48, 1.85] |

Shared mistakes within each stratum (question-group bootstrap within the stratum's items):

| Stratum | Items | Errors per judge, min to max | Both wrong, same | Both wrong, cross | Same minus cross | Phi, same minus cross | N_eff |
|---|---|---|---|---|---|---|---|
| turn: turn 1 | 189 | 21 to 36 | 0.54 [0.45, 0.64] | 0.51 [0.40, 0.62] | 0.04 [-0.00, 0.08] | 0.02 [-0.01, 0.06] | 1.53 [1.35, 1.77] |
| turn: turn 2 | 207 | 21 to 42 | 0.53 [0.45, 0.61] | 0.46 [0.38, 0.55] | 0.06 [0.02, 0.11] | 0.04 [0.00, 0.09] | 1.63 [1.46, 1.86] |
| expert_votes: 2 experts | 306 | 40 to 61 | 0.54 [0.47, 0.60] | 0.48 [0.40, 0.56] | 0.06 [0.01, 0.09] | 0.04 [0.00, 0.08] | 1.59 [1.44, 1.79] |
| expert_votes: 3 or more experts | 90 | 7 to 22 | 0.54 [0.40, 0.65] | 0.51 [0.35, 0.64] | 0.03 [-0.03, 0.08] | 0.01 [-0.04, 0.06] | 1.51 [1.32, 1.90] |
| reference_prompt: with reference answer (math, reasoning, coding) | 152 | 20 to 40 | 0.56 [0.49, 0.64] | 0.49 [0.38, 0.60] | 0.07 [0.01, 0.12] | 0.05 [-0.00, 0.10] | 1.57 [1.39, 1.83] |
| reference_prompt: without reference answer | 244 | 27 to 41 | 0.51 [0.42, 0.61] | 0.48 [0.39, 0.57] | 0.04 [-0.01, 0.08] | 0.02 [-0.02, 0.07] | 1.59 [1.41, 1.84] |
| category: coding | 50 | 6 to 14 | 0.64 [0.49, 0.73] | 0.59 [0.39, 0.73] | 0.05 [-0.04, 0.14] | 0.02 [-0.04, 0.08] | 1.38 [1.24, 1.68] |
| category: extraction | 51 | 1 to 6 | 0.47 [0.00, 0.90] | 0.38 [0.00, 0.65] | 0.09 [-0.05, 0.25] | 0.10 [-0.09, 0.17] | 1.79 [1.09, 3.04] |
| category: humanities | 48 | 3 to 7 | 0.67 [0.00, 0.87] | 0.63 [0.00, 0.81] | 0.03 [-0.14, 0.08] | 0.03 [-0.03, 0.05] | 1.27 [1.00, 1.42] |
| category: math | 48 | 6 to 16 | 0.55 [0.36, 0.76] | 0.52 [0.28, 0.75] | 0.03 [-0.05, 0.13] | 0.01 [-0.05, 0.09] | 1.55 [1.21, 2.30] |
| category: reasoning | 54 | 4 to 16 | 0.52 [0.43, 0.59] | 0.40 [0.27, 0.56] | 0.12 [-0.02, 0.20] | 0.12 [-0.01, 0.23] | 1.76 [1.44, 2.30] |
| category: roleplay | 53 | 1 to 9 | 0.37 [0.15, 0.68] | 0.28 [0.06, 0.59] | 0.09 [0.01, 0.21] | 0.06 [-0.02, 0.15] | 2.08 [1.29, 4.95] |
| category: stem | 57 | 10 to 16 | 0.55 [0.41, 0.71] | 0.57 [0.45, 0.72] | -0.03 [-0.06, 0.01] | -0.04 [-0.08, 0.01] | 1.49 [1.26, 1.84] |
| category: writing | 35 | 6 to 10 | 0.53 [0.38, 0.76] | 0.47 [0.33, 0.78] | 0.06 [-0.04, 0.14] | 0.06 [-0.05, 0.17] | 1.77 [1.19, 2.54] |

Item-conditioned test (secondary): of all pairs of judges wrong on the same item, 0.360 are same-family pairs. With each item's number of erring judges and each judge's number of errors held fixed (2000 curveball draws over 137 items where some but not all judges are wrong), the expected share is 0.355 [0.348, 0.361]; one-sided p = 0.0755.

## Family mix

| Panel | N_eff [95% CI] |
|---|---|
| Anthropic only (5 judges) | 1.37 [1.26, 1.50] |
| Google only (2 judges) | 1.15 [1.09, 1.23] |
| OpenAI only (6 judges) | 1.52 [1.40, 1.67] |
| 3 judges at the same-family mean phi | 1.33 [1.27, 1.42] |
| 3 judges at the cross-family mean phi | 1.38 [1.30, 1.47] |

## Answer length

Longer means more characters in the answer to the judged turn; 6 items have answers of equal length. Among the consensus labels that name a winner, 0.75 [0.67, 0.81] pick the longer answer. Over all judges, 0.36 [0.25, 0.47] of wrong verdicts pick the longer answer (a wrong tie counts as not picking it). Added after the run: among the 281 verdicts that name the other answer than the consensus winner, 0.36 [0.20, 0.53] pick the longer one; among the 292 verdicts that name a winner where the consensus is a tie, 0.65 [0.47, 0.83] do.

| Judge | Wrong verdicts | Wrong and name a winner | Wrong and pick the longer answer | Share of wrong [95% CI] | Wins that pick the longer answer [95% CI] |
|---|---|---|---|---|---|
| claude-opus-4-7 | 57 | 26 | 15 | 0.26 [0.15, 0.39] | 0.74 [0.66, 0.81] |
| claude-opus-4-8 | 60 | 47 | 26 | 0.43 [0.29, 0.58] | 0.73 [0.66, 0.80] |
| claude-opus-5 | 57 | 44 | 23 | 0.40 [0.27, 0.55] | 0.72 [0.65, 0.79] |
| claude-opus-5-5 | 58 | 46 | 25 | 0.43 [0.30, 0.57] | 0.72 [0.66, 0.79] |
| claude-sonnet-4-6 | 54 | 27 | 15 | 0.28 [0.16, 0.40] | 0.74 [0.66, 0.81] |
| gemini-3.1-pro-preview | 51 | 32 | 18 | 0.35 [0.21, 0.51] | 0.73 [0.66, 0.80] |
| gemini-4-neon | 48 | 34 | 21 | 0.44 [0.29, 0.59] | 0.73 [0.66, 0.80] |
| gpt-4-2023-released | 78 | 37 | 23 | 0.29 [0.18, 0.42] | 0.74 [0.66, 0.81] |
| gpt-5-mini | 70 | 48 | 30 | 0.43 [0.30, 0.56] | 0.75 [0.67, 0.81] |
| gpt-5.6-sol | 69 | 59 | 28 | 0.41 [0.28, 0.54] | 0.70 [0.64, 0.77] |
| gpt-6-astra | 70 | 58 | 21 | 0.30 [0.18, 0.42] | 0.68 [0.61, 0.75] |
| gpt-6-luna | 72 | 54 | 22 | 0.31 [0.19, 0.43] | 0.69 [0.62, 0.75] |
| gpt-6.1-sol | 71 | 61 | 23 | 0.32 [0.20, 0.45] | 0.68 [0.61, 0.74] |
