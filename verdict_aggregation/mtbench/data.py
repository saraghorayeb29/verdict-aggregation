"""Download the pinned public inputs and build the human reference labels."""
import hashlib
import json
import urllib.request
from pathlib import Path

import pandas as pd

FASTCHAT = "https://raw.githubusercontent.com/lm-sys/FastChat/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/"
DATASET = "https://huggingface.co/datasets/lmsys/mt_bench_human_judgments/resolve/f7d2896d2cc5d80f8b55c2bbc722613555233c25/data/"
FILES = {
    "human.parquet": (DATASET + "human-00000-of-00001-25f4910818759289.parquet", "4877bc46a40929f4082c3c79593700fb897b1d6c7f4c473032694a01322f5769"),
    "gpt4_pair.parquet": (DATASET + "gpt4_pair-00000-of-00001-c0b431264a82ddc0.parquet", "57068327ffb5f8fddb15fedbbfe40b26fe862da2326331e5cf64a42320a00e71"),
    "judge_prompts.jsonl": (FASTCHAT + "data/judge_prompts.jsonl", "fd283293406d024f44c174b094ef48031d0687a4682fd3a56b29b138f80281b6"),
    "question.jsonl": (FASTCHAT + "data/mt_bench/question.jsonl", "119565adbab82227089cefdb44c8d7e2cf04dc0a0ec233634c82e7d4e2a944f7"),
    "reference_answer.jsonl": (FASTCHAT + "data/mt_bench/reference_answer/gpt-4.jsonl", "f957a5bc977badb66885ec970e6cd08527845780313f0995764260e5777b9b3f"),
}
KEY = ["question_id", "first", "second", "turn"]
LABELS = ["first", "second", "tie"]


def fetch(data_dir: Path, files: dict[str, tuple[str, str]] = FILES) -> None:
    """Download each input once and stop if its SHA-256 differs from the pin."""
    data_dir.mkdir(parents=True, exist_ok=True)
    for name, (url, sha256) in files.items():
        path = data_dir / name
        if not path.exists():
            path.write_bytes(urllib.request.urlopen(url, timeout=120).read())
        found = hashlib.sha256(path.read_bytes()).hexdigest()
        if found != sha256:
            raise SystemExit(f"{name}: sha256 {found} differs from the pinned {sha256}")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def canonical(votes: pd.DataFrame) -> pd.DataFrame:
    """Orient each vote by model name, so a label does not depend on which answer was shown first."""
    out = votes.copy()
    swapped = out["model_a"] > out["model_b"]
    out["first"] = out["model_a"].where(~swapped, out["model_b"])
    out["second"] = out["model_b"].where(~swapped, out["model_a"])
    winner = out["winner"].replace({"tie (inconsistent)": "tie"})
    shown = winner.map({"model_a": "first", "model_b": "second", "tie": "tie"})
    out["label"] = shown.where(~swapped, shown.map({"first": "second", "second": "first", "tie": "tie"}))
    out["inconsistent"] = out["winner"] == "tie (inconsistent)"
    return out


def load_votes(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Expert human votes and the released GPT-4 pairwise verdicts, both in canonical orientation."""
    human = canonical(pd.read_parquet(data_dir / "human.parquet"))
    human = human[human["judge"].str.startswith("expert")].reset_index(drop=True)
    gpt4 = canonical(pd.read_parquet(data_dir / "gpt4_pair.parquet"))
    return human, gpt4


def reference_items(human: pd.DataFrame, questions: list[dict]) -> pd.DataFrame:
    """One row per judged item with the majority human label; items with no majority are dropped."""
    category = {q["question_id"]: q["category"] for q in questions}
    rows = []
    for key, group in human.groupby(KEY):
        counts = group["label"].value_counts()
        if len(counts) > 1 and counts.iloc[0] == counts.iloc[1]:
            continue
        first_vote = group.iloc[0]
        flipped = first_vote["model_a"] != key[1]
        rows.append({
            **dict(zip(KEY, key, strict=True)),
            "category": category[key[0]],
            "human": counts.index[0],
            "human_votes": len(group),
            "conversation_first": list(first_vote["conversation_b"] if flipped else first_vote["conversation_a"]),
            "conversation_second": list(first_vote["conversation_a"] if flipped else first_vote["conversation_b"]),
        })
    items = pd.DataFrame(rows)
    items["item_id"] = [f"{r.question_id}-{r.first}-{r.second}-t{r.turn}" for r in items.itertuples()]
    return items


def consensus_items(human: pd.DataFrame, questions: list[dict], min_votes: int) -> pd.DataFrame:
    """Items where at least min_votes experts voted and every one of them gave the same label."""
    votes = human.groupby(KEY)["label"].agg(["nunique", "size"]).reset_index()
    agreed = votes[(votes["size"] >= min_votes) & (votes["nunique"] == 1)][KEY]
    return reference_items(human, questions).merge(agreed, on=KEY)


def equal_allocation(available: dict[str, int], total: int) -> dict[str, int]:
    """The same number of items per stratum; the remainder goes to the largest strata (ties by name), capped at what exists."""
    share = {name: min(total // len(available), count) for name, count in available.items()}
    for name in sorted(available, key=lambda n: (-available[n], n)):
        if sum(share.values()) >= total:
            break
        if share[name] < available[name]:
            share[name] += 1
    return share
