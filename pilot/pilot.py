"""Pilot: can TabPFN be given less data without changing the reasons behind its predictions?

Usage: pilot.py <out folder> <dataset> <rows to explain> <units per row> <estimators>

Shapley values are estimated from "units". One unit is one background row plus one random
feature order, walked forwards and backwards. A normal SHAP explanation is the average of
many units, so:
  * splitting the units of one row into two halves gives two independent SHAP runs without
    calling the model again (run-to-run stability);
  * reusing the same units after cutting the data means any change in the explanation comes
    from the cut and not from different random samples.
"""
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import torch
from scipy.stats import spearmanr
from sklearn.datasets import fetch_openml, load_breast_cancer
from sklearn.feature_selection import mutual_info_classif
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OrdinalEncoder

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
torch.set_num_threads(2)

from tabpfn import TabPFNClassifier  # noqa: E402
from tabpfn.constants import ModelVersion  # noqa: E402

out, name = Path(sys.argv[1]), sys.argv[2]
out.mkdir(parents=True, exist_ok=True)
n_explain, n_units, n_estimators = (int(v) for v in sys.argv[3:6])
BATCH = 1000
rng = np.random.default_rng(0)


def load(name):
    if name == "breast_cancer":
        d = load_breast_cancer(as_frame=True)
        return d.data, d.target.to_numpy()
    ids = {"diabetes": 37, "credit-g": 31}
    d = fetch_openml(data_id=ids[name], as_frame=True, parser="auto", data_home=str(out / "data"))
    y = d.target.astype(str)
    return d.data, (y == sorted(y.unique())[-1]).astype(int).to_numpy()


frame, y = load(name)
features = list(frame.columns)
is_cat = np.array([not np.issubdtype(t, np.number) if isinstance(t, np.dtype) else True for t in frame.dtypes])
raw_train, raw_test, y_train, y_test = train_test_split(frame, y, test_size=0.3, stratify=y, random_state=0)


def encode(part, encoder):
    x = part.copy()
    if is_cat.any():
        x.loc[:, is_cat] = encoder.transform(part.loc[:, is_cat].astype(str))
    return x.to_numpy(dtype=np.float64)


encoder = None
if is_cat.any():
    encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    encoder.fit(raw_train.loc[:, is_cat].astype(str))
    frame = frame.astype({c: object for c in frame.columns[is_cat]})
    raw_train = raw_train.astype({c: object for c in frame.columns[is_cat]})
    raw_test = raw_test.astype({c: object for c in frame.columns[is_cat]})
X_train, X_test = encode(raw_train, encoder), encode(raw_test, encoder)
M = X_train.shape[1]

explain = rng.choice(len(X_test), n_explain, replace=False)
unit_rows = rng.integers(0, len(X_train), size=(n_explain, n_units))
unit_orders = np.array([[rng.permutation(M) for _ in range(n_units)] for _ in range(n_explain)])

# Features are ranked on the training rows only, so the test rows never influence the choice.
importance = mutual_info_classif(X_train, y_train, discrete_features=is_cat, random_state=0)
top_half = np.sort(np.argsort(-importance)[: max(3, M // 2)])


def fit(rows, cols, seed):
    model = TabPFNClassifier.create_default_for_version(
        ModelVersion.V2,
        device="cpu",
        n_estimators=n_estimators,
        random_state=seed,
        fit_mode="fit_with_cache",
        categorical_features_indices=[i for i, c in enumerate(cols) if is_cat[c]] or None,
    )
    model.fit(X_train[np.ix_(rows, cols)], y_train[rows])
    return model


def prob(model, X):
    return np.concatenate([model.predict_proba(X[i : i + BATCH])[:, 1] for i in range(0, len(X), BATCH)])


def shapley(model, cols, n_units):
    """Return values[row, unit, feature] over all M features; removed features stay at 0."""
    k = len(cols)
    where = {c: i for i, c in enumerate(cols)}
    rows, spans = [], []
    for i, t in enumerate(explain):
        x = X_test[t, cols]
        for u in range(n_units):
            b = X_train[unit_rows[i, u], cols]
            order = np.array([where[c] for c in unit_orders[i, u] if c in where])
            for path in (order, order[::-1]):
                z = np.tile(b, (k + 1, 1))
                for step, f in enumerate(path):
                    z[step + 1 :, f] = x[f]
                rows.append(z)
                spans.append((i, u, path))
    unique, back = np.unique(np.concatenate(rows), axis=0, return_inverse=True)  # each distinct row is predicted once
    p = prob(model, unique)[back.ravel()].reshape(len(spans), k + 1)
    values = np.zeros((n_explain, n_units, M))
    for (i, u, path), line in zip(spans, p):
        values[i, u, np.asarray(cols)[path]] += np.diff(line) / 2
    start, end = p[:, 0], p[:, -1]
    gap = max(abs(values[i, u].sum() - (end[2 * j] - start[2 * j])) for j, (i, u, _) in enumerate(spans[::2]))
    return values, len(unique), gap


def compare(a, b):
    ra, rb = np.argsort(-np.abs(a)), np.argsort(-np.abs(b))
    return (
        spearmanr(np.abs(a), np.abs(b)).statistic,
        len(set(ra[:3]) & set(rb[:3])) / 3,
        float(ra[0] == rb[0]),
    )


def stratified(share, seed):
    if share == 1:
        return np.arange(len(X_train))
    keep, _ = train_test_split(np.arange(len(X_train)), train_size=share, stratify=y_train, random_state=seed)
    return np.sort(keep)


everything = np.arange(M)
settings = [  # label, share of rows, features, model seed, which random draw of rows
    ("all data", 1, everything, 0, 0),
    ("all data, other seed", 1, everything, 1, 0),
    ("half the rows, draw A", 0.5, everything, 0, 1),
    ("half the rows, draw B", 0.5, everything, 0, 2),
    ("quarter of the rows", 0.25, everything, 0, 1),
    ("half the features", 1, top_half, 0, 0),
    ("half rows + half features", 0.5, top_half, 0, 1),
]

print(f"{name}: {len(X_train)} training rows, {len(X_test)} test rows, {M} features, {is_cat.sum()} categorical")
print("kept when features are halved:", ", ".join(features[c] for c in top_half))
half = n_units // 2
full, log = None, open(out / f"{name}.jsonl", "w", encoding="utf-8")


def rerun_agreement(values, size, repeats=60):
    """Agreement between two independent SHAP runs of `size` units each, per explained row."""
    result = []
    for i in range(len(values)):
        picks = [rng.permutation(values.shape[1])[: 2 * size] for _ in range(repeats)]
        result.append(np.mean([compare(values[i, p[:size]].mean(0), values[i, p[size:]].mean(0)) for p in picks], axis=0))
    return np.array(result)


for label, share, cols, seed, draw in settings:
    rows = stratified(share, seed=draw)
    c0 = time.process_time()
    model = fit(rows, cols, seed)
    c1 = time.process_time()
    p = prob(model, X_test[:, cols])
    c2, w2 = time.process_time(), time.time()
    values, calls, gap = shapley(model, cols, n_units if full is None else half)
    c3, w3 = time.process_time(), time.time()
    if full is None:
        full = values
        for size in sorted({2, 4, 8, half}):
            if 2 * size <= n_units:
                a = rerun_agreement(values, size)
                print(f"  two runs of {size:2} samples: order {a[:, 0].mean():.2f}, same top 3 {a[:, 1].mean():.0%}, same top reason {a[:, 2].mean():.0%} | worst prediction: order {a[:, 0].min():.2f}, best {a[:, 0].max():.2f}")
                log.write(json.dumps(dict(dataset=name, curve=size, order=a[:, 0].tolist(), top3=a[:, 1].tolist(), top1=a[:, 2].tolist())) + "\n")
    a, b = full[:, :half].mean(1), values[:, :half].mean(1)
    pairs = np.array([compare(a[i], b[i]) for i in range(n_explain)])
    flips = np.mean([np.sign(a[i, j]) != np.sign(b[i, j]) for i in range(n_explain) for j in np.argsort(-np.abs(a[i]))[:3]])
    row = dict(
        dataset=name, setting=label, rows=len(rows), features=len(cols),
        auc=roc_auc_score(y_test, p), accuracy=accuracy_score(y_test, p > 0.5), brier=brier_score_loss(y_test, p),
        fit_cpu=c1 - c0, predict_cpu=c2 - c1, explain_cpu=c3 - c2, explain_wall=w3 - w2, model_calls=calls,
        order=pairs[:, 0].tolist(), top3=pairs[:, 1].tolist(), top1=pairs[:, 2].tolist(), sign_flips=float(flips), sum_check=float(gap),
    )
    log.write(json.dumps(row) + "\n")
    log.flush()
    print(
        f"{label:26} {len(rows):4} rows {len(cols):2} features | AUC {row['auc']:.3f} acc {row['accuracy']:.3f} brier {row['brier']:.3f} "
        f"| {1000 * (c3 - c2) / calls:5.1f} ms cpu/call, {1000 * (w3 - w2) / calls:5.1f} ms wall/call, {calls} calls "
        f"| reasons vs all data: order {pairs[:, 0].mean():.2f}, same top 3 {pairs[:, 1].mean():.0%}, same top reason {pairs[:, 2].mean():.0%}, sign flips {flips:.0%} | {gap:.0e}"
    )
print("FINISHED")
