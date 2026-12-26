"""TabPFN v2, fitted on one version of a table."""

import os
from functools import lru_cache

import numpy as np

from .config import CPU_LIMITS, GPU_LIMITS, WEIGHTS

# TabPFN reads these when it is imported. Nothing about the uploaded data leaves this computer.
os.environ.setdefault("TABPFN_DISABLE_TELEMETRY", "1")
os.environ.setdefault("TABPFN_NO_BROWSER", "1")
os.environ.setdefault("TABPFN_MODEL_CACHE_DIR", str(WEIGHTS))

BATCH = 1000


@lru_cache
def device() -> dict:
    """Where the model runs and how large a table it can take there."""
    import torch

    if torch.cuda.is_available():
        return {"name": "cuda", "label": torch.cuda.get_device_name(0), "limits": GPU_LIMITS}
    return {"name": "cpu", "label": "CPU, no GPU", "limits": CPU_LIMITS}


def fit(X: np.ndarray, y: np.ndarray, is_text: np.ndarray, seed: int, members: int):
    """Returns a function that gives the class probabilities for new rows.

    Uses the v2 weights, which are the ones from the Nature paper and can be downloaded without an account.
    """
    from tabpfn import TabPFNClassifier
    from tabpfn.constants import ModelVersion

    WEIGHTS.mkdir(parents=True, exist_ok=True)
    model = TabPFNClassifier.create_default_for_version(
        ModelVersion.V2,
        device=device()["name"],
        n_estimators=members,
        random_state=seed,
        fit_mode="fit_with_cache",
        categorical_features_indices=[int(i) for i in np.flatnonzero(is_text)] or None,
    )
    model.fit(X, y)

    def predict(rows: np.ndarray) -> np.ndarray:
        p = np.concatenate([model.predict_proba(rows[i : i + BATCH]) for i in range(0, len(rows), BATCH)]).astype(float)
        return p / p.sum(axis=1, keepdims=True)

    return predict
