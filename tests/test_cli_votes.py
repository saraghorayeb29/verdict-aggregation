import json
import subprocess
import sys


def test_saved_votes_command(tmp_path):
    source = tmp_path / "votes.csv"
    source.write_text("item,worker,label\na,x,pass\na,y,pass\nb,x,fail\nb,y,pass\n")
    result = subprocess.run([sys.executable, "-m", "verdict_aggregation.cli", "aggregate",
                             str(source), "--method", "MV", "--seed", "7"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    rows = json.loads(result.stdout)["items"]
    assert [r["item"] for r in rows] == ["a", "b"]
    assert rows[0]["verdict"] == "pass"
    assert rows[1]["tied_labels"] == ["fail", "pass"]


def test_dawid_skene_and_unvoted_items(tmp_path):
    source = tmp_path / "votes.csv"
    source.write_text("item,worker,label\na,x,pass\na,y,pass\nb,x,fail\nb,y,fail\nd,x,pass\nd,y,fail\n")
    result = subprocess.run([sys.executable, "-m", "verdict_aggregation.cli", "aggregate",
                             str(source), "--method", "D&S", "--items", "a", "b", "c", "d"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    rows = json.loads(result.stdout)["items"]
    assert [r["verdict"] for r in rows[:2]] == ["pass", "fail"]
    assert rows[2]["unvoted"] is True
    assert rows[2]["tied_labels"] == ["fail", "pass"]
    observed = subprocess.run([sys.executable, "-m", "verdict_aggregation.cli", "aggregate",
                               str(source), "--method", "D&S"], capture_output=True, text=True)
    assert [r["posterior"] for r in rows[:2]] == [r["posterior"] for r in json.loads(observed.stdout)["items"][:2]]



def test_unvoted_reporting_universe_does_not_change_fit(tmp_path):
    import numpy as np
    from verdict_aggregation import data, methods

    answers = [[str(i), worker, label] for i, pair in enumerate([
        ("pass", "pass"), ("pass", "pass"), ("pass", "fail"),
        ("pass", "fail"), ("fail", "pass"), ("fail", "fail")])
        for worker, label in zip(("x", "y"), pair)]
    source = tmp_path / "votes.csv"
    source.write_text("item,worker,label\n" + "".join(",".join(row) + "\n" for row in answers))
    votes = data.from_rows("test", answers, {})
    expected = methods.dawid_skene(votes.items, votes.workers, votes.labels,
                                  votes.n_items, votes.n_workers, votes.n_labels)[0]
    voted = [str(i) for i in range(6)]
    missing = ["missing-" + str(i) for i in range(30)]
    interleaved = missing[:10] + ["5", "2"] + missing[10:20] + ["0", "4", "1", "3"] + missing[20:]
    for universe in (voted, voted + missing, interleaved):
        result = subprocess.run([sys.executable, "-m", "verdict_aggregation.cli", "aggregate",
                                 str(source), "--method", "D&S", "--items", *universe],
                                capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        rows = json.loads(result.stdout)["items"]
        assert [row["item"] for row in rows] == universe
        for row in rows:
            values = [row["posterior"][label] for label in votes.label_names]
            if row["item"] in voted:
                np.testing.assert_array_equal(values, expected[int(row["item"])])
            else:
                assert row["unvoted"] is True
                assert values == [0.5, 0.5]
                assert row["tied_labels"] == ["fail", "pass"]


def test_duplicate_vote_refused(tmp_path):
    source = tmp_path / "votes.csv"
    source.write_text("item,worker,label\na,x,pass\na,x,fail\n")
    result = subprocess.run([sys.executable, "-m", "verdict_aggregation.cli", "aggregate", str(source)],
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "duplicate item/worker" in result.stderr
