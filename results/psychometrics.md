# Item response model on the crowd votes

Written by `verdict-aggregation psychometrics`. GLAD gives each voter one ability and each item one ease. A vote is right with chance logistic(ability x ease). Accuracy and F1 are percentages.

## 1. Accuracy against the published GLAD values and against the two other methods

The paper values are from Table 6 of Zheng et al. (2017). This code is a new implementation with its own optimiser, so the values are close to the paper and are not a reproduction of it.

| Dataset | GLAD, paper | GLAD, this code | MV, this code | D&S, this code | F1 GLAD, paper | F1 GLAD, this code |
|---|---|---|---|---|---|---|
| D_Product | 92.20 | 92.81 | 89.66 | 93.66 | 60.17 | 63.54 |
| D_PosSent | 95.20 | 94.80 | 93.35 | 96.00 | 94.71 | 94.25 |
| S_Rel | 53.59 | 51.87 ± 0.06 | 54.11 | 61.30 | n/a | n/a |
| S_Adult | 36.47 | 36.19 ± 0.94 | 36.19 | 35.86 | n/a | n/a |

## 2. What the item parameter shows

The model learns the ease of an item from the votes alone. It never sees the gold label. The check: the majority vote should be wrong more often on the items that the model calls hard.

### D_Product

3.0 votes per gold item, 2 labels, 176 voters. The model gives 26 voters a negative ability: it estimates that they are right on fewer than half of their votes.

| Items, hardest quarter to easiest | Gold items | Mean ease | Majority vote accuracy |
|---|---|---|---|
| 1 | 2079 | 1.96 | 78.50 |
| 2 | 2079 | 2.98 | 97.26 |
| 3 | 2079 | 3.09 | 94.42 |
| 4 | 2078 | 3.29 | 88.45 |

### D_PosSent

20.0 votes per gold item, 2 labels, 85 voters. The model gives 11 voters a negative ability: it estimates that they are right on fewer than half of their votes.

| Items, hardest quarter to easiest | Gold items | Mean ease | Majority vote accuracy |
|---|---|---|---|
| 1 | 250 | 1.19 | 81.40 |
| 2 | 250 | 2.38 | 94.80 |
| 3 | 250 | 3.72 | 98.20 |
| 4 | 250 | 5.78 | 99.00 |

### S_Rel

5.9 votes per gold item, 4 labels, 766 voters. The model gives 220 voters a negative ability: it estimates that they are right on fewer than half of their votes.

| Items, hardest quarter to easiest | Gold items | Mean ease | Majority vote accuracy |
|---|---|---|---|
| 1 | 1115 | 2.11 | 53.11 |
| 2 | 1115 | 2.54 | 52.82 |
| 3 | 1115 | 2.83 | 53.36 |
| 4 | 1115 | 3.36 | 57.17 |

### S_Adult

10.0 votes per gold item, 4 labels, 825 voters. The model gives 66 voters a negative ability: it estimates that they are right on fewer than half of their votes.

| Items, hardest quarter to easiest | Gold items | Mean ease | Majority vote accuracy |
|---|---|---|---|
| 1 | 84 | 0.97 | 42.26 |
| 2 | 83 | 2.18 | 76.51 |
| 3 | 83 | 3.95 | 95.18 |
| 4 | 83 | 5.78 | 90.36 |
