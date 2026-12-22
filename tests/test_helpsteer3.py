import csv
import gzip
import json

import numpy as np
import pytest

from verdict_aggregation import panel
from verdict_aggregation.mtbench import cli, helpsteer3, judge

PROMPTS = {"pair-v2": {"system_prompt": "SYS", "prompt_template": "Q:{question} A:{answer_a} B:{answer_b}"}}


def pair(domain, scores, context=None, overall=None):
    return {"domain": domain, "language": "english", "context": context or [{"role": "user", "content": f"q {domain} {scores}"}],
            "response1": "one", "response2": "two", "overall_preference": overall or scores[0],
            "individual_preference": [{"score": s} for s in scores]}


def write_gz(path, rows):
    with gzip.open(path, "wt") as handle:
        handle.writelines(json.dumps(r) + "\n" for r in rows)


def test_tier_needs_three_raters_on_one_side():
    assert helpsteer3.tier([-2, -3, -2]) == "clear"
    assert helpsteer3.tier([2, 1, 3]) == "close"
    assert helpsteer3.tier([2, -1, 3]) is None
    assert helpsteer3.tier([0, 1, 1]) is None
    assert helpsteer3.tier([2, 2]) is None


def test_items_keep_english_domains_orient_the_label_and_share_a_group(tmp_path):
    chat = [{"role": "user", "content": "u1"}, {"role": "assistant", "content": "a1"}, {"role": "user", "content": "u2"}]
    write_gz(tmp_path / "v.gz", [pair("general", [-2, -2, -3], chat), pair("multilingual", [2, 2, 2]),
                                 pair("code", [1, 2, 2], chat), pair("stem", [1, -1, 2])])
    first, second = helpsteer3.load_items(tmp_path / "v.gz")
    assert (first["item_id"], first["human"], first["tier"]) == ("hs3-val-0000", "first", "clear")
    assert (second["item_id"], second["human"], second["tier"]) == ("hs3-val-0002", "second", "close")
    assert first["question_id"] == second["question_id"]
    transcript = "### User:\nu1\n\n### Assistant:\na1\n\n### User:\nu2"
    assert judge.build_prompt(first, "original", PROMPTS, {}) == f"SYS\n\nQ:{transcript} A:one B:two"
    assert judge.build_prompt(first, "swapped", PROMPTS, {}) == f"SYS\n\nQ:{transcript} A:two B:one"
    assert "one" not in json.dumps(helpsteer3.without_text(first))


def test_a_single_message_is_shown_as_it_is():
    assert helpsteer3.render_context([{"role": "user", "content": "hello"}]) == "hello"


def test_draw_is_seeded_proportional_and_takes_what_exists():
    assert helpsteer3.proportional_allocation({"a": 60, "b": 30, "c": 10}, 20) == {"a": 12, "b": 6, "c": 2}
    assert sum(helpsteer3.proportional_allocation({"a": 7, "b": 5, "c": 3}, 10).values()) == 10
    assert helpsteer3.proportional_allocation({"a": 3, "b": 1}, 10) == {"a": 3, "b": 1}
    items = [{"item_id": f"{t}{k:03d}", "tier": t, "category": "general" if k % 3 else "stem"} for t in helpsteer3.TIERS for k in range(60)]
    picked = helpsteer3.draw(items, 30, 1)
    assert picked == helpsteer3.draw(items, 30, 1) != helpsteer3.draw(items, 30, 2)
    assert len({i["item_id"] for i in picked}) == 60
    assert sum(i["tier"] == "clear" and i["category"] == "stem" for i in picked) == 10


def test_balanced_judges_are_two_per_family():
    families = [helpsteer3.shared_errors.family(j) for j in helpsteer3.BALANCED]
    assert sorted(families) == ["Anthropic", "Anthropic", "Google", "Google", "OpenAI", "OpenAI"]


def test_report_splits_the_tiers_and_describes_items_all_judges_miss(tmp_path):
    rng = np.random.default_rng(0)
    judges = [*helpsteer3.BALANCED, "gpt-extra"]
    sample = [{"item_id": f"i{k}", "question_id": f"q{k}", "tier": helpsteer3.TIERS[k % 2], "human": "first",
               "scores": [-1, -1, -2] if k % 2 else [-3, -3, -3], "overall_preference": -1 if k % 2 else -3} for k in range(60)]
    helpsteer3.write_jsonl(sample, tmp_path / "sample.jsonl")
    with (tmp_path / "truth.csv").open("w", newline="") as handle:
        csv.writer(handle).writerows([("item", "label", "group"), *[(s["item_id"], s["human"], s["question_id"]) for s in sample]])
    with (tmp_path / "votes.csv").open("w", newline="") as handle:
        rows = [(s["item_id"], j, "second" if s["item_id"] == "i1" or rng.random() < 0.2 else "tie" if rng.random() < 0.1 else "first")
                for s in sample for j in judges if (s["item_id"], j) != ("i2", "gpt-extra")]
        csv.writer(handle).writerows([("item", "judge", "label"), *rows])
    cli.main(["helpsteer3-report", "--votes", str(tmp_path / "votes.csv"), "--truth", str(tmp_path / "truth.csv"),
              "--sample", str(tmp_path / "sample.jsonl"), "--out", str(tmp_path / "out"), "--replicates", "200"])
    result = json.loads((tmp_path / "out" / "results.json").read_text())
    assert result["items_dropped_incomplete"] == 1
    assert [result["sets"][n]["all"]["items"] for n in ("clear", "close", "both")] == [29, 30, 59]
    assert result["sets"]["both"]["balanced"]["family_pairs"] == {"same": 3, "cross": 12}
    missed = result["all_judges_wrong"]["close"]
    assert missed["item_ids"] == ["i1"]
    assert missed["missed_by_all"]["mean_abs_score"] == pytest.approx(4 / 3, abs=1e-6)
    assert missed["missed_by_all"]["overall_abs_counts"] == {"1": 1, "2": 0, "3": 0}
    data = panel.read_csvs(tmp_path / "votes.csv", tmp_path / "truth.csv")
    wrong = result["sets"]["both"]["wrong_verdicts"]["gpt-5.6-sol"]
    column = data.votes[[i != "i2" for i in data.items], data.judges.index("gpt-5.6-sol")]
    assert wrong["tie"] == int((column == data.labels.index("tie")).sum())
    assert wrong["other_answer"] == int((column == data.labels.index("second")).sum())
