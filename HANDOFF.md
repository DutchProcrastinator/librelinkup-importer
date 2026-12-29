# HANDOFF.md

## Completed
- Created `.venv` with `pylibrelinkup` (`0.11.2`) and `requirements.txt`.
- Added `.env.example` with LibreLinkUp follower account setup instructions.
- Implemented `import_libre.py` with `.env` loading, regional `RedirectError` handling, timestamp deduplication, and cross-platform output to `~/Documents/.librelink/glucose.jsonl`.
- Added `systemd/librelinkup-importer.service` and `systemd/librelinkup-importer.timer`, installed them to `~/.config/systemd/user/`, enabled the 5-minute timer, and verified output + deduplication in `~/Documents/.librelink/glucose.jsonl`.
- Added `import_csv.py` to import historical LibreView CSV exports (`*glucose*.csv` / `*gluco_data*.csv`) into `~/Documents/.librelink/glucose.jsonl` with minute-level deduplication, chronological sorting, and support for meal (type 5) and note (type 6) records.

## Current State
- Polling runs on a separate always-on server (system units, not this PC's user units). On 2026-12-29 it still ran the code from before the bug fixes.
- Data written before 2026-12-29 may hold API/CSV duplicates and made-up `is_high`/`is_low` on CSV records; it was left unchanged.

## Next Step
- Build downstream dashboard and summary tools in `LibreLinkUp-Monitor` consuming `~/Documents/.librelink/glucose.jsonl` (and optionally run `loginctl enable-linger` if background polling is needed when logged out).
