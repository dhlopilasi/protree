"""INSECTS abrupt (imbalanced): a real-world stream with documented drift positions.

Source: Souza, dos Reis, Maletzke, Batista (2020), "Challenges in benchmarking stream learning algorithms with
real-world data", Data Mining and Knowledge Discovery, Table 2; files in the USP Data Stream Repository
(https://sites.google.com/view/uspdsrepository, CC BY 4.0), folder INSECTS, file
"INSECTS abrupt_imbalanced.csv". 355,275 rows, 33 numeric features, 6 classes (labels 2, 3, 4, 5, 11, 12 as in
the file), no header. The drift is a change of air temperature: five abrupt change points.

The CSV is not committed (95 MB). On Google Colab (the experimental environment) ``fetch`` downloads it from the
repository's public Drive file and checks its sha256. Rows are read in file order; features and labels are used
as they are (no scaling, no relabelling), like the original code's real streams (protree/data/real_stream.py).
"""
from __future__ import annotations

import csv
import hashlib
import os
import urllib.request
from pathlib import Path

import numpy as np

NAME = "insects_abrupt_imbalanced"
DRIFT_POSITIONS = [83859, 128651, 182320, 242883, 268380]  # Souza et al. 2020, Table 2
N_ROWS = 355275
N_FEATURES = 33
SHA256 = "985a5b46c2cb0e42e48a78d5001b57a79ed64fa69f9e5b0362a34cfb552dbc22"
DRIVE_FILE_ID = "1Z9W2_mwawobXeTihZDTDnFOCtfdgmgDa"  # USP DS Repository / INSECTS / INSECTS abrupt_imbalanced.csv
URL = f"https://drive.usercontent.google.com/download?id={DRIVE_FILE_ID}&export=download&confirm=t"
DEFAULT_PATH = Path(__file__).resolve().parents[1] / "data" / "insects" / "abrupt_imbalanced.csv"


def default_path() -> Path:
    return Path(os.environ.get("INSECTS_CSV", DEFAULT_PATH))


def verify(path: Path, sha256: str = SHA256) -> None:
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if digest != sha256:
        raise ValueError(f"{path}: sha256 {digest} != expected {sha256}; delete it and fetch again")


def fetch(path: Path | None = None) -> Path:
    """Download the CSV if missing, then check its sha256."""
    path = Path(path or default_path())
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(URL, tmp)
        tmp.replace(path)
    verify(path)
    return path


class InsectsStream:
    """Same interface as the synthetic generators that the runner uses: take(n), drift_position, drift_duration."""

    drift_duration = 1

    def __init__(self, path: Path | None = None) -> None:
        path = Path(path or default_path())
        features, labels = [], []
        with open(path, newline="", encoding="utf-8") as fh:
            for line_no, row in enumerate(csv.reader(fh), start=1):
                if not row:
                    continue
                if len(row) != N_FEATURES + 1:
                    raise ValueError(f"{path}:{line_no}: expected {N_FEATURES + 1} columns, got {len(row)}")
                features.append([float(v) for v in row[:-1]])
                labels.append(int(float(row[-1])))
        # one float64 array (~95 MB) instead of 355k Python tuples (~0.5 GB); dicts are built in take()
        self._features = np.array(features, dtype=np.float64).reshape(-1, N_FEATURES)
        self._labels = labels
        self._pos = 0
        self.drift_position = list(DRIFT_POSITIONS)

    def __len__(self) -> int:
        return len(self._labels)

    def take(self, n: int) -> list[tuple[dict[int, float], int]]:
        end = min(self._pos + n, len(self._labels))
        out = [(dict(enumerate(self._features[i].tolist())), self._labels[i]) for i in range(self._pos, end)]
        self._pos = end
        return out
