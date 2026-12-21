# Judge panel report

121 items in 58 groups, 2 judges, aggregation MV. 39 items were left out because some judge gave no verdict on them. Intervals resample groups (2000 draws, seed 20261221). A panel is tied with the best when the 95% interval of its gap to the best panel includes zero.

Best panel: gpt-6.1-sol, 74.4%.

Cheapest panel tied with the best: gpt-6.1-sol, 74.4%.

## Single judges

| Panel | Judges | Calls per item | Accuracy, % [95% CI] | Tied with best |
|---|---|---|---|---|
| gpt-6.1-sol | 1 | 2 | 74.4 [66.7, 81.7] | yes |
| gpt-4-2023-released | 1 | 2 | 71.1 [63.4, 78.7] | yes |

## Best panel of each size

| Panel | Judges | Calls per item | Accuracy, % [95% CI] | Tied with best |
|---|---|---|---|---|
| gpt-6.1-sol | 1 | 2 | 74.4 [66.7, 81.7] | yes |
| gpt-4-2023-released + gpt-6.1-sol | 2 | 4 | 72.7 [66.1, 79.2] | yes |

## Top 10 panels

| Panel | Judges | Calls per item | Accuracy, % [95% CI] | Tied with best |
|---|---|---|---|---|
| gpt-6.1-sol | 1 | 2 | 74.4 [66.7, 81.7] | yes |
| gpt-4-2023-released + gpt-6.1-sol | 2 | 4 | 72.7 [66.1, 79.2] | yes |
| gpt-4-2023-released | 1 | 2 | 71.1 [63.4, 78.7] | yes |

## Shared mistakes between judges

Share of errors shared: of the items where at least one of the two judges is wrong, the share where both are.

| Judges | Items | Both wrong | Share of errors shared | Same wrong label |
|---|---|---|---|---|
| gpt-4-2023-released + gpt-6.1-sol | 121 | 19 | 40.4% | 68.4% |
