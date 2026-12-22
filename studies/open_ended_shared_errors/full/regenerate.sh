#!/bin/sh
# Regenerate every number and figure of the full run from committed files (run from the repository root).
# The export step needs the pinned MT-bench files for the GPT-4 verdicts: verdict-aggregation mtbench fetch
set -e
S=studies/open_ended_shared_errors/full
verdict-aggregation mtbench export --panel $S/judges --sample $S/sample.jsonl --out $S/input --with-gpt4
verdict-aggregation mtbench shared-errors --votes $S/input/votes.csv --truth $S/input/truth.csv \
  --judgments $S/judges --sample $S/sample.jsonl --out $S/results > /dev/null
verdict-aggregation mtbench export --panel $S/judges --sample $S/sample.jsonl \
  --exclude studies/open_ended_shared_errors/sample.jsonl --out $S/new_items/input --with-gpt4
verdict-aggregation mtbench shared-errors --votes $S/new_items/input/votes.csv --truth $S/new_items/input/truth.csv \
  --sample $S/sample.jsonl --out $S/new_items/results > /dev/null
echo "results in $S/results and $S/new_items/results"
