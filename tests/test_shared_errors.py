import csv
import json

import numpy as np
import pandas as pd
import pytest

from verdict_aggregation.mtbench import cli, data, shared_errors


def conversation(tag):
    return [{"role": "user", "content": "q1"}, {"role": "assistant", "content": f"{tag}1"},
            {"role": "user", "content": "q2"}, {"role": "assistant", "content": f"{tag}2"}]


def vote(question, winner, judge, turn=1, a="alpha", b="beta"):
    return (question, a, b, winner, judge, turn, conversation("A"), conversation("B"))


COLUMNS = ["question_id", "model_a", "model_b", "winner", "judge", "turn", "conversation_a", "conversation_b"]


def test_consensus_items_need_enough_votes_that_all_agree():
    human = data.canonical(pd.DataFrame([
        vote(81, "model_a", "expert_0"), vote(81, "model_a", "expert_1"),
        vote(82, "model_a", "expert_0"), vote(82, "model_a", "expert_1"), vote(82, "tie", "expert_2"),
        vote(83, "model_b", "expert_0"),
        vote(84, "tie", "expert_0"), vote(84, "tie", "expert_1"), vote(84, "tie", "expert_2"),
    ], columns=COLUMNS))
    questions = [{"question_id": q, "category": "writing"} for q in (81, 82, 83, 84)]
    items = data.consensus_items(human, questions, 2)
    assert items["item_id"].tolist() == ["81-alpha-beta-t1", "84-alpha-beta-t1"]
    assert items["human"].tolist() == ["first", "tie"]
    assert data.consensus_items(human, questions, 3)["item_id"].tolist() == ["84-alpha-beta-t1"]


def test_equal_allocation_gives_the_remainder_to_the_largest_strata():
    available = {"stem": 64, "reasoning": 61, "writing": 41, "math": 54, "coding": 56, "humanities": 54,
                 "extraction": 57, "roleplay": 59}
    share = data.equal_allocation(available, 50)
    assert sum(share.values()) == 50
    assert share["stem"] == share["reasoning"] == 7
    assert all(share[c] == 6 for c in available if c not in ("stem", "reasoning"))
    assert data.equal_allocation({"a": 1, "b": 10}, 6) == {"a": 1, "b": 4}


def test_sample_with_consensus_is_seeded_and_stratified_by_category(tmp_path):
    rows, questions = [], []
    for q in range(100, 120):
        category = "math" if q < 110 else "writing"
        questions.append({"question_id": q, "category": category})
        rows += [vote(q, "model_a", "expert_0"), vote(q, "model_a", "expert_1")]
        rows += [vote(q, "model_a", "expert_0", turn=2), vote(q, "tie", "expert_1", turn=2)]
    frame = pd.DataFrame(rows, columns=COLUMNS)
    frame.to_parquet(tmp_path / "human.parquet")
    frame.assign(judge="gpt4_pair").to_parquet(tmp_path / "gpt4_pair.parquet")
    (tmp_path / "question.jsonl").write_text("".join(json.dumps(q) + "\n" for q in questions))
    for run in ("one", "two"):
        cli.main(["--data", str(tmp_path), "--run", str(tmp_path / run), "sample", "--consensus", "2", "--total", "7"])
    first = data.read_jsonl(tmp_path / "one" / "sample.jsonl")
    assert first == data.read_jsonl(tmp_path / "two" / "sample.jsonl")
    assert len(first) == 7 and all(item["turn"] == 1 and item["human"] == "first" for item in first)
    assert sorted(item["category"] for item in first).count("math") in (3, 4)


def test_kish_reproduces_the_published_mnli_figure():
    assert shared_errors.kish(0.391, 9) == pytest.approx(2.18, abs=0.005)
    assert shared_errors.kish(0.0, 9) == 9
    assert shared_errors.kish(1.0, 9) == 1


def test_family_maps_closed_and_open_weights_judges():
    assert shared_errors.family("claude-opus-4-7") == "Anthropic"
    assert shared_errors.family("llama-3.3-70b") == "Meta"
    assert shared_errors.family("deepseek-r1") == "DeepSeek"
    assert shared_errors.family("qwen-2.5-72b") == "Alibaba"
    with pytest.raises(ValueError):
        shared_errors.family("unknown-model")


def test_eigenvalue_neff_runs_from_n_to_one():
    assert shared_errors.eigenvalue_neff(np.eye(4)) == pytest.approx(4)
    assert shared_errors.eigenvalue_neff(np.ones((4, 4))) == pytest.approx(1)
    broken = np.eye(3)
    broken[0, 1] = np.nan
    assert shared_errors.eigenvalue_neff(broken) is None


def test_pair_measures_on_copies_and_on_a_different_mistake():
    truth = np.array([0, 0, 1, 1, 2, 2])
    votes = np.array([[1, 1, 2], [0, 0, 0], [1, 1, 1], [1, 1, 1], [2, 2, 2], [0, 0, 2]])
    m = shared_errors.measures(votes, truth, np.ones(6))
    assert m["accuracy"][0].tolist() == pytest.approx([4 / 6, 4 / 6, 5 / 6])
    assert m["both_wrong"][0, 0, 1] == 1 and m["same_wrong_label"][0, 0, 1] == 1
    assert m["phi"][0, 0, 1] == pytest.approx(1)
    assert m["both_wrong"][0, 0, 2] == pytest.approx(0.5) and m["same_wrong_label"][0, 0, 2] == 0


def test_weights_count_as_repeated_items():
    rng = np.random.default_rng(0)
    truth = rng.integers(0, 3, 30)
    votes = np.where(rng.random((30, 4)) < 0.7, truth[:, None], rng.integers(0, 3, (30, 4)))
    weights = rng.integers(0, 3, 30)
    repeated = np.repeat(np.arange(30), weights)
    weighted = shared_errors.measures(votes, truth, weights)
    expanded = shared_errors.measures(votes[repeated], truth[repeated], np.ones(len(repeated)))
    for name in ("accuracy", "both_wrong", "same_wrong_label", "phi"):
        np.testing.assert_allclose(weighted[name], expanded[name], equal_nan=True)


def test_decision_rule():
    assert not shared_errors.decide([-0.05, 0.08], 0.10)["scale_up"]
    assert not shared_errors.decide([0.12, 0.30], 0.10)["scale_up"]
    assert shared_errors.decide([-0.02, 0.15], 0.10)["scale_up"]
    assert shared_errors.decide([-0.20, 0.20], 0.10)["scale_up"]


def test_family_from_name():
    assert shared_errors.family("gpt-4-2023-released") == "OpenAI"
    assert shared_errors.family("claude-opus-5") == "Anthropic"
    assert shared_errors.family("gemini-4-neon") == "Google"
    with pytest.raises(ValueError):
        shared_errors.family("llama")


def test_analyse_end_to_end_writes_results(tmp_path):
    rng = np.random.default_rng(1)
    labels = ["first", "second", "tie"]
    judges = ["gpt-a", "gpt-b", "claude-a", "claude-b", "gemini-a"]
    with (tmp_path / "truth.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["item", "label", "group"])
        truth = {f"i{i}": labels[rng.integers(0, 3)] for i in range(40)}
        writer.writerows((item, label, f"q{i // 2}") for i, (item, label) in enumerate(truth.items()))
    with (tmp_path / "votes.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["item", "judge", "label"])
        for item, label in truth.items():
            shared_wrong = rng.random() < 0.2
            for judge_name in judges:
                if item == "i0" and judge_name == "gemini-a":
                    continue
                wrong = shared_wrong or rng.random() < 0.15
                writer.writerow([item, judge_name, labels[(labels.index(label) + 1) % 3] if wrong else label])
    result = shared_errors.analyse(tmp_path / "votes.csv", tmp_path / "truth.csv", replicates=200)
    assert result["items"] == 39 and result["items_dropped_incomplete"] == 1
    assert result["family_pairs"] == {"same": 2, "cross": 8}
    neff = result["effective_judges"]
    assert 1 <= neff["kish_item_bootstrap"]["estimate"] <= 5
    assert neff["kish_item_bootstrap"]["estimate"] == neff["kish_group_bootstrap"]["estimate"]
    assert len(neff["one_per_family"]["judges"]) == 3
    text = shared_errors.write(result, tmp_path / "out")
    assert "Decision rule" in text and (tmp_path / "out" / "pairs.png").exists()
    assert json.loads((tmp_path / "out" / "results.json").read_text())["items"] == 39


def test_calls_summary_counts_errors_missing_markers_and_order_flips(tmp_path):
    folder = tmp_path / "judges" / "gpt-x"
    folder.mkdir(parents=True)
    rows = [{"item_id": "a", "order": "original", "response": "[[A]]", "verdict": "A"},
            {"item_id": "a", "order": "swapped", "response": "[[A]]", "verdict": "A"},
            {"item_id": "b", "order": "original", "error": "HTTP Error 429"},
            {"item_id": "b", "order": "original", "response": "no marker", "verdict": None},
            {"item_id": "b", "order": "original", "response": "[[B]]", "verdict": "B"},
            {"item_id": "b", "order": "swapped", "response": "long [[A]]", "verdict": "A"}]
    (folder / "judgments.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    [summary] = shared_errors.calls_summary(tmp_path / "judges")
    assert summary == {"judge": "gpt-x", "calls": 6, "errors": 1, "no_verdict_marker": 1, "median_reply_chars": 5,
                       "order_dependent_items": 1, "items": 2}


def test_rounded_trims_floats_in_nested_results():
    assert shared_errors.rounded({"a": [1.8814416274436285, 2], "b": {"c": 0.1234567891}, "d": None}) == \
        {"a": [1.881442, 2], "b": {"c": 0.123457}, "d": None}
