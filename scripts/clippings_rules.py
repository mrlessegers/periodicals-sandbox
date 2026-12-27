"""Rules for UPFI Newsclippings records, shared by validate.py and build_clippings.py.

Clippings are a separate collection from the FIAF Periodical Index. They live in three tabs,
saved as sheets/clippings/*.csv:

    vertical_files.csv  one row per Vertical File folder (VF0675 = "1982 - Cain at Abel - Lino Brocka")
    newspapers.csv      one row per newspaper title, plus "Newspaper not identified"
    clippings.csv       one row per clipping, on a mount sheet in a folder

A clipping's ID is its folder and sheet number, as on the sheet scans (VF0675-07), with a letter
only when one sheet holds two separate clippings (VF0712-03a, VF0712-03b).

Problems found here never stop the periodical index from being published. A clipping with an
error is left off the site until it is fixed; warnings are listed for the cataloguers.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "sheets" / "clippings"
NOT_IDENTIFIED = "Newspaper not identified"
ID_RE = re.compile(r"^(?P<vf>VF\d{4})-(?P<sheet>\d{2})(?P<letter>[a-z]?)$")
VF_RE = re.compile(r"^VF\d{4}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PAGES_RE = re.compile(r"^(p\. [A-Z]?\d+[A-Z]?|pp\. [A-Z]?\d+[A-Z]?(-[A-Z]?\d+[A-Z]?)?(, ?[A-Z]?\d+[A-Z]?(-[A-Z]?\d+[A-Z]?)?)*|\[n\.p\.\])$")
LANGUAGES = {"eng": "English", "fil": "Filipino", "fil; eng": "Taglish", "ceb": "Cebuano", "ilo": "Ilocano",
             "hil": "Hiligaynon"}
REQUIRED = ["clipping_id", "vf_number", "sheet", "newspaper", "headline", "creator", "clipping_type", "language",
            "scans", "access_conditions", "indexing_history"]
HEADING_FIELDS = ["film_description_heading", "biographical_heading", "corporate_name_heading", "subject", "lcsh_subject"]


def read(name):
    path = DIR / name
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def load():
    """(folders, newspapers, types, clippings): folders/newspapers/types as dicts by key."""
    folders = {r["vf_number"].strip(): r for r in read("vertical_files.csv") if r.get("vf_number", "").strip()}
    papers = {}
    for r in read("newspapers.csv"):
        title = r.get("title", "").strip()
        if title:
            papers[title] = r
    papers.setdefault(NOT_IDENTIFIED, {"title": NOT_IDENTIFIED, "code": "NI", "note": "No dateline strip or masthead"})
    types = {f'{r["code"]} {r["label"]}': r for r in read("clipping_types.csv") if r.get("code")}
    clippings = [r for r in read("clippings.csv") if any((v or "").strip() for v in r.values())]
    return folders, papers, types, clippings


def problems(c, folders, papers, types):
    """(errors, warnings) for one clipping row: lists of short messages."""
    errors, warnings = [], []
    for f in REQUIRED:
        if not (c.get(f) or "").strip():
            errors.append(f"{f} is blank")
    cid = (c.get("clipping_id") or "").strip()
    m = ID_RE.match(cid)
    if cid and not m:
        errors.append(f"clipping ID '{cid}' is not in the form VF0675-07 (folder-sheet, letter only if two on a sheet)")
    vf = (c.get("vf_number") or "").strip()
    if vf and vf not in folders:
        errors.append(f"folder {vf} is not on the Vertical Files tab")
    if m and vf and m.group("vf") != vf:
        errors.append(f"ID {cid} does not match folder {vf}")
    sheet = (c.get("sheet") or "").strip()
    if m and sheet and m.group("sheet") != sheet.zfill(2):
        errors.append(f"ID {cid} does not match sheet {sheet}")
    paper = (c.get("newspaper") or "").strip()
    if paper and paper not in papers:
        errors.append(f"newspaper '{paper}' is not on the Newspapers tab")
    date, note = (c.get("date") or "").strip(), (c.get("date_note") or "").strip()
    if date and not DATE_RE.match(date):
        errors.append(f"date '{date}' is not YYYY-MM-DD")
    if not date and not note:
        errors.append("no date and no date note (give the date, or say what is known in the date note)")
    if paper == NOT_IDENTIFIED and not note:
        warnings.append("newspaper not identified: say in the date note how the date was worked out")
    t = (c.get("clipping_type") or "").strip()
    if t and types and t not in types:
        errors.append(f"clipping type '{t}' is not on the list")
    lang = (c.get("language") or "").strip()
    if lang and lang not in LANGUAGES:
        warnings.append(f"language '{lang}' is not one of {', '.join(LANGUAGES)}")
    pages = (c.get("pages") or "").strip()
    if pages and not PAGES_RE.match(pages):
        warnings.append(f"pages '{pages}' not in the form p. 17, pp. D1, D4 or [n.p.]")
    if not pages:
        warnings.append("no page: give it, or [n.p.] when it was cut off")
    if not any((c.get(f) or "").strip() for f in HEADING_FIELDS):
        warnings.append("no headings yet (catalogued, not indexed)")
    if "thumbnail" in (c.get("access_conditions") or "").lower() and not thumb_path(c).exists():
        warnings.append(f"no thumbnail yet: run scripts/make_clipping_thumbs.py on the folder's scans")
    return errors, warnings


def sheet_id(c):
    """VF0675-07a -> VF0675-07 (thumbnails are made per mount sheet)."""
    m = ID_RE.match((c.get("clipping_id") or "").strip())
    return f'{m.group("vf")}-{m.group("sheet")}' if m else (c.get("clipping_id") or "").strip()


def thumb_path(c):
    return ROOT / "objects" / "web" / "clippings" / f"{sheet_id(c)}.webp"
