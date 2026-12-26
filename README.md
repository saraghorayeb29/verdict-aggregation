# Verdict aggregation

Teams often ask several AI judges to grade the same answer, hoping that one judge's mistakes get outvoted. That only works if the judges make different mistakes. I measured how often they do.

![13 judges on MT-bench were worth 1.6 independent judges, and 12 judges on HelpSteer3 were also worth 1.6](figures/panel_worth.png)

## What I found

I gave 12 GPT, Claude and Gemini models, plus the GPT-4 verdicts released in 2023, pairs of answers where human raters had already agreed on the better one.

- A dozen judges carried about as much information as one or two independent ones.
- When one of two judges was wrong, both were wrong about half the time, even when they came from different companies.
- The majority vote was no more accurate than the best single judge.

Some of the "mistakes" may be the human label being wrong, mainly on pairs where the raters only slightly preferred one answer. The clear pairs showed the same pattern. The [full study](docs/STUDY.md) has the numbers and the limits.

## Check your own judges

Give the tool your judges' verdicts and some human labels. It ranks the possible panels by accuracy, shows how often each pair of judges fails together, and names the cheapest panel it cannot tell apart from the best one.

```bash
pip install -e .
verdict-aggregation select-panel results/panel-example/input/votes.csv \
    results/panel-example/input/truth.csv --max-size 2 --out my-panel
```

That example runs on files in this repository and calls no model. The repository also reproduces published results on [combining crowd votes](docs/STUDY.md#majority-vote-against-dawid-skene-on-crowd-data) and [calibrating a judge on MT-bench](docs/STUDY.md#calibrating-one-judge-on-mt-bench).
