"""Safe, deduplicated storage for glucose.jsonl, shared by both importers."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

OUTPUT_FILE = Path.home() / "Documents" / ".librelink" / "glucose.jsonl"

Record = dict[str, Any]


def time_key(record: Record) -> str:
    """Return the UTC time if present, so repeated DST hours stay distinct."""
    return str(
        record.get("factory_timestamp")
        or record.get("timestamp")
        or record.get("Timestamp")
        or ""
    )


@contextmanager
def _locked(path: Path) -> Iterator[None]:
    """Hold an exclusive lock so two importers cannot write at once."""
    with path.with_name(path.name + ".lock").open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX)
            yield  # Closing the file releases the lock.


def _read(path: Path) -> tuple[list[Record], list[bytes]]:
    """Split the file into valid records and damaged lines."""
    records: list[Record] = []
    damaged: list[bytes] = []
    if not path.is_file():
        return records, damaged
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError:
            damaged.append(line)
            continue
        if isinstance(record, dict):
            records.append(record)
        else:
            damaged.append(line)
    return records, damaged


def _copy_owner_and_mode(source: Path, target: Path) -> None:
    """Keep ownership and permissions; the importer may run as another user."""
    info = source.stat()
    target.chmod(info.st_mode)
    if hasattr(os, "chown"):
        try:
            os.chown(target, info.st_uid, info.st_gid)
        except PermissionError:
            pass


def _write_atomic(path: Path, records: list[Record]) -> None:
    """Replace path in one step, so a failed write leaves the old file intact."""
    fd, temp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    temp = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, default=str) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():
            _copy_owner_and_mode(path, temp)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class _Index:
    """Track which readings, meals and notes are already stored."""

    def __init__(self) -> None:
        self._glucose: dict[str, set[tuple[str, int]]] = {}
        self._other: set[tuple[str, int, str]] = set()

    def add(self, record: Record) -> bool:
        """Remember record; return False if it was already known."""
        minute = time_key(record)[:16]
        kind = int(record.get("type") or 0)
        if kind in (5, 6):
            key = (minute, kind, str(record.get("notes") or ""))
            if key in self._other:
                return False
            self._other.add(key)
            return True
        source = str(record.get("source") or "api")
        seen = self._glucose.setdefault(minute, set())
        # Same minute from the other source is the same reading. Within one
        # source, a historic reading and a scan are separate measurements.
        duplicate = any(s != source or k == kind for s, k in seen)
        if not duplicate:
            seen.add((source, kind))
        return not duplicate


def merge_into_jsonl(path: Path, new_records: list[Record]) -> int:
    """Add unseen records to path in chronological order; return count added."""
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _locked(path):
        records, damaged = _read(path)
        index = _Index()
        for record in records:
            index.add(record)  # Existing records are never removed.
        added = [record for record in new_records if index.add(record)]
        if damaged:
            bad = path.with_name(path.name + ".bad")
            with bad.open("ab") as handle:
                handle.write(b"\n".join(damaged) + b"\n")
            print(f"Moved {len(damaged)} damaged line(s) to {bad}.", file=sys.stderr)
        if added or damaged:
            _write_atomic(path, sorted(records + added, key=time_key))
    return len(added)
