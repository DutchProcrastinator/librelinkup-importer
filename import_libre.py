"""Fetch FreeStyle Libre 2 readings from LibreLinkUp and append to glucose.jsonl."""

from __future__ import annotations

import os
import signal
import sys
from pathlib import Path
from typing import Any

from pylibrelinkup import APIUrl, PyLibreLinkUp
from pylibrelinkup.exceptions import RedirectError

from store import OUTPUT_FILE, merge_into_jsonl

ENV_FILE = Path(__file__).resolve().parent / ".env"
FETCH_TIMEOUT_SECONDS = 90


def load_dotenv(path: Path = ENV_FILE) -> None:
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


def select_patient(patients: list[Any], wanted: str) -> Any:
    """Return the only patient, or the one matching LLU_PATIENT_ID."""
    if not patients:
        raise RuntimeError("No LibreLinkUp patients found for this account.")
    if wanted:
        for patient in patients:
            if str(patient.patient_id) == wanted:
                return patient
    elif len(patients) == 1:
        return patients[0]
    choices = ", ".join(f"{p.first_name}: {p.patient_id}" for p in patients)
    raise RuntimeError(f"Set LLU_PATIENT_ID to one of: {choices}")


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
    patient = select_patient(
        client.get_patients(), os.environ.get("LLU_PATIENT_ID", "").strip()
    )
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


def _on_timeout(signum: int, frame: object) -> None:
    sys.exit(f"LibreLinkUp did not answer within {FETCH_TIMEOUT_SECONDS} seconds.")


def main() -> None:
    load_dotenv()
    email, password = get_credentials()
    # pylibrelinkup sets no request timeout. SIGALRM does not exist on Windows.
    if hasattr(signal, "SIGALRM"):
        signal.signal(signal.SIGALRM, _on_timeout)
        signal.alarm(FETCH_TIMEOUT_SECONDS)
    readings = fetch_graph_readings(email, password)
    if hasattr(signal, "SIGALRM"):
        signal.alarm(0)
    added = merge_into_jsonl(OUTPUT_FILE, readings)
    print(f"Fetched {len(readings)} readings, appended {added} new records to {OUTPUT_FILE}.")


if __name__ == "__main__":
    main()
