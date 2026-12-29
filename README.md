# LibreLinkUp-Importer

A lightweight Python importer that fetches FreeStyle Libre 2 glucose readings from the LibreLinkUp API and stores them locally as deduplicated JSON Lines (`~/Documents/.librelink/glucose.jsonl`).

## Features
- Authenticates with a LibreLinkUp follower account via `.env` or environment variables (`LLU_EMAIL`, `LLU_PASSWORD`), with automatic regional redirect handling.
- Polls recent readings (`graphData`) and deduplicates by minute, also against imported CSV history.
- Set `LLU_PATIENT_ID` if the account follows more than one person.
- Writes new readings to `glucose.jsonl` in your `.librelink` folder (`~/Documents/.librelink` on Linux/macOS, `%USERPROFILE%\Documents\.librelink` on Windows — should work on Windows and macOS, though untested there).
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

## Systemd User Service (5-Minute Timer)
Install the unit files from `systemd/` into `~/.config/systemd/user/` and enable the 5-minute timer:
```bash
mkdir -p ~/.config/systemd/user
cp systemd/librelinkup-importer.service systemd/librelinkup-importer.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now librelinkup-importer.timer
```

Check timer status and service logs:
```bash
systemctl --user list-timers librelinkup-importer.timer
journalctl --user -u librelinkup-importer.service -n 20
```

## Exporting Full History (LibreView CSV)
LibreLinkUp only provides the last 12 hours of glucose data. To download your complete historical data as a CSV file, use **LibreView** (Abbott's web portal that your LibreLink app automatically syncs with):

1. **Sign in to LibreView**: Go to [www.libreview.com](https://www.libreview.com) and sign in with the same email and password you use for the LibreLink app.
2. **Open Glucose History**: Click the **Glucose History** icon (a small graph curve) in the top-left corner.
3. **Download the CSV file**: Click **Download Glucose Data** (the downward arrow icon) in the top-right corner, complete the "I'm not a robot" verification, and click **Download**. A `.csv` file (e.g., `YourName_glucose_date.csv`) will be saved to your downloads folder.
4. **Place the file**: Move the downloaded `.csv` file into your Documents folder (`~/Documents` on Linux/macOS, `%USERPROFILE%\Documents` on Windows) or into the `LibreLinkUp-Importer` folder.

5. **Import it**:
```bash
python import_csv.py
```
Dates and units are detected from the file. Use `--date-order dmy|mdy` if day and month are ambiguous, and `--timezone Europe/London` (an IANA name) if the export was made in another timezone than this computer's. The export has no high/low flags, so `is_high`, `is_low` and `measurement_color` are `null` for CSV records.

## Continuity Docs
See `AGENTS.md`, `TASKS.md`, `DECISIONS.md`, and `HANDOFF.md` for project state and conventions.

## License
GPL-3.0-or-later. See [LICENSE](LICENSE).
