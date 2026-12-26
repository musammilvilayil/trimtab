"""SHAP values by sampling, and how far to trust them.

One sample starts from a random background row and turns it into the explained row one column at a time, in a
random order and then in the reverse order. How far the prediction moves when a column changes is that column's
share. The average over many samples is the SHAP value (shap.PermutationExplainer works the same way).

Every sample is kept. The spread between them shows how settled an explanation is, with no extra model calls.
"""

from dataclasses import dataclass

import numpy as np

MODEL_ROWS = 600  # rows sent to the model at a time. Small enough to show progress and to stop quickly


@dataclass
class Plan:
    """The random choices behind a set of samples.

    Using one plan on two models, or on a table and a smaller version of it, means the two explanations
    can only differ because of that change and not because of luck.
    """

    background: np.ndarray  # explained row, sample, column
    keys: np.ndarray  # explained row, sample, column: sorting these gives the order of the columns

    @classmethod
    def draw(cls, rows: int, samples: int, background: np.ndarray, rng: np.random.Generator) -> "Plan":
        picks = rng.integers(0, len(background), (rows, samples))
        return cls(background[picks], rng.random((rows, samples, background.shape[1])))


def distinct_rows(rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each different row once, and where to find it for every original row. Compares bytes, so NaN equals NaN."""
    rows = np.ascontiguousarray(rows)
    _, first, back = np.unique(rows.view(np.dtype((np.void, rows.dtype.itemsize * rows.shape[1]))).ravel(), return_index=True, return_inverse=True)
    return rows[first], back.ravel()


def shap_samples(predict, X: np.ndarray, plan: Plan, columns: np.ndarray) -> tuple[np.ndarray, int]:
    """SHAP samples for each row of X with a model that only sees `columns`.

    Returns values[explained row, sample, column, class] and the number of rows sent to the model.
    Columns the model doesn't see get 0.
    """
    n, samples, width = plan.keys.shape
    k = len(columns)
    chunk = max(1, MODEL_ROWS // (samples * 2 * (k + 1)))
    values, calls = None, 0
    for start in range(0, n, chunk):
        part = slice(start, start + chunk)
        place = plan.keys[part][..., columns].argsort(axis=-1).argsort(axis=-1)  # when each column is changed
        steps = np.arange(k + 1)[:, None]
        changed = np.stack([place[:, :, None] < steps, (k - 1 - place)[:, :, None] < steps], axis=2)
        rows = np.where(changed, X[part][:, None, None, None, columns], plan.background[part][:, :, None, None, columns])
        unique, back = distinct_rows(rows.reshape(-1, k))
        calls += len(unique)
        p = predict(unique)[back].reshape(*rows.shape[:-1], -1)  # row, sample, direction, step, class
        moved = np.diff(p, axis=3)
        there = np.take_along_axis(moved[:, :, 0], place[..., None], axis=2)
        reverse = np.take_along_axis(moved[:, :, 1], (k - 1 - place)[..., None], axis=2)
        if values is None:
            values = np.zeros((n, samples, width, p.shape[-1]))
        values[part][:, :, columns] = (there + reverse) / 2
    return values, calls


def top_count(columns: int) -> int:
    """How many top reasons to compare: 3, or fewer for a narrow table where 3 would match by luck."""
    return min(3, max(1, columns // 2))


def top_reasons(values: np.ndarray, k: int) -> np.ndarray:
    """True for the k columns with the largest effect, in the last axis. A column with no effect is never a reason."""
    size = np.abs(values)
    rank = (-size).argsort(axis=-1, kind="stable").argsort(axis=-1, kind="stable")
    return (rank < k) & (size > 0)


def same_top(a: np.ndarray, b: np.ndarray, k: int) -> np.ndarray:
    """Share of the top k columns that two explanations have in common, however large or small they are."""
    return (top_reasons(a, k) & top_reasons(b, k)).sum(axis=-1) / k


def agreement(a: np.ndarray, b: np.ndarray, k: int) -> np.ndarray:
    """How much of two explanations is the same, from 0 to 1.

    Compares the top k reasons of both. A reason stays the same if the same column pushes in the same direction.
    Reasons count by their size, so two tiny ones that swap places hardly matter.
    """
    in_a, in_b = top_reasons(a, k), top_reasons(b, k)
    shared = in_a & in_b & (np.sign(a) == np.sign(b))
    total = (np.abs(a) * in_a + np.abs(b) * in_b).sum(axis=-1)
    return np.where(total > 0, ((np.abs(a) + np.abs(b)) * shared).sum(axis=-1) / np.where(total > 0, total, 1), 1.0)


def stability(samples: np.ndarray, k: int, rounds: int = 200, seed: int = 0) -> dict:
    """Would another run give the same reasons?

    Splits the samples of one explanation in two, as if it had been run twice, and compares the halves. Doing
    this over many random splits gives the average agreement between two runs of half the size. The explanation
    shown uses all the samples, so it is at least this steady.
    """
    n, half = len(samples), len(samples) // 2
    order = np.random.default_rng(seed).random((rounds, n)).argsort(axis=1)
    halves = np.stack([samples[order[:, :half]].mean(axis=1), samples[order[:, half : 2 * half]].mean(axis=1)])
    return {
        "score": float(agreement(halves[0], halves[1], k).mean()),
        "in_top": top_reasons(halves, k).mean(axis=(0, 1)),  # how often each column was a top reason
    }
