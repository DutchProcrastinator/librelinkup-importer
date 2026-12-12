"""Fetch FreeStyle Libre 2 readings from LibreLinkUp and append to glucose.jsonl."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from pylibrelinkup import APIUrl, PyLibreLinkUp
from pylibrelinkup.exceptions import RedirectError

OUTPUT_FILE = Path.home() / "Documents" / ".librelink" / "glucose.jsonl"


def load_dotenv(path: Path = Path(".env")) -> None:
    """Load key=value pairs from a .env file into os.environ if not already set."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_credentials() -> tuple[str, str]:
    """Read LibreLinkUp credentials from environment variables."""
    email = os.environ.get("LLU_EMAIL", "").strip()
    password = os.environ.get("LLU_PASSWORD", "").strip()
    if not email or not password:
        raise RuntimeError(
            "Missing LLU_EMAIL or LLU_PASSWORD environment variables."
        )
    return email, password


def extract_timestamp(reading: dict[str, Any]) -> str | None:
    """Extract a normalized timestamp string from a reading record."""
    ts = reading.get("Timestamp") or reading.get("timestamp")
    if ts is None:
        return None
    return str(ts)


def load_existing_timestamps(path: Path) -> set[str]:
    """Return the set of timestamp strings already recorded in glucose.jsonl."""
    if not path.is_file():
        return set()
    timestamps: set[str] = set()
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            ts = extract_timestamp(record)
            if ts is not None:
                timestamps.add(ts)
    return timestamps


def fetch_graph_readings(email: str, password: str) -> list[dict[str, Any]]:
    """Authenticate with LibreLinkUp and return graphData readings."""
    client = PyLibreLinkUp(email=email, password=password)
    try:
        client.authenticate()
    except RedirectError as err:
        redirect_url = str(err).removeprefix("Redirected to ").strip()
        client = PyLibreLinkUp(
            email=email, password=password, api_url=APIUrl(redirect_url)
        )
        client.authenticate()
    patients = client.get_patients()
    if not patients:
        raise RuntimeError("No LibreLinkUp patients found for this account.")
    patient = patients[0]
    graph_data = client.graph(patient_identifier=patient)
    readings: list[dict[str, Any]] = []
    for item in graph_data:
        if hasattr(item, "model_dump"):
            readings.append(item.model_dump())
        elif isinstance(item, dict):
            readings.append(item)
        else:
            readings.append(vars(item))
    return readings


def append_new_readings(
    path: Path, readings: list[dict[str, Any]], seen: set[str]
) -> int:
    """Append readings with unseen timestamp values to path; return count added."""
    added = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for reading in readings:
            ts = extract_timestamp(reading)
            if ts is None or ts in seen:
                continue
            handle.write(json.dumps(reading, default=str) + "\n")
            seen.add(ts)
            added += 1
    return added


def main() -> None:
    load_dotenv()
    email, password = get_credentials()
    seen = load_existing_timestamps(OUTPUT_FILE)
    readings = fetch_graph_readings(email, password)
    added = append_new_readings(OUTPUT_FILE, readings, seen)
    print(f"Fetched {len(readings)} readings, appended {added} new records to {OUTPUT_FILE}.")


if __name__ == "__main__":
    main()
