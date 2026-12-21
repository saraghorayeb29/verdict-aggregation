import csv
import io
import json

import numpy as np

from verdict_aggregation import panel
from verdict_aggregation.mtbench import judge


def write_csv(path, header, rows):
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def toy(tmp_path):
    """Six items in three groups. Judge 'good' is always right; 'copy_a' and 'copy_b' make the same two mistakes."""
    truth = ["yes", "no", "yes", "no", "yes", "no"]
    wrong = {"yes": "no", "no": "yes"}
    votes = []
    for i, label in enumerate(truth):
        votes.append((f"i{i}", "good", label))
        for name in ("copy_a", "copy_b"):
            votes.append((f"i{i}", name, wrong[label] if i in (0, 1) else label))
    write_csv(tmp_path / "truth.csv", ["item", "label", "group"], [(f"i{i}", t, f"g{i // 2}") for i, t in enumerate(truth)])
    write_csv(tmp_path / "votes.csv", ["item", "judge", "label"], votes)
    return panel.read_csvs(tmp_path / "votes.csv", tmp_path / "truth.csv")


def test_read_csvs_codes_items_judges_and_groups(tmp_path):
    data = toy(tmp_path)
    assert data.judges == ["copy_a", "copy_b", "good"]
    assert data.labels == ["no", "yes"]
    assert list(data.groups) == [0, 0, 1, 1, 2, 2]
    assert (data.votes >= 0).all()


def test_expected_correct_splits_a_tie_evenly():
    posterior = np.array([[0.5, 0.5], [0.9, 0.1], [0.2, 0.8]])
    assert list(panel.expected_correct(posterior, np.array([0, 0, 0]))) == [0.5, 1.0, 0.0]


def test_two_judges_that_share_mistakes_outvote_the_good_judge(tmp_path):
    result = panel.rank_panels(toy(tmp_path), max_size=3, replicates=200)
    by_panel = {tuple(r["panel"]): r for r in result["panels"]}
    assert by_panel[("good",)]["accuracy"] == 1.0
    assert by_panel[("copy_a", "copy_b", "good")]["accuracy"] == 4 / 6
    assert by_panel[("copy_a", "good")]["accuracy"] == (4 + 2 * 0.5) / 6
    assert result["best"]["panel"] == ["good"]
    assert result["cheapest_tied_with_best"]["size"] == 1


def test_pair_errors_report_fully_shared_mistakes(tmp_path):
    pairs = {tuple(p["judges"]): p for p in panel.pair_errors(toy(tmp_path))}
    assert pairs[("copy_a", "copy_b")]["share_of_errors_shared"] == 1.0
    assert pairs[("copy_a", "copy_b")]["same_wrong_label"] == 1.0
    assert pairs[("copy_a", "good")]["share_of_errors_shared"] == 0.0


def test_missing_verdicts_score_at_chance(tmp_path):
    data = toy(tmp_path)
    data.votes[0, :] = -1
    correct = panel.panel_correct(data, (2,), "MV")
    assert correct[0] == 0.5 and correct[1:].tolist() == [1.0] * 5


def test_dawid_skene_panel_runs(tmp_path):
    result = panel.rank_panels(toy(tmp_path), max_size=2, method="D&S", replicates=100)
    assert result["method"] == "D&S" and len(result["panels"]) == 6


def test_report_and_json_are_written(tmp_path):
    result = panel.rank_panels(toy(tmp_path), max_size=2, calls_per_verdict=2, replicates=100)
    panel.write_report(result, tmp_path / "out")
    saved = json.loads((tmp_path / "out" / "panels.json").read_text())
    assert saved["best"]["calls_per_item"] == 2
    assert "Cheapest panel tied with the best" in (tmp_path / "out" / "panels.md").read_text()


def test_ask_api_reads_chat_and_responses_replies(monkeypatch):
    sent = []

    def fake_urlopen(request, timeout):
        sent.append((request.full_url, dict(request.header_items()), json.loads(request.data)))
        reply = {"choices": [{"message": {"content": "[[A]]"}}], "id": "c1"} if "chat" in request.full_url else \
            {"id": "r1", "output": [{"type": "message", "content": [{"text": "[[B]]"}]}]}
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(judge.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setenv("JUDGE_BASE_URL", "http://localhost:1/v1")
    monkeypatch.setenv("JUDGE_API_KEY", "k")
    assert judge.ask_api("p", "m", "low", 5) == ("[[A]]", "c1")
    assert sent[-1][0].endswith("/chat/completions") and sent[-1][1]["Authorization"] == "Bearer k"
    monkeypatch.setenv("JUDGE_API", "responses")
    monkeypatch.setenv("JUDGE_KEY_HEADER", "api-key")
    assert judge.ask_api("p", "m", "low", 5) == ("[[B]]", "r1")
    assert sent[-1][0].endswith("/responses") and sent[-1][1]["Api-key"] == "k"


def test_complete_items_drops_items_some_judge_skipped(tmp_path):
    data = toy(tmp_path)
    data.votes[0, 1] = -1
    kept, dropped = panel.complete_items(data)
    assert dropped == 1 and len(kept.items) == 5 and list(kept.groups) == [0, 1, 1, 2, 2]
