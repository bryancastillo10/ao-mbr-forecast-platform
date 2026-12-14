"""One bounded local worker with a cross-process SQLite ownership lease."""

import logging
import sqlite3
from contextlib import closing
from pathlib import Path
from threading import Event, Thread
from typing import Protocol

from src.errors.exceptions import ApplicationError

logger = logging.getLogger(__name__)


class Executable[PinT, ResultT](Protocol):
    def execute(self, job_id: str, pinned: PinT) -> ResultT: ...


class WorkerJobs[PinT, ResultT](Protocol):
    @property
    def root(self) -> Path: ...
    def initialize(self) -> None: ...
    def recover(self) -> None: ...
    def claim(self) -> tuple[str, PinT] | None: ...
    def finish(
        self, job_id: str, result: ResultT | None, error: str | None
    ) -> None: ...


class LocalJobWorker[PinT, ResultT]:
    def __init__(
        self,
        service: Executable[PinT, ResultT],
        jobs: WorkerJobs[PinT, ResultT],
        known_codes: set[str],
    ) -> None:
        self.service = service
        self.jobs = jobs
        self.known_codes = known_codes
        self.stopping = Event()
        self.ready = Event()
        self.available = False
        self.thread = Thread(target=self._run, name="dataset-worker", daemon=True)

    def start(self) -> None:
        self.thread.start()
        self.ready.wait(5)

    def stop(self) -> None:
        self.available = False
        self.stopping.set()
        # An active bounded read finishes before the ownership lease is released.
        self.thread.join()

    def _run(self) -> None:
        try:
            self.jobs.root.mkdir(parents=True, exist_ok=True, mode=0o700)
            with closing(
                sqlite3.connect(self.jobs.root / "worker.sqlite3", timeout=0)
            ) as lease:
                # A second app process cannot reconcile or claim this worker's jobs.
                lease.execute("BEGIN EXCLUSIVE")
                self.jobs.initialize()
                self.jobs.recover()
                self.available = True
                self.ready.set()
                while not self.stopping.is_set():
                    claimed = self.jobs.claim()
                    if claimed is None:
                        self.stopping.wait(0.1)
                        continue
                    job_id, pinned = claimed
                    result = None
                    error = None
                    try:
                        result = self.service.execute(job_id, pinned)
                    except ApplicationError as exc:
                        error = (
                            exc.code
                            if exc.code in self.known_codes
                            else "internal_error"
                        )
                    except Exception:
                        error = "internal_error"
                    self.jobs.finish(job_id, result, error)
        except Exception:
            # Never print source exceptions, paths, configuration or credentials.
            logger.error("Dataset worker unavailable: job_storage_unavailable")
        finally:
            self.available = False
            self.ready.set()
