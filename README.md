# verdict-aggregation

Python CLI and empirical study for measuring correlated errors across LLM-as-a-judge ensembles and selecting judge panels against human labels.

Majority voting across several LLM judges improves accuracy only when the judges fail on different items. This package measures how often pairs of judges make the same mistake and ranks candidate panels by accuracy and call cost.

## Install and run

Requires Python 3.12+. The example below runs on committed sample votes with no model calls:

```bash
pip install -e .
verdict-aggregation select-panel studies/helpsteer3_shared_errors/input/votes.csv \
    studies/helpsteer3_shared_errors/input/truth.csv --max-size 3 --out my-panel
```

`select-panel` ranks panels up to `--max-size`, computes pairwise shared-error rates, and identifies the cheapest panel that is statistically tied with the highest-scoring panel.

## Package layout

- `verdict_aggregation/` implements majority vote, Dawid-Skene aggregation, panel selection, and MT-Bench calibration commands.
- `studies/` and `results/` store the multi-family judge evaluation scripts and committed outputs.
- `tests/` covers aggregation estimators, panel selection, and report regeneration.

## Summary of findings

Evaluating GPT, Claude, and Gemini judges on human-labelled preference pairs showed high error overlap even across different model families. Adding more judges added little independent signal, and majority voting did not beat the best single judge. The same overlap persisted on pairs with clear human agreement.

Quantitative tables, confidence intervals, crowd-vote replications, and limitations are documented in [docs/STUDY.md](docs/STUDY.md).
