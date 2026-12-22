import csv
import json

import numpy as np
import pandas as pd
import pytest

from verdict_aggregation.mtbench import cli, controls, data, shared_errors

COLUMNS = ["question_id", "model_a", "model_b", "winner", "judge", "turn", "conversation_a", "conversation_b"]
TURNS = [{"role": "user", "content": "q1"}, {"role": "assistant", "content": "a1"},
         {"role": "user", "content": "q2"}, {"role": "assistant", "content": "a2"}]


def vote(question, winner, judge):
    return (question, "alpha", "beta", winner, judge, 1, TURNS, TURNS)


def test_within_strata_phi_equals_phi_with_one_stratum():
    rng = np.random.default_rng(0)
    truth = rng.integers(0, 3, 60)
    votes = np.where(rng.random((60, 4)) < 0.7, truth[:, None], rng.integers(0, 3, (60, 4)))
    weights = np.vstack([np.ones(60), rng.integers(0, 3, 60)])
    plain = shared_errors.measures(votes, truth, weights)["phi"]
    within = controls.within_strata_phi(votes, truth, np.zeros(60, dtype=int), weights)
    np.testing.assert_allclose(within, plain, equal_nan=True)


def test_within_strata_phi_removes_correlation_that_only_reflects_a_hard_stratum():
    rng = np.random.default_rng(1)
    n = 4000
    hard = np.arange(n) < n // 2
    truth = np.zeros(n, dtype=int)
    wrong = rng.random((n, 2)) < np.where(hard, 0.6, 0.05)[:, None]
    votes = np.where(wrong, 1, 0)
    plain = shared_errors.measures(votes, truth, np.ones(n))["phi"][0, 0, 1]
    within = controls.within_strata_phi(votes, truth, hard.astype(int), np.ones(n))[0, 0, 1]
    assert plain > 0.25 and abs(within) < 0.05


def test_curveball_keeps_item_and_judge_error_counts():
    rng = np.random.default_rng(2)
    error = rng.random((30, 6)) < 0.3
    rows = [r.copy() for r in error]
    controls.curveball(rows, 500, rng)
    shuffled = np.array(rows)
    assert (shuffled.sum(axis=1) == error.sum(axis=1)).all()
    assert (shuffled.sum(axis=0) == error.sum(axis=0)).all()
    assert (shuffled != error).any()


def test_coerror_test_detects_family_specific_mistakes():
    rng = np.random.default_rng(3)
    families = ["A", "A", "A", "B", "B", "B"]
    n = 200
    family_error = rng.random((n, 2)) < 0.2
    clustered = np.hstack([np.repeat(family_error[:, :1], 3, axis=1), np.repeat(family_error[:, 1:], 3, axis=1)])
    independent = rng.random((n, 6)) < 0.2
    assert controls.coerror_test(clustered, families, draws=200)["p_one_sided"] < 0.01
    assert controls.coerror_test(independent, families, draws=200)["p_one_sided"] > 0.01
    share = controls.same_family_share(np.ones((1, 6), dtype=bool), np.array([[a == b for b in families] for a in families]))
    assert share == pytest.approx(6 / 15)


def test_order_effects_count_changed_verdicts_and_the_errors_they_cause(tmp_path):
    folder = tmp_path / "gpt-x"
    folder.mkdir()
    rows = [("a", "original", "A"), ("a", "swapped", "A"),
            ("b", "original", "A"), ("b", "swapped", "B"),
            ("c", "original", "B"), ("c", "swapped", "tie")]
    (folder / "judgments.jsonl").write_text("".join(json.dumps({"item_id": i, "order": o, "verdict": v}) + "\n" for i, o, v in rows))
    wrong = np.array([[True], [True], [False]])
    [row] = controls.order_effects(tmp_path, ["a", "b", "c"], ["gpt-x"], wrong, np.ones(3))
    assert row["order_changed"] == 2 and row["first_shown_both_orders"] == 1 and row["second_shown_both_orders"] == 0
    assert row["wrong_from_order_change"] == 1 and row["wrong_from_order_change_share"]["estimate"] == pytest.approx(0.5)
    assert row["order_changed_rate"]["estimate"] == pytest.approx(2 / 3)


def test_verbosity_shares():
    truth = np.array(["first", "second", "tie", "first"])
    labels = np.array([["second"], ["second"], ["first"], ["tie"]])
    longer = np.array(["second", "first", "first", "first"])
    out = controls.verbosity(labels, truth, longer, ["gpt-x"], np.ones(4))
    [j] = out["judges"]
    assert j["wrong"] == 3 and j["wrong_wins"] == 2 and j["wrong_pick_longer"] == 2
    assert j["wrong_pick_longer_share"]["estimate"] == pytest.approx(2 / 3)
    assert j["wins_pick_longer_share"]["estimate"] == pytest.approx(2 / 3)
    assert out["consensus_wins_longer_share"]["estimate"] == pytest.approx(1 / 3)
    assert out["reversals"] == 1 and out["reversals_pick_longer_share"]["estimate"] == pytest.approx(1)
    assert out["wins_on_tie_items"] == 1 and out["wins_on_tie_items_pick_longer_share"]["estimate"] == pytest.approx(1)


def test_answer_length_uses_the_judged_turn():
    conversation = [{"content": "q1"}, {"content": "abc"}, {"content": "q2"}, {"content": "abcdef"}]
    assert controls.answer_length(conversation, 1) == 3 and controls.answer_length(conversation, 2) == 6


def test_classify_and_hypotheses_follow_the_written_rules():
    assert controls.classify([0.12, 0.30], 0.10).startswith("practically relevant gap:")
    assert controls.classify([-0.05, 0.08], 0.10) == "no practically relevant gap: the whole interval lies within +/-threshold (includes zero)"
    assert controls.classify([0.02, 0.08], 0.10).endswith("(excludes zero)")
    assert controls.classify([0.02, 0.15], 0.10).startswith("unresolved")

    def core(neff_ci, gap_ci):
        return {"effective_judges": {"kish_group_bootstrap": {"estimate": 2.0, "ci": neff_ci}},
                "both_wrong": {"same_minus_cross": {"estimate": 0.0, "ci": gap_ci}}}

    ok = {"estimate": 2.0, "ci": [1.5, 2.4]}
    gap = {"estimate": 0.0, "ci": [-0.05, 0.05]}
    assert controls.hypotheses(core([1.6, 2.3], [-0.05, 0.05]), ok, gap, 0.1)["H1"]["outcome"].startswith("supported")
    assert controls.hypotheses(core([2.6, 3.3], [-0.05, 0.05]), ok, gap, 0.1)["H1"]["outcome"].startswith("rejected")
    assert controls.hypotheses(core([2.0, 3.0], [-0.05, 0.05]), ok, gap, 0.1)["H1"]["outcome"].startswith("not settled")
    h2 = controls.hypotheses(core([1.6, 2.3], [0.11, 0.2]), ok, gap, 0.1)["H2"]
    assert h2["supported"] and h2["outcome"].startswith("practically relevant")


def test_sample_all_takes_every_consensus_item(tmp_path):
    rows, questions = [], []
    for q in range(100, 120):
        questions.append({"question_id": q, "category": "math" if q < 105 else "writing"})
        rows += [vote(q, "model_a", "expert_0"), vote(q, "model_a", "expert_1")]
    frame = pd.DataFrame(rows, columns=COLUMNS)
    frame.to_parquet(tmp_path / "human.parquet")
    frame.assign(judge="gpt4_pair").to_parquet(tmp_path / "gpt4_pair.parquet")
    (tmp_path / "question.jsonl").write_text("".join(json.dumps(q) + "\n" for q in questions))
    cli.main(["--data", str(tmp_path), "--run", str(tmp_path / "run"), "sample", "--consensus", "2", "--all"])
    assert len(data.read_jsonl(tmp_path / "run" / "sample.jsonl")) == 20


def test_shared_errors_with_sample_adds_the_checks(tmp_path):
    rng = np.random.default_rng(4)
    labels = ["first", "second", "tie"]
    judges = ["gpt-a", "gpt-b", "claude-a", "claude-b", "gemini-a"]
    conversation = [{"content": "q1"}, {"content": "x" * 5}, {"content": "q2"}, {"content": "y" * 9}]
    longer = [{"content": "q1"}, {"content": "x" * 50}, {"content": "q2"}, {"content": "y"}]
    sample, truth = [], {}
    for i in range(60):
        item = f"i{i}"
        truth[item] = labels[rng.integers(0, 3)]
        sample.append({"item_id": item, "question_id": i // 2, "category": ["math", "writing"][i % 2], "turn": 1 + (i // 2) % 2,
                       "human_votes": 2 + (i % 3 == 0), "human": truth[item],
                       "conversation_first": conversation, "conversation_second": longer})
    (tmp_path / "sample.jsonl").write_text("".join(json.dumps(s) + "\n" for s in sample))
    with (tmp_path / "truth.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["item", "label", "group"])
        writer.writerows((s["item_id"], s["human"], s["question_id"]) for s in sample)
    with (tmp_path / "votes.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["item", "judge", "label"])
        for item, label in truth.items():
            shared_wrong = rng.random() < 0.2
            for name in judges:
                wrong = shared_wrong or rng.random() < 0.15
                writer.writerow([item, name, labels[(labels.index(label) + 1) % 3] if wrong else label])
    cli.main(["shared-errors", "--votes", str(tmp_path / "votes.csv"), "--truth", str(tmp_path / "truth.csv"),
              "--sample", str(tmp_path / "sample.jsonl"), "--out", str(tmp_path / "out"), "--replicates", "200", "--draws", "100"])
    text = (tmp_path / "out" / "results.md").read_text()
    assert "Pre-registered hypotheses" in text and "Item difficulty" in text and "Answer length" in text
    assert (tmp_path / "out" / "strata.png").exists()
    result = json.loads((tmp_path / "out" / "results.json").read_text())["controls"]
    assert result["difficulty"]["within_strata"]["strata"] == 4
    assert set(result["difficulty"]["by_stratum"]) == {"turn", "expert_votes", "reference_prompt", "category"}


def test_export_exclude_leaves_out_the_items_of_another_sample(tmp_path):
    items = [{"item_id": f"i{k}", "human": "first", "question_id": k} for k in range(4)]
    (tmp_path / "sample.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items))
    (tmp_path / "pilot.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items[:1]))
    folder = tmp_path / "judges" / "gpt-x"
    folder.mkdir(parents=True)
    rows = [{"item_id": i["item_id"], "order": o, "verdict": v} for i in items for o, v in (("original", "A"), ("swapped", "B"))]
    (folder / "judgments.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    cli.main(["export", "--panel", str(tmp_path / "judges"), "--sample", str(tmp_path / "sample.jsonl"),
              "--exclude", str(tmp_path / "pilot.jsonl"), "--out", str(tmp_path / "out")])
    assert pd.read_csv(tmp_path / "out" / "truth.csv")["item"].tolist() == ["i1", "i2", "i3"]
    assert pd.read_csv(tmp_path / "out" / "votes.csv")["item"].tolist() == ["i1", "i2", "i3"]
