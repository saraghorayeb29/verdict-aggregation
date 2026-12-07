# S_Adult audit

Written by `verdict-aggregation audit` from the released archive of Zheng et al. (2017). Accuracy in percent.

## 1. Gold items without a vote, per dataset

| Dataset | Labels | Gold items | Gold items with a vote | Gold items with no vote | Share with no vote | Chance level |
|---|---|---|---|---|---|---|
| D_Product | 2 | 8315 | 8315 | 0 | 0.0% | 50% |
| D_PosSent | 2 | 1000 | 1000 | 0 | 0.0% | 50% |
| S_Rel | 4 | 4460 | 4460 | 0 | 0.0% | 25% |
| S_Adult | 4 | 1517 | 333 | 1184 | 78.0% | 25% |

S_Adult is the outlier: 1184 of 1517 gold items (78.0%) have no vote in `answer.csv`. The scoring code of the authors gives each such item a random label, so the published accuracy averages in a 25% coin flip on four fifths of the test set.

## 2. How the published number arises

| Method | Paper | On the gold items that have votes | Expected under the scoring rule, all gold items | Arithmetic: (voted × acc + unvoted × 25%) / all | Share of the score that is random labels |
|---|---|---|---|---|---|
| MV | 36.04 | 75.98 | 36.19 ± 0.94 | 36.19 | 54% |
| D&S | 36.05 | 74.47 | 35.86 ± 0.94 | 35.86 | 54% |

Worked for majority vote: (333 × 0.7598 + 1184 × 0.25) / 1517 = 0.3619. The published 36.04 is one random draw of a rule whose expectation is 36.19 with standard deviation 0.94.

## 3. Gold label mix of the two groups

| Gold label | Items with votes | Items with no vote |
|---|---|---|
| 0 | 187 | 486 |
| 1 | 61 | 112 |
| 2 | 36 | 128 |
| 3 | 49 | 458 |

The unvoted items are not a random subset: the label mix differs, so the two groups are not interchangeable and the voted-only accuracy should be read as the accuracy on the items that the crowd actually saw, not as the accuracy the methods would reach on the full gold set.

## 4. The same count in the raw files

`gold.txt` lists 1517 items and `labels.txt` covers 11040 items; the overlap is 333 and 1184 gold items have no label. This is the archive as released, before the authors' `AdultContent.py` wrote `answer.csv` and `truth.csv`.
