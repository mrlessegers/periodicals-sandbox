"""Copy the sandbox's records into the "Other Sheet" (the updated copy of UPFI's working file).

The Other Sheet keeps UPFI's legacy layout: one tab, "upfifilmperiodical-index", with issue rows and
their article rows under them, plus a MONITORING tab with one row per issue. This script reads the
sandbox's tabs in sheets/ and brings the Other Sheet up to date:

* Records are matched by identifier (issues) and article_identifier (articles), never by objectid,
  because objectids differ between the two sheets.
* Changed cataloguing fields are written into the existing row and the changed cells turn yellow.
  The Other Sheet keeps its own objectid, originalorder, filename, link and month.
* Articles that are not in the Other Sheet yet are inserted under their issue (after its last
  article), coloured green, with a fresh objectid after the Sheet's highest one. Issues that are not
  in the Other Sheet yet are added at the bottom with their articles.
* MONITORING: every issue that has articles gets Cataloged? ticked, Date Cataloged (date of its first
  "Created" history entry), Cataloged by ("Last, F.") and No = 1, and the row A:O turns yellow.
  Rows already ticked are left alone, and Checked?/Indexed? are never touched.
* Nothing is ever deleted. Records in the Other Sheet that are not in the sandbox are only listed.
* Every change is logged on the "Sandbox changes" tab (row, record, change, column, old, new).

Authentication: a Google service account whose JSON key is in the environment variable
OTHER_SHEET_SERVICE_ACCOUNT. The Other Sheet must be shared with the service account's e-mail
address as Editor.

Usage:
  python3 scripts/sync_other_sheet.py --dry-run          # show what would change, write nothing
  python3 scripts/sync_other_sheet.py                    # apply (stops if there are > --max-edits)
  python3 scripts/sync_other_sheet.py --max-edits 0      # apply with no limit
"""
import argparse
import csv
import datetime
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"

SPREADSHEET_ID = os.environ.get("OTHER_SHEET_ID") or "18_v2iCTBa6htbVyVbKdXGCMRMqdUvntxO2HWE68INs4"
MAIN_TAB = "upfifilmperiodical-index"
MON_TAB = "MONITORING"
LOG_TAB = "Sandbox changes"

# Columns the Other Sheet keeps as they are (its own numbering, image paths and links), plus the keys.
KEEP = {"objectid", "originalorder", "filename", "youtubeid", "vimeoid", "link", "month",
        "identifier", "article_identifier", "record_level", "issue_id"}
LIVE_RAW = "https://raw.githubusercontent.com/upfifilmarchives/periodicals/main"
GREEN = {"red": 0.851, "green": 0.918, "blue": 0.824}
YELLOW = {"red": 1, "green": 0.945, "blue": 0.8}
DEFAULT_CATALOGUER = os.environ.get("DEFAULT_CATALOGUER") or "Mendizabal, A."
HISTORY_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2}) \(([^;)]+);\s*([^)]+)\)")


# ---------------------------------------------------------------- reading the sandbox

def read_tab(name):
    with open(SHEETS / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def norm(v):
    return (v or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def col_letter(i):
    """0-based column index -> A1 letters."""
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def load_indexers():
    """Map every spelling of an indexer's name to 'Last, F.' as MONITORING writes it."""
    names = {}
    path = ROOT / "data" / "indexers.csv"
    if path.exists():
        with open(path, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                canon = r["name"].strip()
                for n in [canon] + [v.strip() for v in r.get("variants", "").split(";") if v.strip()]:
                    names[n.lower()] = canon
    return names


def last_first(name, indexers):
    """'A. Mendizabal' -> 'Mendizabal, A.'. Unknown names (e.g. 'Claude') return None."""
    n = name.strip()
    n = re.sub(r"\.UPD$", "", n)
    canon = indexers.get(n.lower())
    if not canon:
        surname = n.split()[-1].lower() if n.split() else ""
        hits = {c for k, c in indexers.items() if c.split()[-1].lower() == surname}
        canon = hits.pop() if len(hits) == 1 else None
    if not canon:
        return None
    parts = canon.split()
    return f"{parts[-1]}, {' '.join(parts[:-1])}"


def first_created(history, indexers):
    """(date, 'Last, F.') of the first history entry, or None."""
    for m in HISTORY_RE.finditer(history or ""):
        y, mo, d, _what, who = m.groups()
        return datetime.date(int(y), int(mo), int(d)), last_first(who, indexers)
    return None


# ---------------------------------------------------------------- the plan (pure, testable)

class Plan:
    def __init__(self):
        self.edits = []         # (row, col, old, new, record_id)  rows are 1-based, as in the Sheet
        self.blocks = []        # {"after": row, "rows": [dict, ...], "issue": id, "new_issue": bool}
        self.ticks = []         # (mon_row, accession, date, by)
        self.not_in_sandbox = []
        self.not_in_monitoring = []
        self.warnings = []

    @property
    def new_rows(self):
        return sum(len(b["rows"]) for b in self.blocks)


def make_plan(sheet, mon, periodicals, issues, articles):
    """sheet / mon: lists of rows (lists of str) as read from the Other Sheet, header first."""
    plan = Plan()
    header = sheet[0]
    col = {h: i for i, h in enumerate(header) if h.strip()}
    width = len(header)
    rows = [r + [""] * (width - len(r)) for r in sheet]
    for need in ("objectid", "identifier", "article_identifier", "record_level"):
        if need not in col:
            raise SystemExit(f"The Other Sheet has no '{need}' column; is the header row still row 1?")

    issue_row, article_row, block_end = {}, {}, {}
    max_oid = 0
    for i, r in enumerate(rows[1:], start=2):
        m = re.search(r"(\d+)$", r[col["objectid"]])
        if m:
            max_oid = max(max_oid, int(m.group(1)))
        level = r[col["record_level"]].strip()
        if level == "Issue Record":
            key = r[col["identifier"]].strip()
            if key in issue_row:
                plan.warnings.append(f"Issue {key} is in the Other Sheet twice (rows {issue_row[key]} and {i}); row {i} is ignored.")
                continue
            issue_row[key] = i
            block_end[key] = max(block_end.get(key, 0), i)
        elif level == "Article Record":
            key = r[col["article_identifier"]].strip()
            if key in article_row:
                plan.warnings.append(f"Article {key} is in the Other Sheet twice (rows {article_row[key]} and {i}); row {i} is ignored.")
                continue
            article_row[key] = i
            iid = key.rsplit(".", 1)[0]
            block_end[iid] = max(block_end.get(iid, 0), i)

    issue_fields = [f for f in issues[0].keys() if f in col and f not in KEEP] + ["periodical_type"] if issues else []
    article_fields = [f for f in articles[0].keys() if f in col and f not in KEEP] if articles else []
    issue_by_id = {}
    for i in issues:
        p = periodicals.get(i["periodical_name"], {})
        i = dict(i)
        i["periodical_type"] = p.get("periodical_type", "")
        i["publisher"] = i.get("publisher") or p.get("publisher", "")
        issue_by_id[i["identifier"]] = i

    def diff(rownum, rec, fields, rid):
        r = rows[rownum - 1]
        for f in fields:
            if f not in col:
                continue
            old, new = r[col[f]], rec.get(f, "")
            if norm(old) != norm(new):
                plan.edits.append((rownum, col[f], old, new, rid))

    next_oid = [max_oid]

    def new_row(rec, level, issue=None):
        next_oid[0] += 1
        d = {h: "" for h in col}
        for f in col:
            if f not in KEEP or f == "identifier" or f == "article_identifier":
                d[f] = rec.get(f, "")
        d["objectid"] = f"upfiperiod_{next_oid[0]:06d}"
        d["record_level"] = level
        if level == "Issue Record":
            d["month"] = rec.get("month", "")
        fn = rec.get("filename", "")
        d["filename"] = fn[len(LIVE_RAW):] if fn.startswith(LIVE_RAW) else fn
        if issue is not None:  # article rows in the Other Sheet repeat the issue's date and publisher
            for f in ("date", "publisher"):
                if f in col and not d.get(f):
                    d[f] = issue.get(f, "")
        return d

    by_issue = {}
    for a in articles:
        by_issue.setdefault(a["issue_id"], []).append(a)

    for iid, issue in issue_by_id.items():
        if iid in issue_row:
            diff(issue_row[iid], issue, issue_fields, iid)
        kids = by_issue.get(iid, [])
        fresh = []
        for a in kids:
            aid = a["article_identifier"]
            if aid in article_row:
                diff(article_row[aid], a, article_fields, aid)
            else:
                fresh.append(a)
        if iid in issue_row:
            if fresh:
                plan.blocks.append({"after": block_end[iid], "issue": iid, "new_issue": False,
                                    "rows": [new_row(a, "Article Record", issue) for a in fresh]})
        else:
            plan.blocks.append({"after": len(rows), "issue": iid, "new_issue": True,
                                "rows": [new_row(issue, "Issue Record")] +
                                        [new_row(a, "Article Record", issue) for a in fresh]})

    sandbox_articles = {a["article_identifier"] for a in articles}
    plan.not_in_sandbox = sorted([k for k in issue_row if k not in issue_by_id] +
                                 [k for k in article_row if k not in sandbox_articles])
    orphans = [a["article_identifier"] for a in articles if a["issue_id"] not in issue_by_id]
    if orphans:
        plan.warnings.append(f"{len(orphans)} sandbox articles point at an issue that does not exist and were skipped, e.g. {orphans[0]}.")

    # MONITORING
    indexers = load_indexers()
    mon_row = {}
    for i, r in enumerate(mon[1:], start=2):
        if r and r[0].strip():
            mon_row.setdefault(r[0].strip(), (i, r + [""] * (7 - len(r))))
    for iid in issue_by_id:
        kids = by_issue.get(iid, [])
        if not kids:
            continue
        if iid not in mon_row:
            plan.not_in_monitoring.append(iid)
            continue
        i, r = mon_row[iid]
        if str(r[2]).strip().upper() == "TRUE":
            continue
        firsts = [first_created(a.get("indexing_history", ""), indexers) for a in kids]
        firsts = [f for f in firsts if f]
        named = [f for f in firsts if f[1]]
        when = min(f[0] for f in firsts) if firsts else datetime.date.today()
        who = min(named)[1] if named else DEFAULT_CATALOGUER
        plan.ticks.append((i, iid, when, who))
    plan.blocks.sort(key=lambda b: b["after"])
    return plan


def final_rows(plan):
    """After the inserts, where each block starts, and a function mapping old row -> new row."""
    starts, shift = [], 0
    for b in plan.blocks:  # sorted by "after", ascending
        starts.append(b["after"] + 1 + shift)
        shift += len(b["rows"])
    afters = [(b["after"], len(b["rows"])) for b in plan.blocks]

    def moved(row):
        return row + sum(n for a, n in afters if a < row)
    return starts, moved


# ---------------------------------------------------------------- the Google Sheets API

class SheetsAPI:
    BASE = "https://sheets.googleapis.com/v4/spreadsheets/"

    def __init__(self, key_json, spreadsheet_id):
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        info = json.loads(key_json)
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
        self.email = info.get("client_email", "")
        self.s = AuthorizedSession(creds)
        self.id = spreadsheet_id

    def _check(self, resp):
        if resp.status_code >= 400:
            msg = resp.text[:500]
            if resp.status_code in (403, 404):
                msg += (f"\nIs the Other Sheet shared with {self.email} as Editor?")
            raise SystemExit(f"Google Sheets API error {resp.status_code}: {msg}")
        return resp.json()

    def tabs(self):
        j = self._check(self.s.get(self.BASE + self.id,
                                   params={"fields": "sheets.properties(sheetId,title,gridProperties)"}))
        return {t["properties"]["title"]: t["properties"] for t in j["sheets"]}

    def values(self, a1):
        j = self._check(self.s.get(self.BASE + self.id + "/values/" + quote(a1, safe=""),
                                   params={"valueRenderOption": "FORMATTED_VALUE"}))
        return j.get("values", [])

    def write(self, data, option="RAW", chunk=1000):
        for k in range(0, len(data), chunk):
            self._check(self.s.post(self.BASE + self.id + "/values:batchUpdate",
                                    json={"valueInputOption": option, "data": data[k:k + chunk]}))

    def update(self, requests, chunk=2000):
        for k in range(0, len(requests), chunk):
            self._check(self.s.post(self.BASE + self.id + ":batchUpdate", json={"requests": requests[k:k + chunk]}))

    def append(self, a1, rows, chunk=2000):
        for k in range(0, len(rows), chunk):
            self._check(self.s.post(self.BASE + self.id + "/values/" + quote(a1, safe="") + ":append",
                                    params={"valueInputOption": "RAW", "insertDataOption": "INSERT_ROWS"},
                                    json={"values": rows[k:k + chunk]}))


def q(tab):
    return "'" + tab.replace("'", "''") + "'"


def colour(sheet_id, r0, r1, c0, c1, rgb):
    return {"repeatCell": {
        "range": {"sheetId": sheet_id, "startRowIndex": r0, "endRowIndex": r1, "startColumnIndex": c0, "endColumnIndex": c1},
        "cell": {"userEnteredFormat": {"backgroundColor": rgb}},
        "fields": "userEnteredFormat.backgroundColor"}}


def apply(api, plan, header, tabs, today):
    main = tabs[MAIN_TAB]
    sid, grid_rows = main["sheetId"], main["gridProperties"]["rowCount"]
    width = len(header)
    last = col_letter(width - 1)
    stamp = today.isoformat() + " sync from sandbox"
    log = []

    # 1. make room for new rows, bottom block first so the row numbers above stay valid
    reqs = []
    for b in sorted(plan.blocks, key=lambda b: -b["after"]):
        n = len(b["rows"])
        if b["after"] >= grid_rows:
            reqs.append({"appendDimension": {"sheetId": sid, "dimension": "ROWS", "length": n}})
        else:
            reqs.append({"insertDimension": {"range": {"sheetId": sid, "dimension": "ROWS",
                                                       "startIndex": b["after"], "endIndex": b["after"] + n},
                                             "inheritFromBefore": True}})
    if reqs:
        api.update(reqs)

    starts, moved = final_rows(plan)
    data, formulas, fmt = [], [], []
    # the unnamed column right after "pages" holds a formula ("Title by Creator, pages | ")
    z = header.index("pages") + 1 if "pages" in header else None
    has_z = (z is not None and z < width and not header[z].strip()
             and all(h in header for h in ("title", "creator")))
    for b, start in zip(plan.blocks, starts):
        values = [[d.get(h, "") if h.strip() else "" for h in header] for d in b["rows"]]
        end = start + len(values) - 1
        data.append({"range": f"{q(MAIN_TAB)}!A{start}:{last}{end}", "values": values})
        fmt.append(colour(sid, start - 1, end, 0, width, GREEN))
        for k, d in enumerate(b["rows"]):
            r = start + k
            if has_z and d["record_level"] == "Article Record":
                R, S, Y = (col_letter(header.index(h)) for h in ("title", "creator", "pages"))
                formulas.append({"range": f"{q(MAIN_TAB)}!{col_letter(z)}{r}",
                                 "values": [[f'={R}{r}&" by "&{S}{r}&", "&{Y}{r}&" | "']]})
            rid = d.get("article_identifier") or d.get("identifier")
            log.append([str(r), rid, stamp + ": added", "", "", d.get("title", "")])

    # 2. changed cells
    for row, c, old, new, rid in plan.edits:
        r = moved(row)
        data.append({"range": f"{q(MAIN_TAB)}!{col_letter(c)}{r}", "values": [[new]]})
        fmt.append(colour(sid, r - 1, r, c, c + 1, YELLOW))
        log.append([str(r), rid, stamp + ": edited", header[c], old, new])
    api.write(data, "RAW")
    if formulas:
        api.write(formulas, "USER_ENTERED")

    # 3. MONITORING
    if plan.ticks:
        mon_id = tabs[MON_TAB]["sheetId"]
        mdata = []
        for r, iid, when, who in plan.ticks:
            mdata += [{"range": f"{q(MON_TAB)}!C{r}:E{r}", "values": [[True, f"{when.month}/{when.day}/{when.year}", who]]},
                      {"range": f"{q(MON_TAB)}!G{r}", "values": [[1]]}]
            fmt.append(colour(mon_id, r - 1, r, 0, 15, YELLOW))
            log.append([str(r), iid, stamp + ": MONITORING Cataloged? ticked", "Cataloged?", "FALSE", f"TRUE ({who})"])
        api.write(mdata, "USER_ENTERED")
    if fmt:
        api.update(fmt)
    if log and LOG_TAB in tabs:
        api.append(f"{q(LOG_TAB)}!A:F", log)


# ---------------------------------------------------------------- report

def report(plan, header, applied):
    verb = "Changed" if applied else "Would change"
    lines = ["## Sync to the Other Sheet", "",
             f"- {verb} **{len(plan.edits)}** cells in existing rows",
             f"- {'Added' if applied else 'Would add'} **{plan.new_rows}** rows "
             f"({sum(1 for b in plan.blocks if b['new_issue'])} new issues)",
             f"- {'Ticked' if applied else 'Would tick'} **{len(plan.ticks)}** issues as Cataloged on MONITORING",
             f"- {len(plan.not_in_sandbox)} records are in the Other Sheet but not in the sandbox (left alone)"]
    if plan.not_in_monitoring:
        lines.append(f"- {len(plan.not_in_monitoring)} catalogued issues have no MONITORING row: "
                     + ", ".join(plan.not_in_monitoring[:20]))
    for w in plan.warnings:
        lines.append(f"- Warning: {w}")
    by_col = {}
    for _r, c, *_ in plan.edits:
        by_col[header[c]] = by_col.get(header[c], 0) + 1
    if by_col:
        lines += ["", "| Column | Cells |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(by_col.items(), key=lambda x: -x[1])]
    if plan.edits:
        lines += ["", "First changes:", "", "| Row | Record | Column | Old | New |", "|---|---|---|---|---|"]
        cut = lambda s: norm(s).replace("|", "\\|").replace("\n", " ")[:80]
        for r, c, old, new, rid in plan.edits[:15]:
            lines.append(f"| {r} | {rid} | {header[c]} | {cut(old)} | {cut(new)} |")
    return "\n".join(lines) + "\n"


def write_plan_csv(plan, header, path):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["change", "row", "record", "column", "old", "new"])
        for r, c, old, new, rid in plan.edits:
            w.writerow(["edit", r, rid, header[c], old, new])
        for b in plan.blocks:
            for d in b["rows"]:
                w.writerow(["add after row %d" % b["after"], "", d.get("article_identifier") or d.get("identifier"), "", "", d.get("title", "")])
        for r, iid, when, who in plan.ticks:
            w.writerow(["MONITORING tick", r, iid, "Cataloged?", "FALSE", f"{when.isoformat()} {who}"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="only report what would change")
    ap.add_argument("--max-edits", type=int, default=300,
                    help="stop without writing if more cells than this would change (0 = no limit)")
    ap.add_argument("--summary", help="append the report to this file (e.g. $GITHUB_STEP_SUMMARY)")
    ap.add_argument("--plan-csv", help="write every planned change to this CSV")
    args = ap.parse_args()

    key = os.environ.get("OTHER_SHEET_SERVICE_ACCOUNT", "").strip()
    if not key:
        raise SystemExit("OTHER_SHEET_SERVICE_ACCOUNT is not set (the service account's JSON key).")
    api = SheetsAPI(key, SPREADSHEET_ID)
    tabs = api.tabs()
    for t in (MAIN_TAB, MON_TAB):
        if t not in tabs:
            raise SystemExit(f"The Other Sheet has no tab called '{t}'.")
    sheet = api.values(f"{q(MAIN_TAB)}!A:{col_letter(tabs[MAIN_TAB]['gridProperties']['columnCount'] - 1)}")
    mon = api.values(f"{q(MON_TAB)}!A:G")

    periodicals = {p["periodical_name"]: p for p in read_tab("periodicals.csv")}
    plan = make_plan(sheet, mon, periodicals, read_tab("issues.csv"), read_tab("articles.csv"))
    header = sheet[0]

    too_many = args.max_edits and len(plan.edits) + plan.new_rows > args.max_edits
    applied = not args.dry_run and not too_many
    text = report(plan, header, applied)
    if too_many and not args.dry_run:
        text += (f"\n**Nothing was written:** {len(plan.edits) + plan.new_rows} changes is more than the limit of "
                 f"{args.max_edits}. Check the list, then run the workflow by hand with \"Allow a large sync\" ticked.\n")
    if args.plan_csv:
        write_plan_csv(plan, header, args.plan_csv)
    if applied:
        apply(api, plan, header, tabs, datetime.date.today())
    print(text)
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as fh:
            fh.write(text)
    if too_many and not args.dry_run:
        sys.exit(1)


if __name__ == "__main__":
    main()
