"""Runs slow work in the background, one job at a time, and reports how far it is."""

import logging
import secrets
import threading
from concurrent.futures import ThreadPoolExecutor

from .tables import TableError

log = logging.getLogger("uvicorn.error")


class Turns:
    """Lets one thread at a time use the model, in the order they asked.

    A search measures its own work by the processor time of the whole app, so nothing else may run while it
    measures. It gives way after every prediction it explains, so others don't have to wait for all of it.
    """

    def __init__(self):
        self._next, self._busy = threading.Lock(), threading.Lock()

    def __enter__(self):
        with self._next:  # whoever is waiting here goes before a thread that has just had its turn
            self._busy.acquire()

    def __exit__(self, *error):
        self._busy.release()


model_turn = Turns()


class Stopped(Exception):
    """The user stopped the job."""


class Job:
    def __init__(self):
        self.id = secrets.token_hex(6)
        self.state = "waiting"  # then running, and one of done, failed or stopped
        self.progress = {}
        self.error = None
        self.asked_by: str | None = None
        self._stop = threading.Event()

    def tell(self, **news) -> None:
        if self._stop.is_set():
            raise Stopped
        self.progress = {**self.progress, **news}

    def stop(self) -> None:
        self._stop.set()
        if self.state == "waiting":
            self.state = "stopped"

    @property
    def active(self) -> bool:
        return self.state in ("waiting", "running")

    def report(self) -> dict:
        return {"id": self.id, "state": self.state, "progress": self.progress, "error": self.error}


class Worker:
    def __init__(self):
        self._pool = ThreadPoolExecutor(1)

    def start(self, work) -> Job:
        """`work` gets job.tell, to report progress with."""
        job = Job()
        self._pool.submit(self._run, job, work)
        return job

    @staticmethod
    def _run(job: Job, work) -> None:
        if job.state == "stopped":
            return
        job.state = "running"
        try:
            work(job.tell)
            job.state = "done"
        except Stopped:
            job.state = "stopped"
        except TableError as error:
            job.error, job.state = str(error), "failed"
        except Exception as error:
            log.exception("A job failed")
            short = isinstance(error, MemoryError) or "not enough memory" in str(error) or "out of memory" in str(error)
            job.error = (
                "This computer ran out of memory. Close some programs, or choose a quicker check, and try again."
                if short
                else "Something went wrong while working on this table. The details are in the window where the app was started."
            )
            job.state = "failed"
