# DECISIONS.md — Architecture Decision Log

- [2026-12-11] Use LibreLinkUp API (`pylibrelinkup`) instead of direct Bluetooth (xDrip+/Juggluco) — Keeps the official FreeStyle LibreLink app and LibreView working for doctor/clinic access.
- [2026-12-11] Use Python for the importer — Minimal boilerplate for scheduled polling and convenient for future data analysis.
- [2026-12-11] Store imported readings as JSON Lines (`glucose.jsonl`) — Allows simple append-only writes with timestamp deduplication before building a downstream application.
- [2026-12-11] Schedule 5-minute polling with a `systemd --user` oneshot service and `OnCalendar=*-*-* *:0/5:00` persistent timer — Runs under the user session with `WorkingDirectory` pointing to the repo so `.env` and `.venv` resolve cleanly without root privileges.
- [2026-12-11] Support LibreView CSV historical imports via `import_csv.py` — Auto-discovers `*glucose*.csv` / `*gluco_data*.csv` in `~/Documents` or the script directory, normalizes timestamps to `YYYY-MM-DD HH:MM:SS` + UTC `factory_timestamp`, deduplicates at minute granularity (`YYYY-MM-DD HH:MM`), and merges chronologically into `~/Documents/.librelink/glucose.jsonl`.
- [2026-12-29] Both importers write through `store.py` (file lock, atomic replace, damaged lines moved to `glucose.jsonl.bad`). Deduplicate and sort by UTC minute; the same minute from API and CSV is one reading. Replaces exact-timestamp appends.
