"""Build the FastChat pairwise judge prompt, run a judge through Hermes Agent, and parse its verdict."""
import json
import os
import re
import subprocess
import urllib.request
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

NEEDS_REFERENCE = {"math", "reasoning", "coding"}
VERDICTS = {"[[A]]": "A", "[[B]]": "B", "[[C]]": "tie"}


def build_prompt(item: dict, order: str, prompts: dict, references: dict) -> str:
    """The unchanged FastChat system prompt and template for this item; order 'swapped' shows the second model as A."""
    name = ("pair-math-v1" if item["category"] in NEEDS_REFERENCE else "pair-v2") + ("-multi-turn" if item["turn"] == 2 else "")
    shown_a, shown_b = ("conversation_second", "conversation_first") if order == "swapped" else ("conversation_first", "conversation_second")
    a, b = item[shown_a], item[shown_b]
    reference = references.get(item["question_id"], ["", ""])
    fields = {
        "question": a[0]["content"], "answer_a": a[1]["content"], "answer_b": b[1]["content"], "ref_answer_1": reference[0],
    }
    if item["turn"] == 2:
        fields |= {
            "question_1": a[0]["content"], "answer_a_1": a[1]["content"], "answer_b_1": b[1]["content"],
            "question_2": a[2]["content"], "answer_a_2": a[3]["content"], "answer_b_2": b[3]["content"], "ref_answer_2": reference[1],
        }
    return prompts[name]["system_prompt"] + "\n\n" + prompts[name]["prompt_template"].format(**fields)


def parse_verdict(response: str) -> str | None:
    """FastChat's rule: the first of [[A]], [[B]], [[C]] found in the response; None when none is present."""
    for marker, verdict in VERDICTS.items():
        if marker in response:
            return verdict
    return None


def combine(original: str | None, swapped: str | None) -> tuple[str | None, bool]:
    """FastChat's conservative rule: a win needs the same model in both orders; a disagreement is a tie."""
    if pd.isna(original) or pd.isna(swapped):
        return None, False
    as_model = {"A": "first", "B": "second", "tie": "tie"}[original]
    swapped_as_model = {"A": "second", "B": "first", "tie": "tie"}[swapped]
    return (as_model, False) if as_model == swapped_as_model else ("tie", True)


def ask_hermes(prompt: str, model: str, reasoning: str, timeout: int) -> tuple[str, str | None]:
    """One fresh Hermes Agent session with user config, memory and rules off; returns the reply and the session id."""
    command = ["hermes", "chat", "-Q", "--safe-mode", "--provider", "openai-codex", "--source", "tool", "--max-turns", "1",
               "-t", "clarify", "--reasoning", reasoning, "-m", model, "--query-file", "-"]
    done = subprocess.run(command, input=prompt, capture_output=True, text=True, timeout=timeout, check=False)
    session = re.search(r"session_id: (\S+)", done.stderr)
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip()[-300:] or f"exit {done.returncode}")
    return done.stdout.strip(), session.group(1) if session else None


def ask_api(prompt: str, model: str, reasoning: str, timeout: int) -> tuple[str, str | None]:
    """One call to an OpenAI-compatible API. JUDGE_BASE_URL, JUDGE_API_KEY, JUDGE_API (chat or responses) and
    JUDGE_KEY_HEADER (Authorization or api-key) come from the environment, so no endpoint or key lives in the code."""
    base, key = os.environ["JUDGE_BASE_URL"].rstrip("/"), os.environ["JUDGE_API_KEY"]
    header = os.environ.get("JUDGE_KEY_HEADER", "Authorization")
    headers = {"Content-Type": "application/json", header: f"Bearer {key}" if header == "Authorization" else key}
    if os.environ.get("JUDGE_API", "chat") == "responses":
        url, body = f"{base}/responses", {"model": model, "input": prompt, "reasoning": {"effort": reasoning}}
    else:
        url, body = f"{base}/chat/completions", {"model": model, "messages": [{"role": "user", "content": prompt}],
                                                 "reasoning_effort": reasoning}
    request = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        reply = json.load(response)
    if "choices" in reply:
        return reply["choices"][0]["message"]["content"] or "", reply.get("id")
    text = "".join(part.get("text", "") for item in reply.get("output", []) if item.get("type") == "message"
                   for part in item.get("content", []))
    return text, reply.get("id")


def run_judge(calls: list[dict], out_path: Path, model: str, reasoning: str, workers: int, timeout: int, ask=ask_hermes) -> None:
    """Judge every call that has no parsed verdict yet; append each result at once; stop after five failures in a row."""
    done = {(row["item_id"], row["order"]) for row in read_judgments(out_path).to_dict("records") if pd.notna(row["verdict"])}
    todo = [call for call in calls if (call["item_id"], call["order"]) not in done]
    lock, failures = threading.Lock(), [0]

    def judge_one(call: dict) -> None:
        if failures[0] >= 5:
            return
        row = {"item_id": call["item_id"], "order": call["order"], "model": model, "reasoning": reasoning}
        try:
            row["response"], row["session_id"] = ask(call["prompt"], model, reasoning, timeout)
            row["verdict"] = parse_verdict(row["response"])
            failed = False
        except Exception as error:
            row["verdict"], row["error"], failed = None, str(error), True
        with lock:
            failures[0] = failures[0] + 1 if failed else 0
            with out_path.open("a") as handle:
                handle.write(json.dumps(row) + "\n")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(judge_one, todo))
    if failures[0] >= 5:
        raise SystemExit("stopped after five failed calls in a row; rerun the same command to resume")


def read_judgments(path: Path) -> pd.DataFrame:
    """All recorded calls, keeping the latest parsed verdict per item and order."""
    columns = ["item_id", "order", "model", "reasoning", "response", "session_id", "verdict", "error"]
    if not path.exists():
        return pd.DataFrame(columns=columns)
    rows = pd.DataFrame([json.loads(line) for line in path.read_text().splitlines() if line.strip()]).reindex(columns=columns)
    return rows.sort_values("verdict", na_position="first", kind="stable").drop_duplicates(["item_id", "order"], keep="last")
