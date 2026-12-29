# TASKS.md — Project State & Continuity Tracker

## Current Focus
Automated 5-minute polling active; ready for downstream visualization and monitoring in `LibreLinkUp-Monitor`.

## Immediate Next Steps
1. Monitor `~/Documents/.librelink/glucose.jsonl` and `journalctl --user -u librelinkup-importer.service` across timer intervals; optionally enable `loginctl enable-linger` if polling should continue while logged out.

## Active Bugs / Blockers
- None.

## Recently Completed
- [2026-12-29] Fixed data-loss, duplicate, CSV parsing and timeout bugs; storage now lives in `store.py`.
- [2026-12-11] Added `import_csv.py` to import historical LibreView CSV exports (`*glucose*.csv` / `*gluco_data*.csv`) from `~/Documents` or the repo directory into `~/Documents/.librelink/glucose.jsonl` with minute-level deduplication and chronological sorting.
- [2026-12-11] Added `systemd/librelinkup-importer.service` and `systemd/librelinkup-importer.timer` (`*:0/5:00`), enabled `systemd --user` timer, and verified appends + deduplication to `~/Documents/.librelink/glucose.jsonl`.
- [2026-12-11] Created `.venv`, `requirements.txt`, `.env.example`, and `import_libre.py` (with `RedirectError` handling and `~/Documents/.librelink/glucose.jsonl` output).
- [2026-12-11] Initialized project scaffold and repository.
