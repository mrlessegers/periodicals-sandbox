"""Download every tab of the cataloguing Google Sheet into sheets/.

The Sheet and the tab IDs are listed in sheets/source.json. The Sheet must be shared as
"Anyone with the link: Viewer" so the tabs can be downloaded as CSV without signing in.
Blank rows at the end of a tab are dropped.

Usage:  python3 scripts/pull_sheet.py
"""
import csv
import io
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
URL = "https://docs.google.com/spreadsheets/d/{id}/export?format=csv&gid={gid}"


def main():
    cfg = json.loads((SHEETS / "source.json").read_text())
    for path, gid in cfg["tabs"].items():
        if gid is None:
            # Tab not made in the Sheet yet (e.g. the UPFI Newsclippings tabs): keep the repo copy.
            print(f"skipped {path} (no tab in the Sheet yet; set its gid in sheets/source.json)")
            continue
        url = URL.format(id=cfg["spreadsheet_id"], gid=gid)
        try:
            with urllib.request.urlopen(url, timeout=120) as resp:
                ctype = resp.headers.get("Content-Type", "")
                body = resp.read().decode("utf-8")
        except Exception as exc:  # noqa: BLE001
            sys.exit(f"Could not download {path} (tab {gid}): {exc}")
        if "text/csv" not in ctype:
            sys.exit(f"{path}: Google returned {ctype or 'no content type'}, not CSV. "
                     "Check that the Sheet is shared as 'Anyone with the link: Viewer'.")
        rows = list(csv.reader(io.StringIO(body)))
        while rows and not any(c.strip() for c in rows[-1]):
            rows.pop()
        header = rows[0]
        if path.endswith(("nature1.csv", "nature2.csv")) and "heading" in header:
            # The Sheet adds a 'heading' column for dropdowns; the repo keeps code and label.
            keep = [i for i, h in enumerate(header) if h != "heading"]
            rows = [[r[i] if i < len(r) else "" for i in keep] for r in rows]
        out = SHEETS / path
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="") as fh:
            csv.writer(fh, lineterminator="\r\n").writerows(rows)
        print(f"{path}: {len(rows) - 1} rows")


if __name__ == "__main__":
    main()
