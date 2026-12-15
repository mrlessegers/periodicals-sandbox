"""Checking status and indexing history, shared by validate.py and the page builders.

Every record keeps an `indexing_history`: entries in the form "YYYY-MM-DD (Action; Name)",
joined with "; ", oldest first, e.g.

    2025-06-08 (Entry Created; A. Mendizabal); 2025-07-01 (Entry Checked; A. Mendizabal)

Article records also have `checked_by` and `date_checked` columns (filled by the cataloguing
forms, or by picking a name in the Sheet's Checked by dropdown). Older records were checked
before those columns existed, so when they are blank the last "Checked" entry in the history
is used instead. A later "Check removed" entry clears it.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEXERS_CSV = ROOT / "data" / "indexers.csv"

ENTRY_RE = re.compile(r"(?P<date>\d{4}-\d{2}-\d{2})\s*\((?P<body>[^()]*(?:\([^()]*\)[^()]*)*)\)")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def indexers():
    """{name: role} plus {variant: name} for spellings found in older histories."""
    names, variants = {}, {}
    if INDEXERS_CSV.exists():
        with open(INDEXERS_CSV, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                names[r["name"]] = r.get("role", "")
                for v in re.split(r"\s*;\s*", r.get("variants") or ""):
                    if v:
                        variants[v] = r["name"]
    return names, variants


def parse_history(text):
    """'2025-06-08 (Entry Created; A. Mendizabal); …' -> [{date, action, who, note}], in order."""
    out = []
    for m in ENTRY_RE.finditer(text or ""):
        body = m.group("body").strip()
        action, _, who = body.partition(";")
        action, who = action.strip(), who.strip()
        if not who:  # "Entry Created A. Mendizabal" (no semicolon)
            mm = re.match(r"^(.*?(?:Created|Checked|Edited|Indexed))\s+(.+)$", action)
            if mm:
                action, who = mm.group(1), mm.group(2)
        note = ""
        if ":" in who:  # "Claude: pages checked against scan"
            who, note = (p.strip() for p in who.split(":", 1))
        out.append({"date": m.group("date"), "action": action, "who": who, "note": note})
    return out


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "June", "July", "Aug", "Sept", "Oct", "Nov", "Dec"]
ACTION_LABEL = {"entry created": "Created", "entry checked": "Checked", "created & indexed": "Created and indexed"}


def long_date(iso):
    """'2025-06-08' -> '8 June 2025' (FIAF month abbreviations)."""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", iso or "")
    if not m or not 1 <= int(m.group(2)) <= 12:
        return iso or ""
    return f"{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}"


def history_entries(text, has_headings=None):
    """Display entries. "Indexed" means the record has subject headings, so for an article with none
    (has_headings=False) an older "Created & Indexed" entry is shown as plain "Created"."""
    out = []
    for e in parse_history(text):
        action = ACTION_LABEL.get(e["action"].lower(), e["action"])
        if has_headings is False and e["action"].lower() == "created & indexed":
            action = "Created"
        out.append({"date": e["date"], "date_display": long_date(e["date"]), "action": action,
                    "who": e["who"], "note": e["note"]})
    return out


def is_check(entry):
    return bool(re.search(r"\bchecked\b", entry["action"], re.I)) and "removed" not in entry["action"].lower()


def is_uncheck(entry):
    return bool(re.search(r"check removed", entry["action"], re.I))


def is_edit(entry):
    """Edits and headings added later ("Indexed" on its own, not "Created & Indexed")."""
    a = entry["action"].strip().lower()
    return bool(re.search(r"\bedited\b", a)) or a == "indexed"


def check_status(row):
    """(checked_by, date_checked, from_history) for an article row; ('', '', False) if not checked."""
    by, date = (row.get("checked_by") or "").strip(), (row.get("date_checked") or "").strip()
    if by:
        return by, date, False
    last = None
    for e in parse_history(row.get("indexing_history")):
        if is_check(e):
            last = e
        elif is_uncheck(e):
            last = None
    if last:
        return last["who"], last["date"], True
    return "", "", False


def edited_after_check(row):
    """Date of the first edit after the record was last checked, or ''."""
    by, date, _ = check_status(row)
    if not by or not date:
        return ""
    for e in parse_history(row.get("indexing_history")):
        if is_edit(e) and e["date"] > date:
            return e["date"]
    return ""


def issue_status(articles):
    """Issue-level checking, derived from its articles (like the MONITORING 'Checked?' column)."""
    total = len(articles)
    checked = [check_status(a) for a in articles]
    done = [c for c in checked if c[0]]
    names = sorted({c[0] for c in done})
    dates = sorted(c[1] for c in done if c[1])
    if not total or not done:
        state = "no"
    elif len(done) == total:
        state = "yes"
    else:
        state = "partly"
    return {"state": state, "checked": len(done), "total": total, "by": names,
            "last": dates[-1] if dates else ""}
