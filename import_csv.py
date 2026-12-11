"""Import historical FreeStyle LibreView CSV exports into glucose.jsonl."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OUTPUT_FILE = Path.home() / "Documents" / "glucose.jsonl"
MG_PER_DL_FACTOR = 18.0182
TIMESTAMP_FORMATS = (
    "%d-%m-%Y %H:%M",
    "%d-%m-%Y %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%m-%d-%Y %I:%M %p",
    "%m/%d/%Y %H:%M",
)


def find_csv_files(explicit_path: Path | None) -> list[Path]:
    """Return sorted, deduplicated LibreView CSV paths from CLI arg or default dirs."""
    if explicit_path is not None:
        resolved = explicit_path.expanduser().resolve()
        if not resolved.is_file():
            raise FileNotFoundError(f"CSV file not found: {resolved}")
        return [resolved]

    search_dirs = [Path(__file__).resolve().parent, Path.home() / "Documents"]
    found: dict[Path, None] = {}
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        for candidate in directory.glob("*.csv"):
            name_lower = candidate.name.lower()
            if "glucose" in name_lower or "gluco_data" in name_lower:
                found[candidate.resolve()] = None
    return sorted(found.keys())


def parse_timestamp(raw: str) -> datetime:
    """Parse a LibreView CSV timestamp string into a naive local datetime."""
    cleaned = raw.strip()
    for fmt in TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported timestamp format: {raw!r}")


def parse_csv_file(path: Path) -> list[dict[str, Any]]:
    """Parse a LibreView CSV file into glucose.jsonl-compatible records."""
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        next(reader, None)  # Skip metadata row
        header = next(reader, None)
        if header is None or len(header) < 6:
            return records

        unit_headers = f"{header[4]} {header[5]}".lower()
        is_mmol = "mg/dl" not in unit_headers

        for row in reader:
            if len(row) < 6:
                continue
            record_type = row[3].strip()
            if record_type == "0":
                raw_val = row[4].strip()
            elif record_type == "1":
                raw_val = row[5].strip()
            else:
                continue

            if not raw_val:
                continue

            numeric_val = float(raw_val.replace(",", "."))
            if is_mmol:
                mmol_l = round(numeric_val, 1)
                mg_dl = round(numeric_val * MG_PER_DL_FACTOR, 1)
            else:
                mg_dl = round(numeric_val, 1)
                mmol_l = round(numeric_val / MG_PER_DL_FACTOR, 1)

            local_dt = parse_timestamp(row[2])
            utc_dt = local_dt.astimezone().astimezone(timezone.utc)

            records.append(
                {
                    "factory_timestamp": str(utc_dt),
                    "timestamp": local_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "type": int(record_type),
                    "value_in_mg_per_dl": mg_dl,
                    "measurement_color": 1,
                    "glucose_units": 0 if is_mmol else 1,
                    "value": mmol_l,
                    "is_high": False,
                    "is_low": False,
                    "source": "csv",
                }
            )
    return records


def load_existing_records(path: Path) -> list[dict[str, Any]]:
    """Load existing JSONL records from path."""
    if not path.is_file():
        return []
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def merge_into_jsonl(path: Path, new_records: list[dict[str, Any]]) -> int:
    """Merge new_records into path, deduplicating by minute and sorting chronologically."""
    existing = load_existing_records(path)
    seen_minutes: set[str] = set()
    for rec in existing:
        ts = rec.get("timestamp") or rec.get("Timestamp")
        if ts:
            seen_minutes.add(str(ts)[:16])

    added = 0
    for rec in new_records:
        minute_key = str(rec["timestamp"])[:16]
        if minute_key in seen_minutes:
            continue
        existing.append(rec)
        seen_minutes.add(minute_key)
        added += 1

    existing.sort(key=lambda r: str(r.get("timestamp") or r.get("Timestamp") or ""))

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for rec in existing:
            handle.write(json.dumps(rec, default=str) + "\n")
    return added


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import LibreView CSV glucose history into ~/Documents/glucose.jsonl."
    )
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=Path,
        help="Optional path to a LibreView CSV file.",
    )
    args = parser.parse_args()

    csv_files = find_csv_files(args.csv_path)
    if not csv_files:
        print("No LibreView CSV files found in script directory or ~/Documents.")
        return

    all_records: list[dict[str, Any]] = []
    for csv_file in csv_files:
        all_records.extend(parse_csv_file(csv_file))

    added = merge_into_jsonl(OUTPUT_FILE, all_records)
    print(
        f"Processed {len(csv_files)} CSV file(s), parsed {len(all_records)} glucose rows, "
        f"added {added} new records to {OUTPUT_FILE}."
    )


if __name__ == "__main__":
    main()
