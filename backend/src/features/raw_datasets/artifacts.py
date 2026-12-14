"""Stream a timestamp union into exact-value data and explicit quality masks."""

import csv
import heapq
import json
import math
import os
import platform
from collections.abc import Iterator
from contextlib import ExitStack
from datetime import UTC, datetime
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path
from time import monotonic
from typing import TextIO

from pydantic import ValidationError

from src.features.extractions.artifacts import checksum, sync_directory
from src.features.extractions.models import Contract, Limits, Preview
from src.features.raw_datasets.errors import fail
from src.features.raw_datasets.models import (
    AssemblyResult,
    ParameterSummary,
    Parent,
    ParentReference,
    PinnedAssembly,
)

FILES = ("data.csv", "quality.csv")
CONSISTENCY = "Frozen parent artifacts; no common database snapshot guarantee"


class RawRecord(Contract):
    data_id: int | str
    data_date: str
    data_time: str
    datetime: str
    value: str | None
    value_type: str
    source_null: bool


class FileAssemblyArtifactRepository:
    def __init__(self, root: Path, extraction_root: Path, limits: Limits) -> None:
        self.root = root / "artifacts"
        self.parents_root = extraction_root / "artifacts"
        self.limits = limits

    def verify(self, result: AssemblyResult) -> None:
        folder = self.root / result.dataset_id
        try:
            saved = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
            if saved["result"] != result.model_dump(mode="json"):
                raise ValueError
            for name in FILES:
                if checksum(folder / name) != saved["checksums"][name]:
                    raise ValueError
        except OSError, ValueError, KeyError, TypeError:
            raise fail("dataset_artifact_unavailable") from None

    def _records(
        self, stream: TextIO, parent: Parent
    ) -> Iterator[tuple[datetime, RawRecord]]:
        previous = None
        count = nulls = 0
        first = last = None
        try:
            while line := stream.readline(self.limits.max_bytes + 1):
                if len(line.encode()) > self.limits.max_bytes:
                    raise fail("raw_dataset_resource_limit_exceeded")
                record = RawRecord.model_validate_json(line)
                stamp = datetime.fromisoformat(record.datetime)
                if stamp.tzinfo is not None or (
                    previous is not None and stamp <= previous
                ):
                    raise ValueError
                bounds = parent.result.requested_range
                if (
                    not datetime.fromisoformat(bounds["start"])
                    <= stamp
                    <= datetime.fromisoformat(bounds["end"])
                ):
                    raise ValueError
                if record.source_null != (record.value is None):
                    raise ValueError
                if record.value is not None and not Decimal(record.value).is_finite():
                    raise ValueError
                count += 1
                nulls += record.source_null
                first = first or stamp.isoformat()
                last = stamp.isoformat()
                previous = stamp
                yield stamp, record
            coverage = parent.result.coverage
            if (count, nulls, first, last) != (
                coverage.row_count,
                coverage.null_count,
                coverage.first_datetime,
                coverage.last_datetime,
            ):
                raise ValueError
        except ValueError, ValidationError, ArithmeticError:
            raise fail("dataset_artifact_unavailable") from None

    def publish(self, job_id: str, pinned: PinnedAssembly) -> AssemblyResult:
        folder = self.root / (".pending-" + job_id)
        try:
            self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
            folder.mkdir(mode=0o700)
            result = self._write(folder, job_id, pinned)
            folder.rename(self.root / job_id)
            sync_directory(self.root)
            return result
        except OSError:
            raise fail("artifact_write_failed") from None
        finally:
            if folder.exists():
                for name in (*FILES, "manifest.json"):
                    (folder / name).unlink(missing_ok=True)
                folder.rmdir()

    def _write(
        self, folder: Path, job_id: str, pinned: PinnedAssembly
    ) -> AssemblyResult:
        started = monotonic()
        parents = pinned.parents
        aliases = [p.result.alias for p in parents]
        columns = ["datetime", *aliases]
        preview: list[dict[str, str | int | float | None]] = []
        count = 0
        with ExitStack() as stack:
            streams = [
                stack.enter_context(
                    (self.parents_root / p.result.dataset_id / "records.jsonl").open(
                        encoding="utf-8"
                    )
                )
                for p in parents
            ]
            rows = [
                self._records(stream, parent)
                for stream, parent in zip(streams, parents, strict=True)
            ]
            heap: list[tuple[datetime, int, RawRecord]] = []
            for index, iterator in enumerate(rows):
                if item := next(iterator, None):
                    heapq.heappush(heap, (item[0], index, item[1]))
            data = stack.enter_context(
                (folder / "data.csv").open("w", encoding="utf-8", newline="")
            )
            masks = stack.enter_context(
                (folder / "quality.csv").open("w", encoding="utf-8", newline="")
            )
            writer, quality = (
                csv.writer(data, lineterminator="\n"),
                csv.writer(masks, lineterminator="\n"),
            )
            writer.writerow(columns)
            quality.writerow(columns)
            while heap:
                if monotonic() - started > self.limits.max_seconds:
                    raise fail("raw_dataset_resource_limit_exceeded")
                stamp = heap[0][0]
                values: list[str | None] = [None] * len(parents)
                states = ["absent"] * len(parents)
                while heap and heap[0][0] == stamp:
                    _, index, record = heapq.heappop(heap)
                    values[index] = record.value
                    states[index] = "source_null" if record.source_null else "observed"
                    if item := next(rows[index], None):
                        heapq.heappush(heap, (item[0], index, item[1]))
                writer.writerow([stamp.isoformat(), *values])
                quality.writerow([stamp.isoformat(), *states])
                count += 1
                if (
                    count > self.limits.max_rows
                    or data.tell() + masks.tell() > self.limits.max_bytes
                ):
                    raise fail("raw_dataset_resource_limit_exceeded")
                if len(preview) < self.limits.preview_rows:
                    display: dict[str, str | int | float | None] = {
                        "datetime": stamp.isoformat()
                    }
                    for alias, value in zip(aliases, values, strict=True):
                        numeric = float(value) if value is not None else None
                        if numeric is not None and not math.isfinite(numeric):
                            raise fail("dataset_artifact_unavailable")
                        display[alias] = numeric
                    preview.append(display)
            for stream in (data, masks):
                stream.flush()
                os.fsync(stream.fileno())
        first = parents[0].result
        result = AssemblyResult(
            dataset_id=job_id,
            connection_id=first.connection_id,
            engine=first.engine,
            synthetic=first.synthetic,
            mapping_id=first.mapping_id,
            mapping_revision=first.mapping_revision,
            mapping_hash=first.mapping_hash,
            requested_range=first.requested_range,
            parents=[
                ParentReference(
                    dataset_id=p.result.dataset_id,
                    manifest_checksum=p.manifest_checksum,
                    extracted_at=p.extracted_at,
                )
                for p in parents
            ],
            parameters=[
                ParameterSummary(
                    parameter_id=p.result.parameter_id,
                    alias=p.result.alias,
                    unit=p.result.unit,
                    coverage=p.result.coverage,
                    quality_summary={
                        **p.result.quality_summary,
                        "absent_row_count": count - p.result.coverage.row_count,
                    },
                )
                for p in parents
            ],
            row_count=count,
            preview=Preview(
                columns=columns,
                rows=preview,
                limit=self.limits.preview_rows,
                truncated=count > len(preview),
            ),
        )
        manifest = {
            "result": result.model_dump(mode="json"),
            "policy_version": pinned.policy_version,
            "implementation_version": "raw-dataset-assembly-v1",
            "assembled_at": datetime.now(UTC).isoformat(),
            "versions": {
                "python": platform.python_version(),
                "pydantic": version("pydantic"),
            },
            "parents": [
                p.model_dump(mode="json", exclude={"result"})
                | {"dataset_id": p.result.dataset_id}
                for p in parents
            ],
            "consistency": CONSISTENCY,
            "quality_states": ["observed", "source_null", "absent"],
            "source_quality_flags": "not_configured",
            "checksums": {name: checksum(folder / name) for name in FILES},
        }
        with (folder / "manifest.json").open("w", encoding="utf-8") as stream:
            json.dump(manifest, stream, ensure_ascii=False, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        for parent in parents:
            parent_folder = self.parents_root / parent.result.dataset_id
            try:
                parent_manifest = json.loads(
                    (parent_folder / "manifest.json").read_text(encoding="utf-8")
                )
                if (
                    checksum(parent_folder / "manifest.json")
                    != parent.manifest_checksum
                ):
                    raise ValueError
                for name in ("data.csv", "records.jsonl"):
                    if (
                        checksum(parent_folder / name)
                        != parent_manifest["checksums"][name]
                    ):
                        raise ValueError
            except OSError, ValueError, KeyError, TypeError:
                raise fail("dataset_artifact_unavailable") from None
        if sum(p.stat().st_size for p in folder.iterdir()) > self.limits.max_bytes:
            raise fail("raw_dataset_resource_limit_exceeded")
        saved = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        if any(checksum(folder / name) != saved["checksums"][name] for name in FILES):
            raise fail("artifact_write_failed")
        if monotonic() - started > self.limits.max_seconds:
            raise fail("raw_dataset_resource_limit_exceeded")
        sync_directory(folder)
        return result
