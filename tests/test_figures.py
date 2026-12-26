"""Tests for the figures and for the effective number of judges. The figure test writes its own small data files."""
import sys

import numpy as np
import pytest

from verdict_aggregation import cli, data, figures, simulation

FIGURE_NAMES = ["reproduction.png", "s_adult.png", "votes_per_item.png", "shared_errors.png", "effective_judges.png", "noise_budget.png", "panel_worth.png"]


def write_small_datasets(data_dir, n_items=40, n_workers=6, seed=0):
    """Four datasets in the layout of the archive; S_Adult has four labels and ten gold items with no vote."""
    rng = np.random.default_rng(seed)
    for name, folder in data.FOLDERS.items():
        n_labels = 4 if name == "S_Adult" else 2
        truth = rng.integers(0, n_labels, n_items)
        answers = ["question,worker,answer"]
        for item in range(n_items):
            for worker in range(n_workers):
                label = truth[item] if rng.random() < 0.75 else rng.integers(0, n_labels)
                answers.append(f"q{item},w{worker},{label}")
        gold = ["question,truth"] + [f"q{item},{truth[item]}" for item in range(n_items)]
        if name == "S_Adult":
            gold += [f"unvoted{item},{item % n_labels}" for item in range(10)]
        (data_dir / folder).mkdir(parents=True)
        (data_dir / folder / "answer.csv").write_text("\n".join(answers) + "\n")
        (data_dir / folder / "truth.csv").write_text("\n".join(gold) + "\n")


def test_figures_command_writes_every_figure(tmp_path, monkeypatch):
    write_small_datasets(tmp_path / "data")
    # Smaller simulation and fewer subsamples keep the test short; the drawing code is the same.
    full_size = figures.write_all
    monkeypatch.setattr(figures, "write_all", lambda data_dir, out: full_size(data_dir, out, n_items=60, repetitions=3))
    monkeypatch.setattr(sys, "argv", ["verdict-aggregation", "--data", str(tmp_path / "data"), "figures", "--out", str(tmp_path / "figures")])
    cli.main()
    assert sorted(path.name for path in (tmp_path / "figures").iterdir()) == sorted(FIGURE_NAMES)
    assert all((tmp_path / "figures" / name).stat().st_size > 10_000 for name in FIGURE_NAMES)


def test_effective_judges_interpolates_between_the_simulated_panel_sizes():
    # Independent panels of 1, 3 and 5 judges score 70, 80 and 90: 85 is halfway between 3 and 5 judges.
    sizes, accuracies = [1, 3, 5], [70.0, 80.0, 90.0]
    assert simulation.effective_judges(sizes, accuracies, 85.0) == 4.0
    assert simulation.effective_judges(sizes, accuracies, 80.0) == 3.0
    assert simulation.effective_judges(sizes, accuracies, 72.5) == 1.5
    # Outside the curve the result is the first or the last simulated size.
    assert simulation.effective_judges(sizes, accuracies, 60.0) == 1.0
    assert simulation.effective_judges(sizes, accuracies, 95.0) == 5.0


def test_independent_judges_count_in_full_and_judges_with_all_errors_shared_count_as_one():
    rows = simulation.effective_judges_rows(simulation.shared_error_rows([0.0, 1.0], [1, 3, 5, 7, 9]))
    for row in rows:
        # Share 0 is the reference curve itself, so k equals n exactly at the odd sizes.
        if row["share"] == 0.0:
            assert row["effective"] == pytest.approx(row["judges"])
        # Share 1: every judge gives the same vote, so the panel scores like one judge, up to simulation noise.
        else:
            assert row["effective"] == pytest.approx(1.0, abs=0.35)
        assert row["low"] <= row["effective"] <= row["high"]
