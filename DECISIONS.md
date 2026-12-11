# DECISIONS.md — Architecture Decision Log

- [2026-12-11] Use LibreLinkUp API (`pylibrelinkup`) instead of direct Bluetooth (xDrip+/Juggluco) — Keeps the official FreeStyle LibreLink app and LibreView working for doctor/clinic access.
- [2026-12-11] Use Python for the importer — Minimal boilerplate for scheduled polling and convenient for future data analysis.
- [2026-12-11] Store imported readings as JSON Lines (`glucose.jsonl`) — Allows simple append-only writes with timestamp deduplication before building a downstream application.
