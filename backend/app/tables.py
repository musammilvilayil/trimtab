"""Reads an uploaded table and turns it into numbers for the models."""

import io
import re
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import MAX_CLASSES, MIN_PER_CLASS, MIN_ROWS

TARGET_NAMES = {"target", "class", "label", "outcome", "diagnosis", "result", "y", "output", "species", "churn", "survived", "default"}


class TableError(ValueError):
    """A problem the user can fix. The message is shown to them as it is."""


@dataclass
class Table:
    X: np.ndarray  # rows x columns. Text is stored as codes, missing values as NaN.
    y: np.ndarray  # class codes
    columns: list[str]
    categories: dict[str, list[str]]  # each text column and its values, in code order
    classes: list[str]
    unlabelled: int  # rows left out because the answer was missing

    @property
    def is_text(self) -> np.ndarray:
        return np.array([name in self.categories for name in self.columns])

    def usual(self, name: str) -> float | str | None:
        """The most common text or the middle number. Always a value from the table."""
        values = self.X[:, self.columns.index(name)]
        values = np.sort(values[~np.isnan(values)])
        if not len(values):
            return None
        if name in self.categories:
            return self.categories[name][np.bincount(values.astype(int)).argmax()]
        return float(values[(len(values) - 1) // 2])


def read_table(raw: bytes) -> pd.DataFrame:
    if not raw.strip():
        raise TableError("The file is empty.")
    if b"\0" in raw[:4096]:
        raise TableError("This isn't a CSV file. In Excel, use Save As and choose CSV.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    header = text.lstrip().split("\n", 1)[0]
    separator = max(",;\t|", key=header.count)
    try:
        df = pd.read_csv(io.StringIO(text), sep=separator, na_values=["?"], skipinitialspace=True)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise TableError("The file couldn't be read as a table. Check that every line has the same number of columns.") from error
    df.columns = [str(name).strip() for name in df.columns]
    df = df.dropna(how="all")
    if df.shape[1] < 2:
        raise TableError("Only one column was found. The file needs at least one column to learn from and one to predict.")
    if sum(re.fullmatch(r"-?\d+(\.\d+)*", name) is not None for name in df.columns) > df.shape[1] / 2:
        raise TableError("The first line looks like data. It needs to hold the column names.")
    return df.apply(numbers_with_commas, decimal=separator != ",")


def numbers_with_commas(values: pd.Series, decimal: bool) -> pd.Series:
    """Reads 3,5 and 45,000 and 1,25,000 as numbers. A comma is only a decimal point where it doesn't separate columns."""
    if pd.api.types.is_numeric_dtype(values):
        return values
    text = values.dropna().astype(str).str.strip()
    if not len(text):
        return values
    if decimal and text.str.fullmatch(r"[-+]?\d+(,\d+)?").all():
        return pd.to_numeric(text.str.replace(",", ".")).reindex(values.index)
    if text.str.fullmatch(r"[-+]?\d{1,3}(,\d{2,3})*(\.\d+)?|[-+]?\d+(\.\d+)?").all():
        return pd.to_numeric(text.str.replace(",", "")).reindex(values.index)
    return values


def as_text(values: pd.Series) -> pd.Series:
    """Values as text, with whole numbers written without decimals. Missing values stay missing."""
    present = values.dropna()
    if pd.api.types.is_float_dtype(values) and (present == present.round()).all():
        return present.astype("int64").astype(str).reindex(values.index)
    return present.astype(str).str.strip().reindex(values.index)


def is_number(values: pd.Series) -> bool:
    return pd.api.types.is_numeric_dtype(values) and not pd.api.types.is_bool_dtype(values)


def describe_column(values: pd.Series) -> dict:
    present = values.dropna()
    distinct = int(present.nunique())
    column = {"name": values.name, "missing": int(values.isna().sum()), "distinct": distinct, "use": True, "note": None}
    named_id = re.search(r"(^|[_\s])(id|index)$|^unnamed: 0$", values.name, re.IGNORECASE)
    if is_number(values):
        numbers = present.to_numpy(float)
        counts, edges = np.histogram(numbers, bins=min(12, max(distinct, 1))) if distinct else ([], [0, 0])
        column |= {"kind": "number", "counts": [int(c) for c in counts], "low": float(edges[0]), "high": float(edges[-1])}
        whole = distinct == len(numbers) and distinct > 1 and np.all(numbers == np.round(numbers))
        row_number = whole and (named_id or np.all(np.diff(numbers) == 1))
    else:
        tops = as_text(present).value_counts()
        column |= {"kind": "text", "values": [[str(v), int(c)] for v, c in tops.head(6).items()]}
        row_number = distinct == len(present) and distinct > 1
    if distinct <= 1:
        column |= {"use": False, "note": "Same value in every row"}
    elif row_number:
        column |= {"use": False, "note": "Looks like an ID, different in every row"}
    elif column["kind"] == "text" and distinct > max(50, len(present) * 0.2):
        column |= {"use": False, "note": "Too many different values to learn from"}
    return column


def suggest_target(columns: list[dict]) -> str | None:
    possible = [c["name"] for c in columns if 2 <= c["distinct"] <= MAX_CLASSES]
    named = [name for name in possible if name.lower() in TARGET_NAMES]
    if named:
        return named[-1]
    return columns[-1]["name"] if columns[-1]["name"] in possible else (possible[-1] if possible else None)


def encode(df: pd.DataFrame, columns: list[str], categories: dict[str, list[str]]) -> np.ndarray:
    """Values that were never seen before count as missing."""
    parts = []
    for name in columns:
        values = df[name] if name in df else pd.Series(np.nan, index=df.index)
        if name in categories:
            codes = {value: float(code) for code, value in enumerate(categories[name])}
            parts.append(as_text(values).map(codes).to_numpy(float))
        else:
            parts.append(pd.to_numeric(values, errors="coerce").to_numpy(float))
    return np.column_stack(parts)


def prepare(df: pd.DataFrame, target: str, columns: list[str]) -> Table:
    if target not in df:
        raise TableError("Choose the column to predict.")
    columns = [name for name in df.columns if name in set(columns) and name != target]
    if len(columns) < 2:
        raise TableError("Keep at least two columns to learn from.")
    labelled = df[df[target].notna()]
    answers = as_text(labelled[target])
    counts = answers.value_counts()
    if len(counts) > MAX_CLASSES:
        raise TableError(
            f"{target} has {len(counts)} different values. Choose a column with 2 to {MAX_CLASSES} groups: this app predicts groups, not amounts."
        )
    if len(counts) < 2:
        raise TableError(f"{target} has the same value in every row, so there is nothing to predict.")
    if len(labelled) < MIN_ROWS:
        raise TableError(f"The table has {len(labelled)} usable rows. It needs at least {MIN_ROWS}.")
    rare = counts[counts < MIN_PER_CLASS]
    if len(rare):
        raise TableError(f"Each group in {target} needs at least {MIN_PER_CLASS} rows. Too few: {', '.join(f'{v} ({c})' for v, c in rare.items())}.")
    classes = sorted(counts.index, key=float) if is_number(labelled[target]) else sorted(counts.index)
    categories = {name: sorted(as_text(labelled[name]).dropna().unique()) for name in columns if not is_number(labelled[name])}
    return Table(
        X=encode(labelled, columns, categories),
        y=answers.map({value: code for code, value in enumerate(classes)}).to_numpy(int),
        columns=columns,
        categories=categories,
        classes=list(classes),
        unlabelled=len(df) - len(labelled),
    )


def split(y: np.ndarray, seed: int = 0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """60% to learn from, 20% to judge the cuts on, 20% kept for the final scores. Same mix of classes in each."""
    rng = np.random.default_rng(seed)
    parts = ([], [], [])
    for code in np.unique(y):
        rows = rng.permutation(np.flatnonzero(y == code))
        a, b = round(len(rows) * 0.6), round(len(rows) * 0.8)
        for part, chunk in zip(parts, (rows[:a], rows[a:b], rows[b:])):
            part.append(chunk)
    return tuple(np.sort(np.concatenate(part)) for part in parts)


def keep_share(rows: np.ndarray, y: np.ndarray, share: float, seed: int = 0) -> np.ndarray:
    """A random part of the rows with the same mix of classes."""
    rng = np.random.default_rng(seed)
    kept = [rng.permutation(rows[y[rows] == code])[: int(np.ceil((y[rows] == code).sum() * share))] for code in np.unique(y[rows])]
    return np.sort(np.concatenate(kept))
