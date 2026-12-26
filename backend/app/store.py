"""Keeps every uploaded table, and what was found in it, in a folder of its own."""

import json
import re
import secrets
import shutil
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .config import DATASETS, MIN_ROWS
from .tables import TableError, describe_column, read_table, suggest_target


class NotFound(KeyError):
    pass


def folder(id: str) -> Path:
    path = DATASETS / id
    if not re.fullmatch(r"[0-9a-f]{12}", id) or not (path / "about.json").exists():
        raise NotFound(id)
    return path


def write(path: Path, content: dict) -> None:
    """In one move, so that a crash can't leave half a file."""
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    draft.replace(path)


def add(name: str, raw: bytes, source: str | None = None) -> dict:
    df = read_table(raw)
    if len(df) < MIN_ROWS:
        raise TableError(f"The table has {len(df)} {'row' if len(df) == 1 else 'rows'}. It needs at least {MIN_ROWS}.")
    columns = [describe_column(df[column]) for column in df.columns]
    id = secrets.token_hex(6)
    about = {
        "id": id,
        "name": name,
        "source": source,
        "added": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": len(df),
        "columns": columns,
        "target": suggest_target(columns),
    }
    path = DATASETS / id
    path.mkdir(parents=True)
    (path / "table.csv").write_bytes(raw)
    write(path / "about.json", about)
    return about


def about(id: str) -> dict:
    return json.loads((folder(id) / "about.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=3)
def table(id: str) -> pd.DataFrame:
    return read_table((folder(id) / "table.csv").read_bytes())


def save_results(id: str, results: dict) -> None:
    write(folder(id) / "results.json", results)


def results(id: str) -> dict | None:
    path = folder(id) / "results.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def every() -> list[dict]:
    """Newest first, with just enough for a list."""
    found = []
    for path in DATASETS.glob("*/about.json"):
        info, result = about(path.parent.name), results(path.parent.name)
        summary = None
        if result:
            first, best = result["versions"][0], result["versions"][result["chosen"]]
            summary = {"target": result["settings"]["target"], "columns": [first["columns"], best["columns"]], "rows": [first["rows"], best["rows"]], "auc": best["test"]["auc"]}
        found.append({"id": info["id"], "name": info["name"], "added": info["added"], "rows": info["rows"], "columns": len(info["columns"]), "result": summary})
    return sorted(found, key=lambda d: d["added"], reverse=True)


def delete(id: str) -> None:
    shutil.rmtree(folder(id))
    table.cache_clear()
