"""Scores, and the usual models to compare TabPFN with."""

import time

import numpy as np
from scipy.stats import rankdata
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits


def auc(y: np.ndarray, p: np.ndarray) -> float:
    """Area under the ROC curve. With more than two classes, the average of each class against the rest."""
    found = []
    for code in [1] if p.shape[1] == 2 else range(p.shape[1]):
        ours, ranks = y == code, rankdata(p[:, code])
        n = ours.sum()
        found.append((ranks[ours].sum() - n * (n + 1) / 2) / (n * (len(y) - n)))
    return float(np.mean(found))


def f1(y: np.ndarray, p: np.ndarray) -> float:
    """How right the answers are, with every group counting equally (macro F1)."""
    answers = p.argmax(axis=1)
    groups = np.union1d(y, answers)
    return float(np.mean([2 * ((y == g) & (answers == g)).sum() / ((y == g).sum() + (answers == g).sum()) for g in groups]))


def change(score, y: np.ndarray, before: np.ndarray, after: np.ndarray, rounds: int = 300) -> tuple[float, float, float]:
    """Change of a score, and the 95% range it would fall in with other rows (bootstrap, same rows for both)."""
    rng = np.random.default_rng(0)
    groups = [np.flatnonzero(y == code) for code in np.unique(y)]
    changes = []
    for _ in range(rounds):
        rows = np.concatenate([rng.choice(group, len(group)) for group in groups])
        changes.append(score(y[rows], after[rows]) - score(y[rows], before[rows]))
    low, high = np.percentile(changes, [2.5, 97.5])
    return score(y, after) - score(y, before), float(low), float(high)


def calibration_error(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    """Average gap between how sure the model was and how often it was right."""
    sure, right = p.max(axis=1), p.argmax(axis=1) == y
    group = np.minimum((sure * bins).astype(int), bins - 1)
    return float(sum(abs(sure[group == g].mean() - right[group == g].mean()) * (group == g).mean() for g in np.unique(group)))


def scores(y: np.ndarray, p: np.ndarray) -> dict:
    answers = np.eye(p.shape[1])[y]
    return {
        "auc": auc(y, p),
        "accuracy": float(accuracy_score(y, p.argmax(axis=1))),
        "f1": f1(y, p),
        "brier": float(((p - answers) ** 2).sum(axis=1).mean() / 2),  # halved, so two classes give the usual 0 to 1
        "calibration_error": calibration_error(y, p),
    }


def usual_models(is_text: np.ndarray, seed: int = 0) -> dict:
    numbers, texts = np.flatnonzero(~is_text), np.flatnonzero(is_text)

    def ready():
        return ColumnTransformer(
            [
                ("numbers", make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler()), numbers),
                ("texts", make_pipeline(SimpleImputer(strategy="constant", fill_value=-1), OneHotEncoder(handle_unknown="ignore")), texts),
            ]
        )

    return {
        "Logistic regression": make_pipeline(ready(), LogisticRegression(max_iter=2000)),
        "Random forest": make_pipeline(ready(), RandomForestClassifier(300, random_state=seed)),
        "Gradient boosting": HistGradientBoostingClassifier(categorical_features=is_text, random_state=seed),
    }


def compare_usual_models(X, y, X_test, y_test, is_text, clock=time.process_time) -> list[dict]:
    results = []
    for name, model in usual_models(is_text).items():
        started = clock()
        with threadpool_limits(1):  # tables this small train faster on one core, above all on a busy computer
            p = model.fit(X, y).predict_proba(X_test)
        results.append({"name": name, "seconds": clock() - started, **scores(y_test, p)})
    return results
