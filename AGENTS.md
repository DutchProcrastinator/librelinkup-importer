# AGENTS.md

## Project Overview
`librelinkup-importer` — Python CLI/cron importer that fetches FreeStyle Libre 2 glucose readings via the LibreLinkUp API and appends deduplicated records to `glucose.jsonl`.

## Cold-Start Rules
- Read `HANDOFF.md` (if present), `TASKS.md`, and `DECISIONS.md` before exploring or editing files.
- Keep `AGENTS.md` strictly under 60 lines.

## State-Sync Rules
- Verify scripts/tests run cleanly before committing.
- Keep `TASKS.md`, `DECISIONS.md`, `README.md`, and `HANDOFF.md` current as work progresses.

## Coding Standards (Python)
- Target Python 3.11+.
- Keep functions small, single-purpose, and well-typed.
- Never hardcode credentials; read `LLU_EMAIL` and `LLU_PASSWORD` from environment variables (or `.env`).
- Write `glucose.jsonl` only through `store.merge_into_jsonl` (lock, atomic replace, keeps owner, UTC-minute dedup).

## Verification
- Run `python import_libre.py` (with valid env vars) to verify API login and JSONL output.

## Git Hygiene
- Make small, atomic commits after verified changes.
- Always `git push` to `origin` without asking first when a remote is configured.
