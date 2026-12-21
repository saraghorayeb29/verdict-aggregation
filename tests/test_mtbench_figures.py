"""The figure command draws from the committed run without a model call and writes three PNG files."""
from pathlib import Path

from verdict_aggregation.mtbench import figures

RUN = Path(__file__).resolve().parent.parent / "runs" / "gpt-6.1-sol"


def test_figures_render_from_the_committed_run(tmp_path):
    paths = figures.make_figures(RUN, tmp_path)
    assert [p.name for p in paths] == ["kappa.png", "confusion.png", "position.png"]
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000, path


def test_committed_report_states_the_headline_numbers():
    report = figures.load_report(RUN)
    assert report["items"] == 121
    assert round(report["judge"]["kappa"], 2) == 0.58
    assert round(report["gpt4_2023"]["kappa"], 2) == 0.55
    low, high = report["judge"]["kappa_ci"]
    assert round(low, 2) == 0.46 and round(high, 2) == 0.71
