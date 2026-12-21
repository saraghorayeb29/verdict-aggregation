import json

import pandas as pd

from verdict_aggregation.mtbench import data, judge, report

PROMPTS = {
    "pair-v2": {"system_prompt": "SYS", "prompt_template": "Q:{question} A:{answer_a} B:{answer_b}"},
    "pair-v2-multi-turn": {"system_prompt": "SYS2", "prompt_template": "Q2:{question_2} A:{answer_a_2} B:{answer_b_2}"},
    "pair-math-v1": {"system_prompt": "MATH", "prompt_template": "Q:{question} REF:{ref_answer_1} A:{answer_a} B:{answer_b}"},
    "pair-math-v1-multi-turn": {"system_prompt": "MATH2", "prompt_template": "REF2:{ref_answer_2} A:{answer_a_2} B:{answer_b_2}"},
}


def conversation(tag):
    return [{"role": "user", "content": "q1"}, {"role": "assistant", "content": f"{tag}1"},
            {"role": "user", "content": "q2"}, {"role": "assistant", "content": f"{tag}2"}]


def item(category="writing", turn=1):
    return {"item_id": "x", "question_id": 81, "category": category, "turn": turn,
            "conversation_first": conversation("F"), "conversation_second": conversation("S")}


def test_prompt_uses_the_template_for_the_turn_and_category():
    assert judge.build_prompt(item(), "original", PROMPTS, {}) == "SYS\n\nQ:q1 A:F1 B:S1"
    assert judge.build_prompt(item(turn=2), "original", PROMPTS, {}) == "SYS2\n\nQ2:q2 A:F2 B:S2"
    assert judge.build_prompt(item("math"), "original", PROMPTS, {81: ["r1", "r2"]}) == "MATH\n\nQ:q1 REF:r1 A:F1 B:S1"
    assert judge.build_prompt(item("coding", 2), "original", PROMPTS, {81: ["r1", "r2"]}) == "MATH2\n\nREF2:r2 A:F2 B:S2"


def test_swapped_order_shows_the_second_model_as_assistant_a():
    assert judge.build_prompt(item(), "swapped", PROMPTS, {}) == "SYS\n\nQ:q1 A:S1 B:F1"


def test_parse_verdict_follows_the_fastchat_marker_order():
    assert judge.parse_verdict("Assistant A is better. [[A]]") == "A"
    assert judge.parse_verdict("[[C]]") == "tie"
    assert judge.parse_verdict("[[B]] ... earlier I considered [[C]]") == "B"
    assert judge.parse_verdict("A is better") is None


def test_combine_needs_the_same_model_in_both_orders():
    assert judge.combine("A", "B") == ("first", False)
    assert judge.combine("B", "A") == ("second", False)
    assert judge.combine("tie", "tie") == ("tie", False)
    assert judge.combine("A", "A") == ("tie", True)
    assert judge.combine("A", "tie") == ("tie", True)
    assert judge.combine("A", None) == (None, False)


def test_run_judge_records_every_call_and_resumes_only_unparsed_ones(tmp_path):
    calls = [{"item_id": i, "order": o, "prompt": f"{i}-{o}"} for i in ("a", "b") for o in ("original", "swapped")]
    seen = []

    def flaky(prompt, model, reasoning, timeout):
        seen.append(prompt)
        return ("no marker here" if prompt == "b-swapped" and seen.count(prompt) == 1 else "[[A]]"), "session"

    out = tmp_path / "judgments.jsonl"
    judge.run_judge(calls, out, "m", "low", workers=1, timeout=5, ask=flaky)
    assert len(seen) == 4 and int(judge.read_judgments(out)["verdict"].notna().sum()) == 3
    judge.run_judge(calls, out, "m", "low", workers=1, timeout=5, ask=flaky)
    assert seen[4:] == ["b-swapped"]
    assert judge.read_judgments(out)["verdict"].tolist() == ["A"] * 4
    assert len(out.read_text().splitlines()) == 5


def test_run_judge_stops_after_five_failures_in_a_row(tmp_path):
    calls = [{"item_id": str(i), "order": "original", "prompt": "p"} for i in range(20)]
    attempts = []

    def broken(prompt, model, reasoning, timeout):
        attempts.append(prompt)
        raise RuntimeError("rate limited")

    try:
        judge.run_judge(calls, tmp_path / "j.jsonl", "m", "low", workers=1, timeout=5, ask=broken)
    except SystemExit as stop:
        assert "resume" in str(stop)
    assert len(attempts) == 5
    assert json.loads((tmp_path / "j.jsonl").read_text().splitlines()[0])["error"] == "rate limited"


def test_coverage_table_counts_sampled_and_judged_items_per_category():
    frame = pd.DataFrame({"category": ["math", "math", "writing"], "judge": ["first", None, None]})
    assert report.coverage_table(frame).splitlines()[2:] == ["| math | 2 | 1 |", "| writing | 1 | 0 |"]


def votes(rows):
    return pd.DataFrame(rows, columns=["question_id", "model_a", "model_b", "winner", "judge", "turn", "conversation_a", "conversation_b"])


def test_canonical_label_does_not_depend_on_display_order():
    frame = data.canonical(votes([
        (81, "alpha", "beta", "model_a", "expert_0", 1, conversation("A"), conversation("B")),
        (81, "beta", "alpha", "model_b", "expert_1", 1, conversation("B"), conversation("A")),
        (81, "beta", "alpha", "model_a", "expert_2", 1, conversation("B"), conversation("A")),
        (81, "alpha", "beta", "tie (inconsistent)", "gpt4_pair", 1, conversation("A"), conversation("B")),
    ]))
    assert frame["first"].tolist() == ["alpha"] * 4
    assert frame["label"].tolist() == ["first", "first", "second", "tie"]
    assert frame["inconsistent"].tolist() == [False, False, False, True]


def test_reference_items_take_the_majority_and_drop_split_votes():
    human = data.canonical(votes([
        (81, "beta", "alpha", "model_a", "expert_0", 1, conversation("B"), conversation("A")),
        (81, "alpha", "beta", "model_b", "expert_1", 1, conversation("A"), conversation("B")),
        (81, "alpha", "beta", "tie", "expert_2", 1, conversation("A"), conversation("B")),
        (82, "alpha", "beta", "model_a", "expert_0", 2, conversation("A"), conversation("B")),
        (82, "alpha", "beta", "model_b", "expert_1", 2, conversation("A"), conversation("B")),
    ]))
    items = data.reference_items(human, [{"question_id": 81, "category": "writing"}, {"question_id": 82, "category": "writing"}])
    assert items["item_id"].tolist() == ["81-alpha-beta-t1"]
    row = items.iloc[0]
    assert (row["human"], row["human_votes"]) == ("second", 3)
    assert row["conversation_first"][1]["content"] == "A1" and row["conversation_second"][1]["content"] == "B1"
