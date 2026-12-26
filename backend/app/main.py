"""The web service. Slow work runs in the background and the browser asks how far it is."""

import json
import os
import threading
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import explaining, model, people, store
from .accounts import Me, api, door, staff
from .config import EFFORTS, FRONTEND, MAX_FILE_MB, SAMPLES
from .cutting import Limits, find_smallest
from .jobs import Job, Worker
from .tables import TableError, prepare, read_table

EXAMPLES = {
    "diabetes": {"name": "Diabetes", "question": "Who has diabetes?", "about": "768 women, 8 measurements"},
    "german-credit": {"name": "German credit", "question": "Who will pay back a loan?", "about": "1,000 loan requests, 20 details"},
    "breast-cancer": {"name": "Breast cancer", "question": "Is a tumour harmful?", "about": "569 tumours, 30 measurements"},
    "wine": {"name": "Wine", "question": "Which of 3 growers made it?", "about": "178 wines, 13 lab values"},
}

fit = model.fit
computer = model.device
analyses: dict[str, Job] = {}
explanations: OrderedDict[str, Job] = OrderedDict()
analysis_worker, explanation_worker = Worker(), Worker()
shelf = explaining.Shelf()


def warm_up() -> None:
    """Loading TabPFN takes a while, so do it before it is needed."""
    computer()
    import tabpfn  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    threading.Thread(target=warm_up, daemon=True).start()
    yield
    for job in [*analyses.values(), *explanations.values()]:
        job.stop()


app = FastAPI(title="TrimTab", lifespan=lifespan)
# Only answer requests meant for this app, so that other websites can't reach it through the browser.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", *filter(None, os.environ.get("XTAB_HOSTS", "").split(","))])


@app.exception_handler(TableError)
def table_error(request: Request, error: TableError):
    return JSONResponse({"detail": str(error)}, 422)


@app.exception_handler(store.NotFound)
def not_found(request: Request, error: store.NotFound):
    return JSONResponse({"detail": "This table no longer exists, or it isn't shared with you."}, 404)


@app.exception_handler(people.Refused)
def refused(request: Request, error: people.Refused):
    return JSONResponse({"detail": str(error)}, error.status)


def seen(id: str, me: Me) -> str:
    """The id of a table this person may look at. For everybody else it doesn't exist."""
    store.folder(id)
    if not people.rights(me, [id]):
        raise store.NotFound(id)
    return id


def own(id: Annotated[str, Depends(seen)], me: Me) -> str:
    """The id of a table this person may change."""
    if not people.rights(me, [id])[id]["change"]:
        raise HTTPException(403, "You can look at this table, but not change it.")
    return id


def maker(me: Me) -> None:
    if me.role == "viewer":
        raise HTTPException(403, "Viewers can look at tables, but not add any.")


Seen, Own = Annotated[str, Depends(seen)], Annotated[str, Depends(own)]


class Settings(BaseModel):
    target: str
    columns: list[str]
    effort: Literal["quick", "standard", "thorough"] = "quick"
    auc: float = Field(Limits.auc, ge=0, le=0.2)
    f1: float = Field(Limits.f1, ge=0, le=0.5)
    reasons: float = Field(Limits.reasons, ge=0, le=0.5)


class Row(BaseModel):
    row: dict[str, str | float | bool | None]
    seed: int | None = Field(None, ge=0)


def read_upload(file: UploadFile) -> bytes:
    raw = file.file.read(MAX_FILE_MB * 1024 * 1024 + 1)
    if len(raw) > MAX_FILE_MB * 1024 * 1024:
        raise HTTPException(413, f"The file is larger than {MAX_FILE_MB} MB.")
    return raw


def finished_results(id: str) -> dict:
    results = store.results(id)
    if not results:
        raise HTTPException(409, "This table hasn't been analysed yet.")
    return results


def ready_model(id: str) -> explaining.Ready:
    return shelf.get(id, finished_results(id), store.table(id), fit)


def as_records(df) -> list[dict]:
    return json.loads(df.to_json(orient="records", double_precision=10))


@api.get("/computer")
def about_computer():
    info = computer()
    return {"label": info["label"], **info["limits"]}


@api.get("/examples")
def examples():
    return [{"id": id, **about} for id, about in EXAMPLES.items()]


def add_table(me: people.Person, name: str, raw: bytes, source: str | None = None) -> dict:
    about = store.add(name, raw, source)
    people.give(about["id"], me)
    return about


@api.post("/examples/{example}", status_code=201, dependencies=[Depends(maker)])
def add_example(example: str, me: Me):
    if example not in EXAMPLES:
        raise HTTPException(404, "There is no such example.")
    return add_table(me, EXAMPLES[example]["name"], (SAMPLES / f"{example}.csv").read_bytes(), source=example)


@api.get("/datasets")
def datasets(me: Me):
    every = store.every()
    rights = people.rights(me, [d["id"] for d in every])
    return [{**d, **rights[d["id"]], "running": d["id"] in analyses and analyses[d["id"]].active} for d in every if d["id"] in rights]


@api.post("/datasets", status_code=201, dependencies=[Depends(maker)])
def upload(file: UploadFile, me: Me):
    return add_table(me, Path(file.filename or "Table").stem[:80], read_upload(file))


@api.get("/datasets/{id}")
def dataset(id: Seen, me: Me):
    return {**store.about(id), **people.rights(me, [id])[id], "preview": as_records(store.table(id).head(8))}


@api.delete("/datasets/{id}", status_code=204)
def delete(id: Own):
    if job := analyses.pop(id, None):
        job.stop()
    store.delete(id)
    people.forget(id)


@api.get("/datasets/{id}/viewers")
def viewers(id: Own):
    return people.viewers(id)


@api.put("/datasets/{id}/viewers/{viewer}", status_code=204)
def share(id: Own, viewer: str):
    people.share(id, viewer, True)


@api.delete("/datasets/{id}/viewers/{viewer}", status_code=204)
def stop_sharing(id: Own, viewer: str):
    people.share(id, viewer, False)


@api.get("/datasets/{id}/analysis")
def analysis(id: Seen):
    job = analyses.get(id)
    return {"job": job.report() if job else None, "results": None if job and job.active else store.results(id)}


@api.post("/datasets/{id}/analysis", status_code=202)
def analyse(id: Own, settings: Settings):
    if id in analyses and analyses[id].active:
        raise HTTPException(409, "This table is already being analysed.")
    table = prepare(store.table(id), settings.target, settings.columns)

    def work(tell):
        machine = computer()
        clock = time.process_time if machine["name"] == "cpu" else time.perf_counter
        limits = Limits(settings.auc, settings.f1, settings.reasons)
        results = find_smallest(table, limits, EFFORTS[settings.effort], fit, machine["limits"], tell, clock)
        now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        store.save_results(id, {**results, "settings": settings.model_dump(), "finished": now, "computer": machine["label"]})

    analyses[id] = analysis_worker.start(work)
    return analyses[id].report()


@api.delete("/datasets/{id}/analysis", status_code=204)
def stop_analysis(id: Own):
    if id in analyses:
        analyses[id].stop()


@api.get("/datasets/{id}/test-rows")
def test_rows(id: Seen):
    """The rows kept apart from the start: TabPFN has never seen them, and the right answer is known."""
    ready, df = ready_model(id), store.table(id)
    target = store.results(id)["settings"]["target"]
    values = df[df[target].notna()].iloc[ready.test_rows][ready.table.columns]
    found = explaining.predictions(ready, ready.table.X[ready.test_rows], ready.table.y[ready.test_rows])
    return {"columns": ready.table.columns, "classes": ready.table.classes, "rows": [{"values": v, **p} for v, p in zip(as_records(values), found)]}


@api.get("/datasets/{id}/form")
def form(id: Seen):
    """What to ask for when a row is typed in by hand."""
    results, columns = finished_results(id), {c["name"]: c for c in store.about(id)["columns"]}
    table = prepare(store.table(id), results["settings"]["target"], results["model"]["columns"])
    fields = []
    for name in table.columns:
        field = {"name": name, "usual": table.usual(name)}
        if name in table.categories:
            fields.append(field | {"kind": "text", "values": table.categories[name]})
        else:
            fields.append(field | {"kind": "number", "low": columns[name]["low"], "high": columns[name]["high"]})
    return fields


@api.post("/datasets/{id}/predictions")
def predict_file(id: Seen, file: UploadFile):
    results, df = finished_results(id), read_table(read_upload(file))
    if missing := [c for c in results["model"]["columns"] if c not in df]:
        raise TableError(f"The file is missing {'this column' if len(missing) == 1 else 'these columns'}: {', '.join(missing)}.")
    most = computer()["limits"]["rows"] * 2
    if len(df) > most:
        raise TableError(f"The file has {len(df):,} rows. This computer takes at most {most:,} at a time.")
    ready = ready_model(id)
    X, values = ready.encode(df), df[ready.table.columns]
    unread = int(np.isnan(X).sum() - values.isna().to_numpy().sum())
    rows = [{"values": v, **p} for v, p in zip(as_records(values), explaining.predictions(ready, X))]
    return {"columns": ready.table.columns, "classes": ready.table.classes, "rows": rows, "unread": unread}


@api.post("/datasets/{id}/explanations", status_code=202)
def explain(id: Seen, body: Row, me: Me):
    finished_results(id)
    job = explanation_worker.start(lambda tell: explaining.explain(ready_model(id), body.row, tell, body.seed))
    job.asked_by = me.id
    explanations[job.id] = job
    while len(explanations) > 50:
        explanations.popitem(last=False)[1].stop()
    return job.report()


@api.get("/explanations/{job_id}")
def explanation(job_id: str, me: Me):
    job = explanations.get(job_id)
    if not job or job.asked_by != me.id:
        raise HTTPException(404, "This explanation is no longer kept. Ask for it again.")
    return job.report()


@api.delete("/explanations/{job_id}", status_code=204)
def stop_explanation(job_id: str, me: Me):
    if job_id in explanations and explanations[job_id].asked_by == me.id:
        explanations.pop(job_id).stop()


for router in (door, api, staff):
    app.include_router(router)

if FRONTEND.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def page(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "There is nothing here.")
        file = (FRONTEND / path).resolve()
        inside = file.is_relative_to(FRONTEND.resolve()) and file.is_file()
        if inside and file.suffix != ".html":
            return FileResponse(file)
        # The browser asks for this page each time, because an old copy doesn't fit a newer app.
        return FileResponse(FRONTEND / "index.html", headers={"Cache-Control": "no-cache"})
