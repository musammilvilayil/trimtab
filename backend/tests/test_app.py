"""The whole workflow through the web service, from upload to a printed reason, with a fast stand-in for TabPFN."""

import time

import pytest
from fastapi.testclient import TestClient

from app import main, people, store

from .stand_in import fit
from .test_cutting import made_up_table


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "DATASETS", tmp_path / "datasets")
    monkeypatch.setattr(people, "PEOPLE", tmp_path / "people.db")
    monkeypatch.setattr(people, "COST", (2**4, 8, 1))
    monkeypatch.setattr(people, "wrong", {})
    monkeypatch.setattr(main, "fit", fit)
    monkeypatch.setattr(main, "warm_up", lambda: None)
    monkeypatch.setattr(main, "computer", lambda: {"name": "cpu", "label": "Test", "limits": {"rows": 1000, "columns": 30}})
    with TestClient(main.app, base_url="http://localhost") as client:
        assert client.post("/api/first-admin", json={"name": "Ravi", "password": "ravi-secret"}).status_code == 201
        yield client


def wait(client, url, get=lambda body: body):
    for _ in range(600):
        job = get(client.get(url).json())
        if job["state"] not in ("waiting", "running"):
            return job
        time.sleep(0.05)
    raise AssertionError("Took too long")


def upload(client, df, name="patients.csv"):
    return client.post("/api/datasets", files={"file": (name, df.to_csv(index=False))})


def test_from_upload_to_reasons(client):
    df = made_up_table()
    about = upload(client, df).json()
    assert (about["name"], about["target"], about["rows"]) == ("patients", "result", 500)
    url = f"/api/datasets/{about['id']}"
    assert client.get(f"{url}/test-rows").status_code == 409

    columns = [c["name"] for c in about["columns"] if c["use"]]
    assert client.post(f"{url}/analysis", json={"target": "result", "columns": columns}).status_code == 202
    assert wait(client, f"{url}/analysis", lambda body: body["job"])["state"] == "done"
    results = client.get(f"{url}/analysis").json()["results"]
    kept = results["model"]["columns"]
    assert results["chosen"] > 0 and {"dose", "age", "ward"} <= set(kept)
    assert client.get("/api/datasets").json()[0]["result"]["columns"] == [12, len(kept)]

    held_out = client.get(f"{url}/test-rows").json()
    assert len(held_out["rows"]) == results["sizes"]["test"]
    right = sum(r["answer"] == r["actual"] for r in held_out["rows"]) / len(held_out["rows"])
    assert right == pytest.approx(results["versions"][results["chosen"]]["test"]["accuracy"])

    row = held_out["rows"][0]
    job = client.post(f"{url}/explanations", json={"row": row["values"], "seed": 1}).json()
    answer = wait(client, f"/api/explanations/{job['id']}")["progress"]
    assert (answer["answer"], answer["finished"]) == (row["answer"], True)
    assert answer["usual"] + sum(r["effect"] for r in answer["reasons"]) == pytest.approx(row["confidence"], abs=1e-4)

    fields = {f["name"]: f for f in client.get(f"{url}/form").json()}
    assert fields["ward"]["values"] == ["north", "south", "west"]
    assert fields["ward"]["usual"] == df["ward"].mode()[0]
    assert fields["dose"]["usual"] == pytest.approx(df["dose"].median())

    new = df.drop(columns="result").head(5).assign(ward=["north", "south", "west", "roof", None])
    found = client.post(f"{url}/predictions", files={"file": ("new.csv", new.to_csv(index=False))}).json()
    assert len(found["rows"]) == 5 and found["unread"] == 1
    missing = client.post(f"{url}/predictions", files={"file": ("new.csv", new.drop(columns="dose").to_csv(index=False))})
    assert missing.status_code == 422 and "dose" in missing.json()["detail"]

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_problems_are_explained(client):
    df = made_up_table()
    short = upload(client, df.head(12))
    assert short.status_code == 422 and "12 rows" in short.json()["detail"]
    id = upload(client, df).json()["id"]
    bad = client.post(f"/api/datasets/{id}/analysis", json={"target": "age", "columns": list(df.columns)})
    assert bad.status_code == 422 and "groups, not amounts" in bad.json()["detail"]
    assert client.get("/api/datasets/..%2f..%2fsecret").status_code == 404
    assert client.get("/api/datasets", headers={"host": "evil.example"}).status_code == 400


def test_an_analysis_can_be_stopped(client, monkeypatch):
    def slow(*args):
        predict = fit(*args)

        def slowly(rows):
            time.sleep(0.05)
            return predict(rows)

        return slowly

    monkeypatch.setattr(main, "fit", slow)
    df = made_up_table()
    id = upload(client, df).json()["id"]
    client.post(f"/api/datasets/{id}/analysis", json={"target": "result", "columns": list(df.columns)})
    assert client.delete(f"/api/datasets/{id}/analysis").status_code == 204
    assert wait(client, f"/api/datasets/{id}/analysis", lambda body: body["job"])["state"] == "stopped"
    assert client.get(f"/api/datasets/{id}/analysis").json()["results"] is None
