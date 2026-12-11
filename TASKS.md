# TASKS.md — Project State & Continuity Tracker

## Current Focus
Initial project bootstrap and implementing the LibreLinkUp-to-JSONL importer script.

## Immediate Next Steps
1. Create `requirements.txt` (`pylibrelinkup`) and `.env.example` (`LLU_EMAIL`, `LLU_PASSWORD`).
2. Implement `import_libre.py` to authenticate, fetch `graphData`, deduplicate by `Timestamp`, and append to `glucose.jsonl`.
3. Test the importer against a LibreLinkUp follower account and verify `glucose.jsonl` output.
4. Set up a `cron` job or `systemd` timer to poll every 1–5 minutes.

## Active Bugs / Blockers
- None.

## Recently Completed
- [2026-12-11] Initialized project scaffold and repository.
