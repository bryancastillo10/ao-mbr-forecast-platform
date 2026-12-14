"""Frozen parent lookup and a separate durable assembly queue."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from src.features.extractions.artifacts import FileArtifactRepository, checksum
from src.features.extractions.models import JobError
from src.features.extractions.storage import SqliteJobRepository
from src.features.raw_datasets.errors import fail
from src.features.raw_datasets.models import (
    AssemblyJob,
    AssemblyResult,
    Parent,
    PinnedAssembly,
)


class ExtractionParentRepository:
    def __init__(
        self,
        jobs: SqliteJobRepository,
        artifacts: FileArtifactRepository,
        assembly_jobs: SqliteAssemblyJobRepository,
    ) -> None:
        self.jobs = jobs
        self.artifacts = artifacts
        self.assembly_jobs = assembly_jobs

    def load(self, dataset_id: str) -> Parent:
        job = self.jobs.get(dataset_id)
        if job is None:
            if self.assembly_jobs.get(dataset_id) is not None:
                raise fail("dataset_stage_invalid")
            raise fail("dataset_not_found")
        if job.status != "completed" or job.result is None:
            raise fail("dataset_not_ready")
        self.artifacts.verify(job.result)
        path = self.artifacts.root / dataset_id / "manifest.json"
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
            return Parent(
                result=job.result,
                manifest_checksum=checksum(path),
                extracted_at=manifest["extracted_at"],
                source_hash=manifest["source_hash"],
                policy_version=manifest["policy_version"],
            )
        except OSError, ValueError, KeyError, TypeError:
            raise fail("dataset_artifact_unavailable") from None


class SqliteAssemblyJobRepository:
    def __init__(self, root: Path, max_pending: int) -> None:
        self.root = root
        self.path = root / "jobs.sqlite3"
        self.max_pending = max_pending

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=5)

    def initialize(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        with closing(self.connect()) as db, db:
            if db.execute("PRAGMA user_version").fetchone()[0] not in (0, 1):
                raise fail("job_storage_unavailable")
            db.execute(
                "CREATE TABLE IF NOT EXISTS assembly_jobs ("
                "id TEXT PRIMARY KEY, pinned TEXT NOT NULL, status TEXT NOT NULL, "
                "result TEXT, error TEXT)"
            )
            db.execute("PRAGMA user_version = 1")

    def recover(self) -> None:
        with closing(self.connect()) as db, db:
            db.execute(
                "UPDATE assembly_jobs SET status='interrupted', result=NULL, "
                "error='raw_dataset_assembly_interrupted' WHERE status='running'"
            )

    def submit(self, pinned: PinnedAssembly) -> str:
        job_id = str(uuid4())
        try:
            with closing(self.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                pending = db.execute(
                    "SELECT count(*) FROM assembly_jobs "
                    "WHERE status IN ('queued','running')"
                ).fetchone()[0]
                if pending >= self.max_pending:
                    raise fail("raw_dataset_queue_full")
                db.execute(
                    "INSERT INTO assembly_jobs(id,pinned,status) VALUES (?,?,'queued')",
                    (job_id, pinned.model_dump_json()),
                )
        except sqlite3.Error:
            raise fail("job_storage_unavailable") from None
        return job_id

    def get(self, job_id: str) -> AssemblyJob | None:
        try:
            with closing(self.connect()) as db:
                row = db.execute(
                    "SELECT status,result,error FROM assembly_jobs WHERE id=?",
                    (job_id,),
                ).fetchone()
            if row is None:
                return None
            return AssemblyJob(
                job_id=job_id,
                status=row[0],
                result=AssemblyResult.model_validate_json(row[1]) if row[1] else None,
                error=JobError(code=row[2]) if row[2] else None,
            )
        except sqlite3.Error, ValueError:
            raise fail("job_storage_unavailable") from None

    def claim(self) -> tuple[str, PinnedAssembly] | None:
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT id,pinned FROM assembly_jobs WHERE status='queued' "
                "ORDER BY rowid LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            db.execute(
                "UPDATE assembly_jobs SET status='running' WHERE id=?", (row[0],)
            )
            return row[0], PinnedAssembly.model_validate_json(row[1])

    def finish(
        self, job_id: str, result: AssemblyResult | None, error: str | None
    ) -> None:
        with closing(self.connect()) as db, db:
            db.execute(
                "UPDATE assembly_jobs SET status=?,result=?,error=? "
                "WHERE id=? AND status='running'",
                (
                    "completed" if result else "failed",
                    result.model_dump_json() if result else None,
                    error,
                    job_id,
                ),
            )
