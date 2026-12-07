PYTHON ?= python
RUN ?= runs/gpt-6.1-sol

.PHONY: install test lint check fetch reproduce report figures all clean

install:  ## editable install with test tools
	$(PYTHON) -m pip install -e ".[test]"

lint:  ## ruff, no changes
	$(PYTHON) -m ruff check .

test:  ## unit tests, no network, no model call
	$(PYTHON) -m pytest

check: lint test  ## what CI runs before touching the data

fetch:  ## download the pinned public inputs (MT-Bench human votes, FastChat prompts) and verify SHA-256
	$(PYTHON) -m judge_calibration.cli fetch

reproduce: fetch  ## recompute Table 5 of Zheng et al. 2023 from the released votes; exit 1 on a mismatch
	$(PYTHON) -m judge_calibration.cli reproduce

report:  ## recompute report.md and report.json of $(RUN) from its committed judgments
	$(PYTHON) -m judge_calibration.cli --run $(RUN) report

figures:  ## draw the PNG figures of $(RUN)
	$(PYTHON) -m judge_calibration.cli --run $(RUN) figures

all: check reproduce report figures  ## everything that needs no model call

clean:
	rm -rf .pytest_cache .ruff_cache build *.egg-info
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
