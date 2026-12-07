PYTHON ?= python

.PHONY: install lint test check fetch reproduce audit report psychometrics noise figures all clean

install:  ## editable install with test tools
	$(PYTHON) -m pip install -e ".[test]"

lint:  ## ruff, no changes
	$(PYTHON) -m ruff check .

test:  ## unit tests; the archive-dependent audit test is skipped until `make fetch`
	$(PYTHON) -m pytest

check: lint test

fetch:  ## download the released archive of Zheng et al. 2017 and verify its SHA-256
	$(PYTHON) -m verdict_aggregation.cli fetch

reproduce: fetch  ## recompute Table 6 of Zheng et al. 2017; exit 1 on a mismatch
	$(PYTHON) -m verdict_aggregation.cli reproduce

audit: fetch  ## the S_Adult finding: how the published 36% arises from gold items with no vote
	$(PYTHON) -m verdict_aggregation.cli audit

report: fetch  ## every experiment, writes results/report.md (about 30 s)
	$(PYTHON) -m verdict_aggregation.cli report

psychometrics: fetch  ## the GLAD item response model, writes results/psychometrics.md
	$(PYTHON) -m verdict_aggregation.cli psychometrics

noise:  ## agent-against-judge noise split, writes results/noise.md; needs no data
	$(PYTHON) -m verdict_aggregation.cli noise

figures: fetch  ## draw the PNG figures into results/figures (about 30 s)
	$(PYTHON) -m verdict_aggregation.cli figures

all: check reproduce audit report psychometrics noise figures  ## everything; no model call anywhere

clean:
	rm -rf .pytest_cache .ruff_cache build *.egg-info
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
