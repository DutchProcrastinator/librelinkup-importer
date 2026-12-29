"""Import historical FreeStyle LibreView CSV exports into glucose.jsonl."""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from store import OUTPUT_FILE, merge_into_jsonl

MG_PER_DL_FACTOR = 18.0182
_CLOCKS = ("%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M:%S %p")
_DAY_FIRST = ("%d-%m-%Y", "%d/%m/%Y")
_MONTH_FIRST = ("%m-%d-%Y", "%m/%d/%Y")


def _formats(dates: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(f"{date} {clock}" for date in dates for clock in _CLOCKS)


DATE_ORDERS = {
    "dmy": _formats(_DAY_FIRST + ("%Y-%m-%d",)),
    "mdy": _formats(_MONTH_FIRST + ("%Y-%m-%d",)),
}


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


def parse_timestamp(raw: str, order: str = "dmy") -> datetime:
    """Parse a LibreView CSV timestamp string into a naive local datetime."""
    cleaned = raw.strip()
    for fmt in DATE_ORDERS[order]:
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported timestamp format: {raw!r}")


def _count_parsed(values: list[str], order: str) -> int:
    count = 0
    for value in values:
        try:
            parse_timestamp(value, order)
            count += 1
        except ValueError:
            pass
    return count


def detect_date_order(values: list[str]) -> str:
    """Pick day-first or month-first from all timestamps in one file."""
    dmy, mdy = _count_parsed(values, "dmy"), _count_parsed(values, "mdy")
    if dmy != mdy:
        return "dmy" if dmy > mdy else "mdy"
    guess = "mdy" if any(v.strip().upper().endswith("M") for v in values) else "dmy"
    differs = any(
        parse_timestamp(v, "dmy") != parse_timestamp(v, "mdy")
        for v in values
        if _count_parsed([v], "dmy") and _count_parsed([v], "mdy")
    )
    if differs:
        print(f"Ambiguous dates, assuming {guess}; override with --date-order.", file=sys.stderr)
    return guess


def to_utc(local: datetime, zone: tzinfo | None, fold: int = 0) -> datetime:
    """Convert naive local time to UTC, using the system timezone if zone is None."""
    local = local.replace(fold=fold)
    aware = local.astimezone() if zone is None else local.replace(tzinfo=zone)
    return aware.astimezone(timezone.utc)


def _is_repeated_hour(local: datetime, zone: tzinfo | None) -> bool:
    """True if this wall time occurs twice (clocks going back)."""
    return to_utc(local, zone, 1) > to_utc(local, zone, 0)


def _parse_optional_float(raw: str) -> float | None:
    """Parse an optional localized numeric string into a float or None."""
    cleaned = raw.strip()
    if not cleaned:
        return None
    return float(cleaned.replace(",", "."))


def _is_libreview(header: list[str] | None) -> bool:
    """Recognise a LibreView header in any language by its shape and units."""
    if header is None or len(header) < 14:
        return False
    units = f"{header[4]} {header[5]}".lower()
    return "mmol" in units or "mg/dl" in units


def _parse_row(
    row: list[str], base_fields: dict[str, Any], is_mmol: bool
) -> dict[str, Any] | None:
    """Turn one data row into a record, or None if it holds nothing to store."""
    record_type = row[3].strip()
    if record_type in ("0", "1"):
        raw_val = row[4].strip() if record_type == "0" else row[5].strip()
        if not raw_val:
            return None
        numeric_val = float(raw_val.replace(",", "."))
        if is_mmol:
            mmol_l = round(numeric_val, 1)
            mg_dl = round(numeric_val * MG_PER_DL_FACTOR, 1)
        else:
            mg_dl = round(numeric_val, 1)
            mmol_l = round(numeric_val / MG_PER_DL_FACTOR, 1)

        return {
            **base_fields,
            "type": int(record_type),
            "value_in_mg_per_dl": mg_dl,
            "measurement_color": None,  # Not in the export.
            "glucose_units": 0 if is_mmol else 1,
            "value": mmol_l if is_mmol else mg_dl,
            "is_high": None,
            "is_low": None,
        }
    elif record_type == "5":
        non_numeric_food = len(row) > 8 and row[8].strip() == "1"
        carbs_grams = _parse_optional_float(row[9]) if len(row) > 9 else None
        carbs_servings = _parse_optional_float(row[10]) if len(row) > 10 else None
        notes = (row[13].strip() or None) if len(row) > 13 else None
        if (
            carbs_grams is None
            and carbs_servings is None
            and not non_numeric_food
            and notes is None
        ):
            return None
        return {
            **base_fields,
            "type": 5,
            "carbs_grams": carbs_grams,
            "carbs_servings": carbs_servings,
            "non_numeric_food": non_numeric_food,
            "notes": notes,
        }
    elif record_type == "6":
        notes = row[13].strip() if len(row) > 13 else ""
        if not notes:
            return None
        return {
            **base_fields,
            "type": 6,
            "notes": notes,
        }
    return None


def parse_csv_file(
    path: Path, zone: tzinfo | None = None, date_order: str | None = None
) -> list[dict[str, Any]]:
    """Parse a LibreView CSV file, skipping and reporting unreadable rows."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        next(reader, None)  # Skip metadata row
        header = next(reader, None)
        if not _is_libreview(header):
            raise ValueError("not a LibreView glucose export")
        rows = [row for row in reader if len(row) >= 6]

    is_mmol = "mg/dl" not in f"{header[4]} {header[5]}".lower()
    order = date_order or detect_date_order([row[2] for row in rows])
    previous: dict[tuple[str, str], datetime] = {}
    second_pass: set[tuple[str, str, object]] = set()
    records: list[dict[str, Any]] = []
    skipped: list[str] = []
    for number, row in enumerate(rows, start=3):
        try:
            local_dt = parse_timestamp(row[2], order)
            # In the repeated autumn hour, a clock that jumps back within one
            # device and record type marks the second pass (rows ascending).
            series = (row[1], row[3])
            day = (*series, local_dt.date())
            last = previous.get(series)
            previous[series] = local_dt
            repeated = _is_repeated_hour(local_dt, zone)
            if repeated and last and timedelta(0) < last - local_dt <= timedelta(hours=1):
                second_pass.add(day)
            fold = int(repeated and day in second_pass)
            base_fields = {
                "factory_timestamp": str(to_utc(local_dt, zone, fold)),
                "timestamp": local_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "source": "csv",
            }
            record = _parse_row(row, base_fields, is_mmol)
        except (ValueError, IndexError) as err:
            skipped.append(f"row {number}: {err}")
            continue
        if record is not None:
            records.append(record)
    if skipped:
        print(f"{path.name}: skipped {len(skipped)} bad row(s), first: {skipped[0]}", file=sys.stderr)
    return records


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import LibreView CSV glucose history into ~/Documents/.librelink/glucose.jsonl."
    )
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=Path,
        help="Optional path to a LibreView CSV file.",
    )
    parser.add_argument(
        "--timezone",
        type=ZoneInfo,
        help="IANA timezone of the export, e.g. Europe/London (default: this computer's).",
    )
    parser.add_argument(
        "--date-order",
        choices=sorted(DATE_ORDERS),
        help="Day-first or month-first dates (default: detected per file).",
    )
    args = parser.parse_args()

    csv_files = find_csv_files(args.csv_path)
    if not csv_files:
        print("No LibreView CSV files found in script directory or ~/Documents.")
        return

    all_records: list[dict[str, Any]] = []
    parsed_files = 0
    for csv_file in csv_files:
        try:
            all_records.extend(parse_csv_file(csv_file, args.timezone, args.date_order))
            parsed_files += 1
        except (OSError, ValueError, csv.Error) as err:
            print(f"Skipped {csv_file.name}: {err}", file=sys.stderr)

    added = merge_into_jsonl(OUTPUT_FILE, all_records)
    print(
        f"Processed {parsed_files} CSV file(s), parsed {len(all_records)} rows, "
        f"added {added} new records to {OUTPUT_FILE}."
    )
    if parsed_files < len(csv_files) and args.csv_path is not None:
        sys.exit(1)


if __name__ == "__main__":
    main()
