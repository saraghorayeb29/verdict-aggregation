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



def test_duplicate_vote_refused(tmp_path):
    source = tmp_path / "votes.csv"
    source.write_text("item,worker,label\na,x,pass\na,x,fail\n")
    result = subprocess.run([sys.executable, "-m", "verdict_aggregation.cli", "aggregate", str(source)],
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "duplicate item/worker" in result.stderr
