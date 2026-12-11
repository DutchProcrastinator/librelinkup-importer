# LibreLinkUp-Importer

A lightweight Python importer that fetches FreeStyle Libre 2 glucose readings from the LibreLinkUp API and stores them locally as deduplicated JSON Lines (`~/Documents/glucose.jsonl`).

## Features
- Authenticates with a LibreLinkUp follower account via `.env` or environment variables (`LLU_EMAIL`, `LLU_PASSWORD`), with automatic regional redirect handling.
- Polls recent readings (`graphData`) and deduplicates by timestamp.
- Appends new readings to `~/Documents/glucose.jsonl` (cross-platform: Linux, macOS, Windows).
- Designed for periodic runs (e.g., every 1–5 minutes via `cron` or `systemd` timer).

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
