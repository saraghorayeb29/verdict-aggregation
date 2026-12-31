# Verdict aggregation

Teams often ask several AI judges to grade the same answer, expecting the majority to correct the mistakes of any single judge. This only works if the judges make different mistakes. I wanted to know how often they do.

## Approach

I gave GPT, Claude and Gemini models pairs of answers where human raters had already agreed on the better one. For each pair of judges, I measured how often both were wrong on the same question. This shows how much independent information each extra judge adds to the panel.

## What I learned

The judges shared many of their mistakes, even when they came from different companies. Adding more of them brought little new information, and the majority vote was no more accurate than the best single judge. A panel should therefore be chosen for how differently its judges fail, and not only for its size.

Some of these shared mistakes may be errors in the human labels. The pattern remained on the pairs where the human preference was clear.

The [full study](docs/STUDY.md) covers the method, results and limitations.

## Check your own judges

Give the tool your judges' verdicts and some human labels. It ranks the possible panels by accuracy, shows how often each pair of judges fails together, and names the cheapest panel it cannot tell apart from the best one.

```bash
pip install -e .
verdict-aggregation select-panel results/panel-example/input/votes.csv \
    results/panel-example/input/truth.csv --max-size 2 --out my-panel
```

That example runs on files in this repository and calls no model. The repository also reproduces published results on [combining crowd votes](docs/STUDY.md#majority-vote-against-dawid-skene-on-crowd-data) and [calibrating a judge on MT-bench](docs/STUDY.md#calibrating-one-judge-on-mt-bench).
