"""Settings. The ones read from the environment can be changed without touching the code."""

import os
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
SAMPLES = BACKEND / "samples"
FRONTEND = BACKEND.parent / "frontend" / "dist"

# Uploaded tables, results and model weights stay outside the project folder.
DATA = Path(os.environ.get("XTAB_DATA", Path.home() / ".explainable-tabpfn"))
DATASETS = DATA / "datasets"
PEOPLE = DATA / "people.db"
WEIGHTS = DATA / "models"

MAX_FILE_MB = 25
MIN_ROWS = 60
MIN_PER_CLASS = 10
MAX_CLASSES = 10  # TabPFN v2 handles at most 10

# How much of a table is used at most. TabPFN v2 was built for up to 10,000 rows and 500 columns.
# Without a GPU it is slow, so it gets less.
CPU_LIMITS = {"rows": int(os.environ.get("XTAB_CPU_ROWS", 1000)), "columns": int(os.environ.get("XTAB_CPU_COLUMNS", 30))}
GPU_LIMITS = {"rows": 10_000, "columns": 500}

# rows: predictions explained to check a cut. samples: SHAP samples for each. members: TabPFN's ensemble size.
EFFORTS = {
    "quick": {"rows": 8, "samples": 8, "members": 2},
    "standard": {"rows": 16, "samples": 16, "members": 4},
    "thorough": {"rows": 40, "samples": 32, "members": 4},
}

# How steady the reasons for one prediction are: how much of the main reasons two separate runs agree on.
SETTLED = 0.9
PARTLY_SETTLED = 0.75
# An explanation starts with this many samples and doubles until it settles. Starting lower stops too early:
# in a simulation, a start at 8 claimed 95% agreement where a real second run gave 89%. A start at 16 gave 92%.
FIRST_SAMPLES = 16
MOST_SAMPLES = 64
