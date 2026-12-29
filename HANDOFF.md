# HANDOFF.md

## Completed (2026-12-29)
- Fixed 14 bugs: `import_libre.py`, `import_csv.py`, new `store.py`, `.gitignore`, `.env.example`, the service unit and docs.
- Deployed to the always-on server that does the polling (system units; folder still named `LibreLinkUp-Importer`). A run there succeeded.
- Relicensed from MIT to GPL-3.0-or-later (`LICENSE`, `README.md`).

## Current State
- No known failing checks. No test suite is committed; checks used throwaway made-up data.
- CSV parsing is untested against a real export. The autumn DST handling assumes rows are oldest first.
- The in-script fetch timeout was not triggered in testing and does not exist on Windows.
- Older data may hold API/CSV duplicates and made-up `is_high`/`is_low` on CSV records; left unchanged.
- On the server: data backup `glucose.jsonl.bak-20261229-223134` and branch `backup-before-update-20261229` can be removed once happy.
- Update the server with `git pull --ff-only`; unit file changes must be copied to `/etc/systemd/system/` by hand.

## Next Step
- Build downstream dashboard and summary tools in `LibreLinkUp-Monitor` that read `glucose.jsonl`; CSV records now have `null` for `is_high`, `is_low`, `measurement_color`. Files: `dashboard.py`, `summary.py` there, `store.py` here.
