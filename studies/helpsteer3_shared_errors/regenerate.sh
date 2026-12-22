#!/bin/sh
# Regenerate every number of this study from committed files (run from the repository root). No model call, no download.
set -e
S=studies/helpsteer3_shared_errors
verdict-aggregation mtbench export --panel $S/judges --sample $S/sample.jsonl --out $S/input
verdict-aggregation mtbench helpsteer3-report --votes $S/input/votes.csv --truth $S/input/truth.csv --sample $S/sample.jsonl --out $S/results
