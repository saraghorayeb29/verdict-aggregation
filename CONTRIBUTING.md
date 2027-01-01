# Contributing to verdict-aggregation

Bug reports, additional aggregation estimators, and reproducible calibration datasets are welcome.

## Development setup

Requires Python 3.12+.

```bash
pip install -e ".[test]"
pytest -q
```

## Guidelines

- Keep CLI runs and report regeneration deterministic against committed inputs.
- Verify `pytest -q` and `verdict-aggregation select-panel` on the sample dataset before opening a pull request.
