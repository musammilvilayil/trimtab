"""Compare the pilot's Shapley estimate with the exact values from the official shap library."""
import sys, warnings
from pathlib import Path
import numpy as np, shap, torch
from sklearn.datasets import fetch_openml
from sklearn.model_selection import train_test_split
from tabpfn import TabPFNClassifier
from tabpfn.constants import ModelVersion
warnings.filterwarnings("ignore"); torch.set_num_threads(2)
d = fetch_openml(data_id=37, as_frame=True, parser="auto", data_home=str(Path(sys.argv[1]) / "data"))
X, y = d.data.to_numpy(float), (d.target.astype(str) == "tested_positive").astype(int).to_numpy()
Xa, Xb, ya, yb = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
m = TabPFNClassifier.create_default_for_version(ModelVersion.V2, device="cpu", n_estimators=2, random_state=0, fit_mode="fit_with_cache").fit(Xa, ya)
f = lambda Z: m.predict_proba(np.asarray(Z, float))[:, 1]
rng = np.random.default_rng(3); x, bg = Xb[5], Xa[rng.choice(len(Xa), 5, replace=False)]
exact = shap.explainers.Exact(f, shap.maskers.Independent(bg, max_samples=5))(x[None]).values[0]
rows, paths = [], []
for b in bg:
    for _ in range(16):
        order = rng.permutation(8)
        for path in (order, order[::-1]):
            z = np.tile(b, (9, 1))
            for s, j in enumerate(path): z[s + 1:, j] = x[j]
            rows.append(z); paths.append(path)
u, back = np.unique(np.concatenate(rows), axis=0, return_inverse=True)
p = f(u)[back.ravel()].reshape(-1, 9); mine = np.zeros(8)
for path, line in zip(paths, p): mine[path] += np.diff(line) / len(paths)
print("shap library:", np.round(exact, 4)); print("this pilot  :", np.round(mine, 4))
print(f"largest difference {np.abs(exact - mine).max():.4f}, correlation {np.corrcoef(exact, mine)[0, 1]:.4f}")
print("DONE")
