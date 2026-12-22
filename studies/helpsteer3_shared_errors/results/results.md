# Shared mistakes among LLM judges on HelpSteer3 pairs

Items: 200 clear, 200 close, 400 both. 0 sampled items were left out because some judge had no verdict. Intervals are 95% percentile intervals over 10000 bootstrap draws (seed 20261223) that resample conversations.

## Accuracy against the human preference

| Judge | Clear | Close | Both | Wrong verdicts: ties, other answer |
|---|---|---|---|---|
| gemini-4-neon | 0.91 [0.86, 0.94] | 0.68 [0.61, 0.74] | 0.79 [0.75, 0.83] | 18, 66 |
| claude-opus-5 | 0.90 [0.85, 0.94] | 0.66 [0.59, 0.72] | 0.78 [0.74, 0.82] | 31, 58 |
| claude-opus-5-5 | 0.89 [0.84, 0.93] | 0.67 [0.60, 0.73] | 0.78 [0.73, 0.82] | 22, 68 |
| claude-opus-4-8 | 0.88 [0.83, 0.92] | 0.67 [0.60, 0.73] | 0.77 [0.73, 0.81] | 26, 65 |
| gpt-5.6-sol | 0.88 [0.83, 0.92] | 0.61 [0.55, 0.68] | 0.74 [0.70, 0.79] | 31, 71 |
| gemini-3.1-pro-preview | 0.84 [0.79, 0.89] | 0.63 [0.56, 0.70] | 0.73 [0.69, 0.78] | 51, 55 |
| claude-opus-4-7 | 0.82 [0.77, 0.88] | 0.61 [0.54, 0.68] | 0.72 [0.67, 0.76] | 57, 56 |
| gpt-6.1-sol | 0.85 [0.80, 0.90] | 0.58 [0.52, 0.65] | 0.72 [0.67, 0.76] | 38, 75 |
| gpt-6-astra | 0.85 [0.80, 0.90] | 0.57 [0.51, 0.64] | 0.71 [0.67, 0.76] | 43, 72 |
| gpt-6-luna | 0.81 [0.76, 0.87] | 0.61 [0.54, 0.68] | 0.71 [0.67, 0.76] | 41, 74 |
| gpt-5-mini | 0.79 [0.73, 0.84] | 0.57 [0.50, 0.64] | 0.68 [0.63, 0.72] | 54, 74 |
| claude-sonnet-4-6 | 0.75 [0.69, 0.81] | 0.47 [0.40, 0.54] | 0.61 [0.56, 0.66] | 113, 43 |
| Majority vote, 12 judges | 0.91 [0.87, 0.94] | 0.67 [0.60, 0.73] | 0.79 [0.75, 0.83] | |
| Majority vote, 6 balanced judges | 0.90 [0.86, 0.94] | 0.66 [0.59, 0.72] | 0.78 [0.74, 0.82] | |

## Two judges per family (claude-opus-5, claude-sonnet-4-6, gemini-3.1-pro-preview, gemini-4-neon, gpt-5.6-sol, gpt-6.1-sol)

3 same-family and 12 cross-family pairs.

| Measure | Clear | Close | Both |
|---|---|---|---|
| Both wrong where either is wrong, same family | 0.53 [0.41, 0.65] | 0.65 [0.58, 0.71] | 0.61 [0.55, 0.67] |
| Both wrong where either is wrong, cross family | 0.47 [0.35, 0.58] | 0.56 [0.49, 0.62] | 0.53 [0.47, 0.59] |
| Both wrong where either is wrong, same minus cross | 0.07 [-0.02, 0.16] | 0.09 [0.04, 0.14] | 0.08 [0.04, 0.13] |
| Same wrong label where both are wrong, same family | 0.83 [0.71, 0.93] | 0.72 [0.65, 0.78] | 0.74 [0.68, 0.80] |
| Same wrong label where both are wrong, cross family | 0.84 [0.74, 0.92] | 0.69 [0.63, 0.75] | 0.73 [0.67, 0.78] |
| Same wrong label where both are wrong, same minus cross | -0.01 [-0.09, 0.08] | 0.03 [-0.03, 0.09] | 0.02 [-0.03, 0.07] |
| Phi correlation of errors, same family | 0.67 [0.57, 0.76] | 0.66 [0.60, 0.73] | 0.69 [0.64, 0.74] |
| Phi correlation of errors, cross family | 0.59 [0.47, 0.69] | 0.54 [0.47, 0.61] | 0.59 [0.53, 0.64] |
| Phi correlation of errors, same minus cross | 0.09 [0.01, 0.18] | 0.12 [0.06, 0.19] | 0.10 [0.05, 0.15] |
| Mean phi, all pairs | 0.60 [0.49, 0.70] | 0.56 [0.50, 0.63] | 0.61 [0.55, 0.66] |
| Effective number of judges | 1.49 [1.34, 1.73] | 1.57 [1.45, 1.72] | 1.48 [1.39, 1.59] |
| Items all these judges got right | 137 | 66 | 203 |
| Items all these judges got wrong | 13 | 38 | 51 |

## All 12 judges

21 same-family and 45 cross-family pairs.

| Measure | Clear | Close | Both |
|---|---|---|---|
| Both wrong where either is wrong, same family | 0.51 [0.41, 0.60] | 0.65 [0.59, 0.70] | 0.60 [0.55, 0.65] |
| Both wrong where either is wrong, cross family | 0.45 [0.34, 0.55] | 0.56 [0.49, 0.62] | 0.52 [0.47, 0.58] |
| Both wrong where either is wrong, same minus cross | 0.06 [0.01, 0.10] | 0.09 [0.06, 0.13] | 0.08 [0.05, 0.11] |
| Same wrong label where both are wrong, same family | 0.81 [0.73, 0.88] | 0.73 [0.68, 0.78] | 0.75 [0.71, 0.79] |
| Same wrong label where both are wrong, cross family | 0.81 [0.72, 0.88] | 0.71 [0.65, 0.76] | 0.73 [0.68, 0.78] |
| Same wrong label where both are wrong, same minus cross | 0.01 [-0.04, 0.06] | 0.02 [-0.01, 0.06] | 0.02 [-0.01, 0.05] |
| Phi correlation of errors, same family | 0.61 [0.52, 0.69] | 0.65 [0.60, 0.70] | 0.66 [0.61, 0.70] |
| Phi correlation of errors, cross family | 0.57 [0.45, 0.66] | 0.54 [0.47, 0.61] | 0.58 [0.52, 0.63] |
| Phi correlation of errors, same minus cross | 0.05 [0.00, 0.10] | 0.11 [0.07, 0.16] | 0.08 [0.05, 0.11] |
| Mean phi, all pairs | 0.58 [0.48, 0.67] | 0.57 [0.51, 0.63] | 0.60 [0.55, 0.65] |
| Effective number of judges | 1.62 [1.44, 1.92] | 1.64 [1.51, 1.80] | 1.57 [1.47, 1.69] |
| Items all these judges got right | 124 | 56 | 180 |
| Items all these judges got wrong | 10 | 27 | 37 |

## Human preference on the items that all 12 judges got wrong

Overall preference is the dataset's combined score: 1 slightly better, 2 better, 3 much better.

| Set | Items | Mean rater strength (1 to 3) | Overall 1 | Overall 2 | Overall 3 |
|---|---|---|---|---|---|
| Clear, missed by all judges | 10 | 2.37 | 0 | 6 | 4 |
| Clear, other items | 190 | 2.51 | 0 | 93 | 97 |
| Close, missed by all judges | 27 | 1.33 | 19 | 8 | 0 |
| Close, other items | 173 | 1.46 | 99 | 74 | 0 |
| Both, missed by all judges | 37 | 1.61 | 19 | 14 | 4 |
| Both, other items | 363 | 2.01 | 99 | 167 | 97 |
