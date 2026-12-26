"""Finds how far a table can be cut before TabPFN's reasons change.

1. Explain a few predictions with the whole table. These are the reasons to keep.
2. Do it again with nothing cut and only another random seed, to see how much the results vary anyway.
3. Cut columns, least useful first. After each cut, check the ranking (AUC), the answers (F1) and the reasons.
4. Keep the last cut that passes all three checks, then cut rows in the same way.

The checks use rows the model did not learn from. Columns are ranked on the learning rows only, so the rows
used for checking have no say in what gets cut. The test rows are only scored, never used to decide.
"""

import time
from dataclasses import asdict, dataclass
from math import ceil

import numpy as np
from sklearn.feature_selection import mutual_info_classif

from .comparison import auc, change, compare_usual_models, f1, scores
from .jobs import model_turn
from .reasons import Plan, agreement, same_top, shap_samples, top_count, top_reasons
from .tables import Table, keep_share, split

COLUMN_SHARES = (0.75, 0.5, 0.25)
ROW_SHARES = (0.5, 0.25)
FEWEST_COLUMNS = 2
FEWEST_ROWS = 40


@dataclass
class Limits:
    """How much more a cut may change than running TabPFN again changes anyway."""

    auc: float = 0.01  # fall of the AUC: are the likely cases still ranked above the unlikely ones?
    f1: float = 0.03  # fall of the F1: are the answers still right? It moves in steps, one answer in 35 is 0.03
    reasons: float = 0.10  # change of the reasons


def rank_columns(X: np.ndarray, y: np.ndarray, is_text: np.ndarray) -> np.ndarray:
    """Most useful first, by mutual information with the answer."""
    middle = np.array([np.median(c[~np.isnan(c)]) if (~np.isnan(c)).any() else 0 for c in X.T])
    filled = np.where(np.isnan(X), np.where(is_text, -1, middle), X)
    return np.argsort(-mutual_info_classif(filled, y, discrete_features=is_text, random_state=0), kind="stable")


def cap(rows: np.ndarray, y: np.ndarray, most: int) -> np.ndarray:
    return rows if len(rows) <= most else keep_share(rows, y, (most - len(np.unique(y))) / len(rows))


def spread_over_classes(rows: np.ndarray, y: np.ndarray, count: int) -> np.ndarray:
    rows = np.random.default_rng(0).permutation(rows)
    rows = rows[np.argsort(y[rows], kind="stable")]
    return rows[np.linspace(0, len(rows) - 1, min(count, len(rows))).round().astype(int)]


def average_with_range(values: np.ndarray) -> tuple[float, float, float]:
    """The average, and the 95% range it would fall in with other rows (bootstrap)."""
    picks = np.random.default_rng(0).integers(0, len(values), (2000, len(values)))
    low, high = np.percentile(values[picks].mean(axis=1), [2.5, 97.5])
    return float(values.mean()), float(low), float(high)


def score_with_change(name: str, score, y: np.ndarray, before: np.ndarray, after: np.ndarray) -> dict:
    """A score, how far it moved from the whole table, and how far it could have moved with other rows."""
    moved, low, high = change(score, y, before, after)
    return {name: score(y, after), f"{name}_change": moved, f"{name}_change_low": low, f"{name}_change_high": high}


def work(columns: int, share: float) -> float:
    """Rough cost of explaining with this size of table. Only used to estimate the time left."""
    return (2 * columns - 1) * (columns + 1) * (0.5 + 0.5 * share)


def find_smallest(table: Table, limits: Limits, effort: dict, fit, size: dict, tell, clock=time.process_time) -> dict:
    """`fit` makes a model, `size` is the largest table it can take, `tell` reports progress and may stop the work."""
    X, y, is_text = table.X, table.y, table.is_text
    learn, check, test = split(y)
    available = len(learn)
    learn = cap(learn, y, size["rows"])
    check, test = (cap(part, y, max(300, size["rows"] // 5)) for part in (check, test))

    tell(step="comparing", versions=[])
    with model_turn:
        comparison = compare_usual_models(X[learn], y[learn], X[test], y[test], is_text, clock)
    tell(comparison=comparison)

    ranking = rank_columns(X[learn], y[learn], is_text)[: size["columns"]]
    everything = np.sort(ranking)
    k = top_count(len(everything))
    explained = spread_over_classes(check, y, effort["rows"])
    plan = Plan.draw(len(explained), effort["samples"], X[learn], np.random.default_rng(0))
    judged = np.concatenate([check, test])
    tell(everything=[table.columns[c] for c in everything], limits=asdict(limits))

    versions, found = [], []
    column_cuts = sorted({max(FEWEST_COLUMNS, ceil(len(everything) * s)) for s in COLUMN_SHARES} - {len(everything)}, reverse=True)
    row_cuts = [s for s in ROW_SHARES if len(learn) * s >= FEWEST_ROWS]
    started, spent = time.perf_counter(), 0.0
    work_done = 0.0

    def timed(task, *args) -> tuple:
        """Does one task with nothing else using the model, and measures how long it took."""
        nonlocal spent
        with model_turn:
            began = clock()
            result = task(*args)
            took = clock() - began
        spent += took
        return result, took

    def time_left(current: float, still_to_come: float) -> float | None:
        done = work_done + current
        return (time.perf_counter() - started) / done * still_to_come if done else None

    def measure(kind: str, columns: np.ndarray, rows: np.ndarray, later: float, seed: int = 0) -> bool:
        """Fits TabPFN on this version of the table, compares it with the whole table and says if it passes."""
        nonlocal work_done
        size_now = work(len(columns), len(rows) / len(learn))
        name = {"kind": kind, "columns": len(columns), "rows": len(rows), "column_names": [table.columns[c] for c in columns]}
        tell(step="explaining", now=name, part=0.0, seconds_left=time_left(0, size_now + later))
        predict, _ = timed(fit, X[np.ix_(rows, columns)], y[rows], is_text[columns], seed, effort["members"])
        p, _ = timed(predict, X[np.ix_(judged, columns)])

        parts, calls, seconds = [], 0, 0.0
        for i in range(len(explained)):  # one prediction at a time, to report progress and stop quickly
            same_luck = Plan(plan.background[i : i + 1], plan.keys[i : i + 1])
            (values, n), took = timed(shap_samples, predict, X[explained[i : i + 1]], same_luck, columns)
            parts.append(values.mean(axis=1))
            calls += n
            seconds += took
            part = (i + 1) / len(explained)
            tell(part=part, seconds_left=time_left(size_now * part, size_now * (1 - part) + later))
        work_done += size_now
        values = np.concatenate(parts)  # explained row, column, class

        if not found:
            predicted = p[np.searchsorted(check, explained)].argmax(axis=1)
        else:
            predicted = found[0]["predicted"]
        reasons = values[np.arange(len(explained)), :, predicted]
        whole = found[0]["reasons"] if found else reasons
        same, low, high = average_with_range(agreement(whole, reasons, k))
        compared = top_reasons(whole, k) & np.isin(np.arange(X.shape[1]), columns)
        chances = p[: len(check)]
        before = found[0]["chances"] if found else chances
        version = {
            **name,
            **score_with_change("auc", auc, y[check], before, chances),
            **score_with_change("f1", f1, y[check], before, chances),
            "same_reasons": same,
            "same_low": low,
            "same_high": high,
            "same_top": float(same_top(whole, reasons, k).mean()),
            "turned_around": float((np.sign(whole) != np.sign(reasons))[compared].mean()) if compared.any() else 0.0,
            "seconds": seconds / len(explained),
            "calls": calls / len(explained),
            "test": scores(y[test], p[len(check) :]),
        }
        if kind in ("columns", "rows"):
            again = versions[1]
            version["auc_ok"] = version["auc_change"] >= min(0, again["auc_change"]) - limits.auc - 1e-9
            version["f1_ok"] = version["f1_change"] >= min(0, again["f1_change"]) - limits.f1 - 1e-9
            version["reasons_ok"] = same >= again["same_reasons"] - limits.reasons - 1e-9
        versions.append(version)
        found.append({"columns": columns, "rows": rows, "reasons": reasons, "values": values, "predicted": predicted, "chances": chances})
        tell(versions=list(versions))
        return all(version.get(rule, True) for rule in ("auc_ok", "f1_ok", "reasons_ok"))

    def planned(columns: list[int], rows: list[float], width: int) -> float:
        return sum(work(c, 1) for c in columns) + sum(work(width, s) for s in rows)

    full = len(everything)
    measure("whole", everything, learn, work(full, 1) + planned(column_cuts, row_cuts, full))
    measure("again", everything, learn, planned(column_cuts, row_cuts, full), seed=1)
    chosen = 0
    for i, count in enumerate(column_cuts):
        width = len(found[chosen]["columns"])
        if not measure("columns", np.sort(ranking[:count]), learn, planned(column_cuts[i + 1 :], row_cuts, width)):
            break
        chosen = len(versions) - 1
    kept = found[chosen]["columns"]
    for i, share in enumerate(row_cuts):
        if not measure("rows", kept, keep_share(learn, y, share), planned([], row_cuts[i + 1 :], len(kept))):
            break
        chosen = len(versions) - 1

    best = found[chosen]
    whole_seconds = (versions[0]["seconds"] + versions[1]["seconds"]) / 2  # measured twice, so less down to luck
    saved = whole_seconds - versions[chosen]["seconds"]
    names = [table.columns[c] for c in best["columns"]]
    return {
        "versions": versions,
        "chosen": chosen,
        "top": k,
        "limits": asdict(limits),
        "comparison": comparison,
        "classes": table.classes,
        "sizes": {
            "rows": len(y),
            "unlabelled": table.unlabelled,
            "learn": len(learn),
            "learn_available": available,
            "check": len(check),
            "test": len(test),
            "explained": len(explained),
            "samples": effort["samples"],
            "columns": len(table.columns),
            "columns_used": len(everything),
        },
        "overall": {
            "columns": names,
            "values": best["values"][:, best["columns"]].round(5).tolist(),  # explained row, column, class
            "rows": [[readable(table, c, X[r, c]) for c in best["columns"]] for r in explained],
            "levels": levels(X[np.ix_(explained, best["columns"])], X[np.ix_(learn, best["columns"])], is_text[best["columns"]]),
        },
        "cost": {"check": spent, "saved": saved, "pays_off_after": ceil(spent / saved) if chosen and saved > 0 else None},
        "model": {"columns": names, "rows": best["rows"].tolist(), "members": effort["members"], "background": learn.tolist(), "test_rows": test.tolist()},
    }


def readable(table: Table, column: int, value: float):
    """A stored number back as the user wrote it."""
    if np.isnan(value):
        return None
    name = table.columns[column]
    return table.categories[name][int(value)] if name in table.categories else float(value)


def levels(values: np.ndarray, everyone: np.ndarray, is_text: np.ndarray) -> list:
    """How high each number is among the learning rows, from 0 to 1. Text has no high or low."""
    result = np.full(values.shape, np.nan)
    for c in np.flatnonzero(~is_text):
        ordered = np.sort(everyone[~np.isnan(everyone[:, c]), c])
        if len(ordered):
            result[:, c] = (np.searchsorted(ordered, values[:, c], "left") + np.searchsorted(ordered, values[:, c], "right")) / 2 / len(ordered)
    result[np.isnan(values)] = np.nan
    return [[None if np.isnan(v) else round(float(v), 3) for v in row] for row in result]
