"""The method that decides how far a table can be cut."""

import threading
import time

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import f1_score

from app.comparison import f1
from app.cutting import Limits, find_smallest
from app.jobs import model_turn
from app.tables import TableError, prepare, read_table, split

from .stand_in import fit

EFFORT = {"rows": 12, "samples": 8, "members": 1}
SIZE = {"rows": 1000, "columns": 30}


def made_up_table(rows=500):
    """Three useful columns (one of them text) and nine that are only noise."""
    rng = np.random.default_rng(0)
    df = pd.DataFrame({f"noise {i}": rng.normal(size=rows).round(3) for i in range(9)})
    df["dose"] = rng.normal(size=rows).round(3)
    df["age"] = rng.integers(20, 80, rows)
    df["ward"] = rng.choice(["north", "south", "west"], rows)
    z = 2.2 * df["dose"] + 0.06 * (df["age"] - 50) + df["ward"].map({"north": -1.5, "south": 0, "west": 1.5})
    df["result"] = np.where(rng.random(rows) < 1 / (1 + np.exp(-z)), "ill", "well")
    df.loc[:20, "dose"] = np.nan
    return df


def run(df, limits=Limits(), tell=lambda **news: None):
    return find_smallest(prepare(df, "result", list(df.columns)), limits, EFFORT, fit, SIZE, tell)


def test_noise_is_cut_and_useful_columns_stay():
    result = run(made_up_table())
    chosen = result["versions"][result["chosen"]]
    assert chosen["columns"] < 12
    assert {"dose", "age", "ward"} <= set(result["model"]["columns"])
    assert chosen["auc_ok"] and chosen["f1_ok"] and chosen["reasons_ok"]
    assert chosen["calls"] < result["versions"][0]["calls"]
    assert np.shape(result["overall"]["values"]) == (12, chosen["columns"], 2)


def test_nothing_is_cut_when_no_change_is_allowed():
    result = run(made_up_table(), Limits(auc=-1, f1=-1, reasons=-1))
    assert result["chosen"] == 0
    assert [v["kind"] for v in result["versions"]] == ["whole", "again", "columns", "rows"]
    assert len(result["model"]["columns"]) == 12


@pytest.mark.parametrize("score", ["auc", "f1"])
@pytest.mark.parametrize("again, lowest", [(-0.02, -0.03), (0.02, -0.01)])
def test_a_limit_allows_for_what_changes_anyway(monkeypatch, score, again, lowest):
    changes = iter([0, again, lowest, lowest - 0.001, lowest, lowest - 0.001])
    monkeypatch.setattr("app.cutting.change", lambda what, *_: (next(changes) if what.__name__ == score else 0, 0, 0))
    result = run(made_up_table(), Limits(auc=0.01, f1=0.01, reasons=1))
    assert [v.get(f"{score}_ok") for v in result["versions"]] == [None, None, True, False, True, False]
    assert result["chosen"] == 4


def test_f1_counts_every_group_equally():
    y = np.array([0, 0, 0, 0, 0, 0, 1, 1, 2, 2])
    p = np.eye(3)[[0, 0, 0, 0, 0, 1, 1, 0, 2, 0]]
    assert f1(y, p) == pytest.approx(f1_score(y, p.argmax(axis=1), average="macro"))


def test_work_for_others_gets_its_turn_but_is_not_timed():
    now, others, over = 0.0, 0, threading.Event()

    def someone_else():
        nonlocal now, others
        while not over.is_set():
            with model_turn:
                now += 1000
                others += 1
                time.sleep(0.001)

    def one_second_each(*args):
        predict = fit(*args)

        def slow(rows):
            nonlocal now
            now += 1
            return predict(rows)

        return slow

    thread = threading.Thread(target=someone_else)
    thread.start()
    try:
        table = prepare(made_up_table(), "result", [f"noise {i}" for i in range(4)] + ["dose", "age", "ward"])
        result = find_smallest(table, Limits(), EFFORT, one_second_each, SIZE, lambda **news: None, clock=lambda: now)
    finally:
        over.set()
        thread.join()
    assert others > 20
    assert [v["seconds"] for v in result["versions"]] == [1] * len(result["versions"])
    assert result["cost"]["check"] == len(result["versions"]) * (1 + EFFORT["rows"])


def test_the_three_parts_never_share_a_row():
    y = np.repeat([0, 1, 2], [200, 90, 10])
    parts = split(y)
    together = np.concatenate(parts)
    assert len(together) == len(set(together)) == 300
    assert all(len(np.unique(y[part])) == 3 for part in parts)


def test_stopping_halts_the_work():
    class Stop(Exception):
        pass

    def tell(**news):
        if len(news.get("versions", [])) == 2:
            raise Stop

    with pytest.raises(Stop):
        run(made_up_table(), tell=tell)


def test_tables_that_cannot_work_say_why():
    for raw, words in [
        (b"", "empty"),
        (b"PK\x03\x04\0\0", "CSV"),
        (b"1,2,3\n4,5,6\n", "column names"),
        (b"only\n1\n2\n", "one column"),
    ]:
        with pytest.raises(TableError, match=words):
            read_table(raw)
    df = made_up_table()
    with pytest.raises(TableError, match="groups, not amounts"):
        prepare(df, "age", list(df.columns))
    with pytest.raises(TableError, match="at least 10 rows"):
        prepare(df.assign(result=["rare"] * 3 + ["well"] * 497), "result", list(df.columns))


def test_table_reading_copes_with_real_files():
    df = read_table("Köln;Größe;Klasse\n1;?;ja\n2;3,5;nein\n".encode("cp1252"))
    assert list(df.columns) == ["Köln", "Größe", "Klasse"]
    assert df["Größe"].isna().tolist() == [True, False] and df["Größe"][1] == 3.5
    df = read_table(b'Name,Pay,Bonus,Code\nA,"45,000",10,"7,8"\nB,"1,25,000.50",,x\nC,900,"1,200","1,2"\n')
    assert df["Pay"].tolist() == [45000, 125000.5, 900]
    assert df["Bonus"].fillna(-1).tolist() == [10, -1, 1200]
    assert df["Code"].tolist() == ["7,8", "x", "1,2"]
