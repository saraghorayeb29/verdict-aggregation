"""Download the pinned crowdsourcing datasets of Zheng et al. (2017) and load one as index arrays."""
import csv
import hashlib
import io
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

URL = "https://zhydhkcws.github.io/crowd_truth_inference/datasets.zip"
SHA256 = "c68ee01613da6dd6e2405c3252b73bb1199bc263909588bf952f57fc7d84323c"
FOLDERS = {"D_Product": "d_jn-product", "D_PosSent": "d_sentiment", "S_Rel": "s4_Relevance", "S_Adult": "s5_AdultContent"}


@dataclass
class Votes:
    """One dataset: a vote is (item, worker, label). `truth` is the gold label per item, or -1; `unvoted_truth` is the gold label of each item that has no vote."""
    name: str
    items: np.ndarray
    workers: np.ndarray
    labels: np.ndarray
    truth: np.ndarray
    label_names: list[str]
    unvoted_truth: np.ndarray

    @property
    def n_items(self) -> int:
        return len(self.truth)

    @property
    def n_workers(self) -> int:
        return int(self.workers.max()) + 1

    @property
    def n_labels(self) -> int:
        return len(self.label_names)


def fetch(data_dir: Path) -> None:
    """Download the archive once, stop if its SHA-256 differs from the pin, and extract the four datasets."""
    data_dir.mkdir(parents=True, exist_ok=True)
    archive = data_dir / "datasets.zip"
    if not archive.exists():
        archive.write_bytes(urllib.request.urlopen(URL, timeout=120).read())
    found = hashlib.sha256(archive.read_bytes()).hexdigest()
    if found != SHA256:
        raise SystemExit(f"datasets.zip: sha256 {found} differs from the pinned {SHA256}")
    with zipfile.ZipFile(io.BytesIO(archive.read_bytes())) as bundle:
        for folder in FOLDERS.values():
            for name in ("answer.csv", "truth.csv"):
                target = data_dir / folder / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(bundle.read(f"datasets/{folder}/{name}"))


def read_rows(path: Path) -> list[list[str]]:
    with path.open(newline="", errors="replace") as handle:
        return list(csv.reader(handle))[1:]


def load(data_dir: Path, name: str) -> Votes:
    """Read one dataset from the extracted archive."""
    answers = read_rows(data_dir / FOLDERS[name] / "answer.csv")
    gold = {row[0]: row[1] for row in read_rows(data_dir / FOLDERS[name] / "truth.csv")}
    return from_rows(name, answers, gold)


def from_rows(name: str, answers: list[list[str]], gold: dict[str, str]) -> Votes:
    """Index items, workers and labels as integers."""
    item_index = {key: i for i, key in enumerate(dict.fromkeys(row[0] for row in answers))}
    worker_index = {key: i for i, key in enumerate(dict.fromkeys(row[1] for row in answers))}
    label_names = sorted({row[2] for row in answers} | set(gold.values()))
    label_index = {key: i for i, key in enumerate(label_names)}
    truth = np.full(len(item_index), -1)
    for key, label in gold.items():
        if key in item_index:
            truth[item_index[key]] = label_index[label]
    return Votes(
        name=name,
        items=np.array([item_index[row[0]] for row in answers]),
        workers=np.array([worker_index[row[1]] for row in answers]),
        labels=np.array([label_index[row[2]] for row in answers]),
        truth=truth,
        label_names=label_names,
        unvoted_truth=np.array([label_index[label] for key, label in gold.items() if key not in item_index], dtype=int),
    )
