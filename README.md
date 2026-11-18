# Verdict aggregation

Turn saved categorical votes into one verdict per item using the existing majority
vote (MV) or Dawid-Skene (D&S) implementation. The CSV header is
`item,worker,label`; each item/worker pair votes once. The example is synthetic,
not a measurement of judges.

After `env -u PYTHONPATH python3 -m venv .venv` and
`env -u PYTHONPATH .venv/bin/python -m pip install -e '.[test]'`, run:

```
env -u PYTHONPATH .venv/bin/verdict-aggregation aggregate examples/votes.csv --method 'D&S'
```

JSON contains a verdict, posterior, tied labels and an unvoted flag per item.
`--seed` fixes random selection among maxima (tolerance 1e-12), matching the
existing scoring rule. `--items` includes items with no vote; those receive a
random label from the explicit `--labels` universe, or observed labels.
Missing votes are not negative votes. D&S retains 20 EM iterations and 0.7 initial
quality. It estimates voter confusion matrices, not independently verified
reliability. Shared errors can defeat both methods.

The original free studies remain available: `fetch`, `reproduce`, `report`,
`psychometrics` and `noise`. `fetch` checks the published archive SHA-256;
`reproduce` checks Table 6 (two methods, four categorical datasets).
Tests: `env -u PYTHONPATH .venv/bin/python -m pytest -q`.
The detailed results and limitations remain in `results/`.

Data/reference code: Zheng et al., [Truth Inference in Crowdsourcing](https://zhydhkcws.github.io/crowd_truth_inference/), VLDB 2017.
Methods: Dawid and Skene (1979), Whitehill et al. GLAD (2009), Krippendorff alpha (2011).
Simulations are not evidence of real LLM reliability; downloaded datasets stay out of Git.
