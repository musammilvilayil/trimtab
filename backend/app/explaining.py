"""Predictions for single rows, and the reasons behind them."""

import threading
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import FIRST_SAMPLES, MOST_SAMPLES, PARTLY_SETTLED, SETTLED
from .jobs import model_turn
from .reasons import Plan, shap_samples, stability, top_count
from .tables import Table, encode, prepare


@dataclass
class Ready:
    """TabPFN fitted on the version of a table that passed the checks."""

    predict: object
    table: Table  # only the columns that were kept
    background: np.ndarray  # the rows it learned from, before rows were cut
    test_rows: np.ndarray

    def encode(self, rows: list[dict] | pd.DataFrame) -> np.ndarray:
        return encode(pd.DataFrame(rows), self.table.columns, self.table.categories)


def in_turn(predict):
    """The same model, but it waits while a search is measuring."""

    def wait_and_predict(rows: np.ndarray) -> np.ndarray:
        with model_turn:
            return predict(rows)

    return wait_and_predict


class Shelf:
    """Keeps the last fitted model, so a second prediction doesn't start from nothing."""

    def __init__(self):
        self._lock = threading.Lock()
        self._key, self._ready = None, None

    def get(self, id: str, results: dict, df: pd.DataFrame, fit) -> Ready:
        with self._lock:
            key = (id, results["finished"])
            if key != self._key:
                self._key, self._ready = None, None  # frees the old model first
                model = results["model"]
                table = prepare(df, results["settings"]["target"], model["columns"])
                rows = np.array(model["rows"])
                with model_turn:
                    predict = fit(table.X[rows], table.y[rows], table.is_text, 0, model["members"])
                self._ready = Ready(in_turn(predict), table, table.X[model["background"]], np.array(model["test_rows"]))
                self._key = key
            return self._ready


def predictions(ready: Ready, X: np.ndarray, actual: np.ndarray | None = None) -> list[dict]:
    p = ready.predict(X)
    rows = []
    for i, chances in enumerate(p):
        best = int(chances.argmax())
        row = {"answer": ready.table.classes[best], "confidence": float(chances[best]), "chances": [round(float(c), 4) for c in chances]}
        if actual is not None:
            row["actual"] = ready.table.classes[actual[i]]
        rows.append(row)
    return rows


def level(score: float) -> str:
    return "settled" if score >= SETTLED else "partly" if score >= PARTLY_SETTLED else "unsettled"


def explain(ready: Ready, row: dict, tell, seed: int | None = None) -> None:
    """Adds SHAP samples until the main reasons stop changing, or gives up and says so."""
    seed = int(np.random.default_rng().integers(1_000_000)) if seed is None else seed
    rng = np.random.default_rng(seed)
    x = ready.encode([row])
    chances = ready.predict(x)[0]
    best = int(chances.argmax())
    columns = np.arange(x.shape[1])
    k = top_count(len(columns))
    tell(answer=ready.table.classes[best], confidence=float(chances[best]), chances=chances.round(4).tolist(), classes=ready.table.classes, top=k, seed=seed, samples=0)

    samples = np.empty((0, len(columns)))
    more = FIRST_SAMPLES
    while True:
        values, _ = shap_samples(ready.predict, x, Plan.draw(1, more, ready.background, rng), columns)
        samples = np.concatenate([samples, values[0, :, :, best]])
        steady = stability(samples, k)
        effect, spread = samples.mean(axis=0), 1.96 * samples.std(axis=0, ddof=1) / np.sqrt(len(samples))
        finished = steady["score"] >= SETTLED or len(samples) >= MOST_SAMPLES
        tell(
            samples=len(samples),
            stability=steady["score"],
            level=level(steady["score"]),
            finished=finished,
            usual=float(chances[best] - effect.sum()),  # the average chance of this answer, before looking at the row
            reasons=[
                {
                    "column": name,
                    "value": row.get(name),
                    "effect": float(effect[c]),
                    "low": float(effect[c] - spread[c]),
                    "high": float(effect[c] + spread[c]),
                    "in_top": float(steady["in_top"][c]),
                }
                for c, name in enumerate(ready.table.columns)
            ],
        )
        if finished:
            return
        more = len(samples)
