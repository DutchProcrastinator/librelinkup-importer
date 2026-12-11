# librelinkup-importer

A lightweight Python importer that fetches FreeStyle Libre 2 glucose readings from the LibreLinkUp API and stores them locally as deduplicated JSON Lines (`glucose.jsonl`) for future application use.

## Planned Scope
- Authenticate with a LibreLinkUp follower account via environment variables (`LLU_EMAIL`, `LLU_PASSWORD`).
- Poll recent readings (`graphData`) and deduplicate by `Timestamp`.
- Append new readings to `glucose.jsonl`.
- Schedule periodic runs (e.g., every 1–5 minutes via `cron`).

## Tech Stack
- Python 3.11+
- `pylibrelinkup`
- JSON Lines (`glucose.jsonl`)

## Setup (Planned)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export LLU_EMAIL="your-follower-email@example.com"
export LLU_PASSWORD="your-password"
python import_libre.py
```

## Continuity Docs
See `AGENTS.md`, `TASKS.md`, `DECISIONS.md`, and `HANDOFF.md` for project state and conventions.
