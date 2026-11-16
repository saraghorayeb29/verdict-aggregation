# Run-to-run noise: agent against judge

Written by `verdict-aggregation noise`. Every number here comes from a simulation with a fixed seed. No agent and no judge ran.

Each verdict is pass (1) or fail (0). An eval has items; each item gets several agent runs; each answer gets several judge runs. A nested analysis of variance splits the variance of one verdict into three parts.

## Agent noise is larger

Assumptions: 50% of the items always pass or always fail, and the agent passes each other item with a chance between 0 and 1. The judge reports the wrong outcome on 5% of its calls.

| Source of variance | From 20,000 items | Estimate from 100 items, 3 agent runs, 3 judge runs |
|---|---|---|
| Items differ | 0.1344 | 0.1347 |
| Agent differs between runs | 0.0679 | 0.0611 |
| Judge differs between runs | 0.0478 | 0.0544 |

On the sample of 100 items the pass rate is 53.7%, with a 95% interval of 45.7% to 61.6% (bootstrap over items). Krippendorff's alpha between the 3 judge runs of one answer is 0.74.

| Items | Agent runs per item | Judge runs per answer | Judge calls | 95% interval of the pass rate, plus or minus |
|---|---|---|---|---|
| 100 | 1 | 1 | 100 | 9.8 points |
| 100 | 1 | 3 | 300 | 9.2 points |
| 100 | 3 | 1 | 300 | 8.2 points |
| 100 | 3 | 3 | 900 | 7.9 points |
| 300 | 1 | 1 | 300 | 5.7 points |

## Judge noise is larger

Assumptions: 95% of the items always pass or always fail, and the agent passes each other item with a chance between 0 and 1. The judge reports the wrong outcome on 20% of its calls.

| Source of variance | From 20,000 items | Estimate from 100 items, 3 agent runs, 3 judge runs |
|---|---|---|
| Items differ | 0.0868 | 0.0859 |
| Agent differs between runs | 0.0032 | 0.0059 |
| Judge differs between runs | 0.1600 | 0.1589 |

On the sample of 100 items the pass rate is 51.8%, with a 95% interval of 45.1% to 58.2% (bootstrap over items). Krippendorff's alpha between the 3 judge runs of one answer is 0.32.

| Items | Agent runs per item | Judge runs per answer | Judge calls | 95% interval of the pass rate, plus or minus |
|---|---|---|---|---|
| 100 | 1 | 1 | 100 | 9.8 points |
| 100 | 1 | 3 | 300 | 7.4 points |
| 100 | 3 | 1 | 300 | 7.4 points |
| 100 | 3 | 3 | 900 | 6.4 points |
| 300 | 1 | 1 | 300 | 5.7 points |
