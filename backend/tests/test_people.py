"""Who gets in, and what each role may do, through the web service."""

import sqlite3
import time

import pytest
from fastapi.testclient import TestClient

from app import main, people

from .test_app import client, upload, wait  # noqa: F401
from .test_cutting import made_up_table

SETTINGS = {"target": "result", "columns": ["dose", "age", "ward"]}


def browser(name=None):
    """Another browser, signed in as someone. Everybody's password is their name and "-secret"."""
    it = TestClient(main.app, base_url="http://localhost")
    if name:
        assert it.post("/api/sign-in", json={"name": name, "password": f"{name.lower()}-secret"}).status_code == 200
    return it


@pytest.fixture
def ravi(client):  # noqa: F811
    """An admin, who has added the users Asha and Binu and the viewer Meera."""
    client.ids = {}
    for name, role in [("Asha", "user"), ("Binu", "user"), ("Meera", "viewer")]:
        answer = client.post("/api/people", json={"name": name, "role": role, "password": f"{name.lower()}-secret"})
        assert answer.status_code == 201
        client.ids[name] = answer.json()["id"]
    return client


def test_nothing_works_without_signing_in(ravi):
    paths = main.app.openapi()["paths"]
    calls = {(method, path) for path, methods in paths.items() for method in methods if path.startswith("/api/")}
    closed = calls - {("get", "/api/me"), ("post", "/api/first-admin"), ("post", "/api/sign-in"), ("post", "/api/sign-out")}
    assert len(closed) == len(calls) - 4 and len(closed) > 20
    stranger = browser()
    for method, path in closed:
        assert stranger.request(method, path.replace("{", "").replace("}", "")).status_code == 401, (method, path)
    assert stranger.get("/api/me").json() == {"person": None, "first": False}
    assert stranger.post("/api/first-admin", json={"name": "Eve", "password": "eve-secret"}).status_code == 409


def test_signing_in_and_out(ravi, monkeypatch):
    it = browser()
    for name, password in [("Asha", "wrong-one"), ("Nobody", "asha-secret")]:
        answer = it.post("/api/sign-in", json={"name": name, "password": password})
        assert answer.status_code == 422 and answer.json()["detail"] == "The name or the password is wrong."
    answer = it.post("/api/sign-in", json={"name": "  asha ", "password": "asha-secret"})
    assert answer.json()["name"] == "Asha" and {"HttpOnly", "SameSite=strict"} <= set(answer.headers["set-cookie"].split("; "))
    assert "max-age" not in answer.headers["set-cookie"].lower()
    assert it.get("/api/datasets").status_code == 200
    assert it.post("/api/datasets", headers={"sec-fetch-site": "same-site"}).status_code == 403  # another port on this computer
    token = it.cookies["trimtab"]
    assert it.post("/api/sign-out").status_code == 204
    assert browser().get("/api/datasets", headers={"cookie": f"trimtab={token}"}).status_code == 401

    for _ in range(people.TRIES):
        assert it.post("/api/sign-in", json={"name": "Asha", "password": "wrong-one"}).status_code == 422
    assert it.post("/api/sign-in", json={"name": "Asha", "password": "asha-secret"}).status_code == 429
    assert browser("Binu").get("/api/datasets").status_code == 200
    now = time.monotonic()
    monkeypatch.setattr(people.time, "monotonic", lambda: now + people.PAUSE + 1)
    asha = browser("Asha")
    later = time.time() + people.SIGNED_IN + 1
    monkeypatch.setattr(people.time, "time", lambda: later)
    assert asha.get("/api/datasets").status_code == 401


def test_what_each_role_may_do(ravi):
    asha, binu, meera = browser("Asha"), browser("Binu"), browser("Meera")
    id = upload(asha, made_up_table()).json()["id"]
    url = f"/api/datasets/{id}"
    sees = lambda who: [d["id"] for d in who.get("/api/datasets").json()]  # noqa: E731

    # Before it is shared, only its owner and the admin know that the table exists.
    assert (sees(asha), sees(ravi), sees(binu), sees(meera)) == ([id], [id], [], [])
    for who in (binu, meera):
        for method, path in [("GET", url), ("GET", f"{url}/analysis"), ("DELETE", url), ("GET", f"{url}/viewers"), ("POST", f"{url}/analysis")]:
            assert who.request(method, path, json=SETTINGS if method == "POST" else None).status_code == 404, (method, path)
    assert ravi.get("/api/datasets").json()[0]["owner"] == "Asha"

    # Users can't share it with each other, only with viewers.
    assert [v["name"] for v in asha.get(f"{url}/viewers").json()] == ["Meera"]
    assert asha.put(f"{url}/viewers/{ravi.ids['Binu']}").status_code == 409
    assert asha.put(f"{url}/viewers/{ravi.ids['Meera']}").status_code == 204
    assert asha.get("/api/datasets").json()[0]["shared"] == ["Meera"]

    assert asha.post(f"{url}/analysis", json=SETTINGS).status_code == 202
    assert wait(asha, f"{url}/analysis", lambda body: body["job"])["state"] == "done"

    # The viewer sees the result and gets predictions, but changes nothing.
    seen = meera.get(url).json()
    assert (seen["owner"], seen["mine"], seen["change"], seen["shared"]) == ("Asha", False, False, [])
    row = meera.get(f"{url}/test-rows").json()["rows"][0]["values"]
    job = meera.post(f"{url}/explanations", json={"row": row, "seed": 1}).json()
    assert wait(meera, f"/api/explanations/{job['id']}")["state"] == "done"
    assert asha.get(f"/api/explanations/{job['id']}").status_code == 404
    refused = [("DELETE", url), ("POST", f"{url}/analysis"), ("DELETE", f"{url}/analysis"), ("GET", f"{url}/viewers"), ("POST", "/api/examples/wine")]
    for method, path in refused:
        assert meera.request(method, path, json=SETTINGS if path == f"{url}/analysis" and method == "POST" else None).status_code == 403, (method, path)
    assert upload(meera, made_up_table()).status_code == 403
    for who in (asha, meera):
        assert who.get("/api/people").status_code == 403
        assert who.post("/api/people", json={"name": "Eve", "role": "admin", "password": "eve-secret"}).status_code == 403

    # A user who becomes a viewer keeps seeing their own tables. A viewer who becomes a user loses the shared ones.
    assert ravi.patch(f"/api/people/{ravi.ids['Asha']}", json={"role": "viewer"}).status_code == 204
    assert sees(asha) == [id] and asha.delete(url).status_code == 403
    assert ravi.patch(f"/api/people/{ravi.ids['Meera']}", json={"role": "user"}).status_code == 204
    assert sees(meera) == [] and meera.get(url).status_code == 404
    assert ravi.delete(url).status_code == 204
    assert ravi.get("/api/datasets").json() == []


def test_managing_people(ravi, tmp_path):
    me = ravi.get("/api/me").json()["person"]
    assert ravi.patch(f"/api/people/{me['id']}", json={"role": "user"}).status_code == 409
    assert ravi.patch(f"/api/people/{me['id']}", json={"password": "new-secret"}).status_code == 409
    assert ravi.delete(f"/api/people/{me['id']}").status_code == 409
    for person, status in [({"name": "ASHA", "password": "long-enough"}, 409), ({"name": "Dev", "password": "short"}, 422), ({"name": "  ", "password": "long-enough"}, 422)]:
        assert ravi.post("/api/people", json={"role": "user", **person}).status_code == status

    # A role and a password that are sent together are both changed, or neither is.
    assert ravi.patch(f"/api/people/{ravi.ids['Asha']}", json={"role": "viewer", "password": "short"}).status_code == 422
    assert ravi.get("/api/people").json()[1]["role"] == "user"

    # A new password from the admin ends every sign-in. One's own new password keeps this browser signed in.
    asha, phone = browser("Asha"), browser("Asha")
    assert asha.put("/api/me/password", json={"old": "wrong-one", "new": "asha-secret-2"}).status_code == 422
    assert asha.put("/api/me/password", json={"old": "asha-secret", "new": "asha-secret-2"}).status_code == 204
    assert (asha.get("/api/datasets").status_code, phone.get("/api/datasets").status_code) == (200, 401)
    assert ravi.patch(f"/api/people/{ravi.ids['Asha']}", json={"password": "asha-secret"}).status_code == 204
    assert asha.get("/api/datasets").status_code == 401

    # Nobody can read a password from the file.
    with sqlite3.connect(tmp_path / "people.db") as db:
        assert "secret" not in str(db.execute("SELECT * FROM people").fetchall())
    db.close()

    # The tables of someone who is removed go to the admin, and their sign-in ends at once.
    asha = browser("Asha")
    id = upload(asha, made_up_table()).json()["id"]
    assert {p["name"]: p["tables"] for p in ravi.get("/api/people").json()} == {"Ravi": 0, "Asha": 1, "Binu": 0, "Meera": 0}
    assert ravi.delete(f"/api/people/{ravi.ids['Asha']}").status_code == 204
    assert asha.get("/api/datasets").status_code == 401
    assert ravi.get(f"/api/datasets/{id}").json()["mine"] is True


def test_there_is_always_an_admin(ravi):
    """Two admins who remove each other at the same moment: the second one is no longer an admin by then."""
    assert ravi.patch(f"/api/people/{ravi.ids['Binu']}", json={"role": "admin"}).status_code == 204
    me = ravi.get("/api/me").json()["person"]
    both = [people.Person(me["id"], "Ravi", "admin"), people.Person(ravi.ids["Binu"], "Binu", "admin")]
    people.remove(both[1].id, both[0])
    with pytest.raises(people.Refused):
        people.remove(both[0].id, both[1])
    assert [p["name"] for p in people.everyone() if p["role"] == "admin"] == ["Ravi"]


def test_earlier_tables_go_to_the_first_admin(client):  # noqa: F811
    id = upload(client, made_up_table()).json()["id"]
    people.PEOPLE.unlink()  # as if accounts had just been added to the app
    assert client.get("/api/me").json() == {"person": None, "first": True}
    assert client.post("/api/first-admin", json={"name": "Asha", "password": "asha-secret"}).status_code == 201
    assert client.get(f"/api/datasets/{id}").json()["mine"] is True
