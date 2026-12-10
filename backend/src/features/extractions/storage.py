"""Local durable job metadata; no source credentials are persisted here."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from src.features.extractions.errors import fail
from src.features.extractions.models import ExtractionResult, Job, JobError, PinnedJob


class SqliteJobRepository:
    def __init__(self, root: Path, max_pending: int) -> None:
        self.root = root
        self.path = root / "jobs.sqlite3"
        self.max_pending = max_pending

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=5)

    def initialize(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        with closing(self.connect()) as db, db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise fail("job_storage_unavailable")
            db.execute(
                "CREATE TABLE IF NOT EXISTS extraction_jobs ("
                "id TEXT PRIMARY KEY, pinned TEXT NOT NULL, status TEXT NOT NULL, "
                "result TEXT, error TEXT)"
            )
            db.execute("PRAGMA user_version = 1")
            db.execute(
                "CREATE TABLE IF NOT EXISTS mapping_revisions ("
                "mapping_id TEXT NOT NULL, revision TEXT NOT NULL, "
                "checksum TEXT NOT NULL, "
                "PRIMARY KEY(mapping_id,revision))"
            )

    def recover(self) -> None:
        # Caller holds the exclusive worker lease; no other source worker is alive.
        with closing(self.connect()) as db, db:
            db.execute(
                "UPDATE extraction_jobs SET status='interrupted', "
                "error='extraction_interrupted', result=NULL WHERE status='running'"
            )

    def submit(self, pinned: PinnedJob) -> str:
        job_id = str(uuid4())
        try:
            with closing(self.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                pending = db.execute(
                    "SELECT count(*) FROM extraction_jobs "
                    "WHERE status IN ('queued', 'running')"
                ).fetchone()[0]
                if pending >= self.max_pending:
                    raise fail("extraction_queue_full")
                mapping = pinned.mapping
                existing = db.execute(
                    "SELECT checksum FROM mapping_revisions "
                    "WHERE mapping_id=? AND revision=?",
                    (mapping.mapping_id, mapping.revision),
                ).fetchone()
                if existing is not None and existing[0] != mapping.checksum:
                    raise fail("mapping_revision_conflict")
                db.execute(
                    "INSERT OR IGNORE INTO mapping_revisions VALUES (?,?,?)",
                    (mapping.mapping_id, mapping.revision, mapping.checksum),
                )
                db.execute(
                    "INSERT INTO extraction_jobs(id,pinned,status) "
                    "VALUES (?,?,'queued')",
                    (job_id, pinned.model_dump_json()),
                )
        except sqlite3.Error:
            raise fail("job_storage_unavailable") from None
        return job_id

    def get(self, job_id: str) -> Job | None:
        try:
            with closing(self.connect()) as db:
                row = db.execute(
                    "SELECT status,result,error FROM extraction_jobs WHERE id=?",
                    (job_id,),
                ).fetchone()
            if row is None:
                return None
            return Job(
                job_id=job_id,
                status=row[0],
                result=(
                    ExtractionResult.model_validate(json.loads(row[1]))
                    if row[1]
                    else None
                ),
                error=JobError(code=row[2]) if row[2] else None,
            )
        except (sqlite3.Error, ValueError):
            raise fail("job_storage_unavailable") from None

    def claim(self) -> tuple[str, PinnedJob] | None:
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT id,pinned FROM extraction_jobs WHERE status='queued' "
                "ORDER BY rowid LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            db.execute(
                "UPDATE extraction_jobs SET status='running' WHERE id=?", (row[0],)
            )
            return row[0], PinnedJob.model_validate_json(row[1])

    def finish(
        self, job_id: str, result: ExtractionResult | None, error: str | None
    ) -> None:
        with closing(self.connect()) as db, db:
            db.execute(
                "UPDATE extraction_jobs SET status=?,result=?,error=? "
                "WHERE id=? AND status='running'",
                (
                    "completed" if result else "failed",
                    result.model_dump_json() if result else None,
                    error,
                    job_id,
                ),
            )
