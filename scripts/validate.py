"""Check the sheet tabs against the FIAF P.I.P. rules and UPFI's local rules.

Errors stop the site from being published (broken links between tabs, codes not on the FIAF
lists). Warnings are listed for indexers to work through but do not block publishing.

Usage:  python3 scripts/validate.py [--summary FILE]
Writes a Markdown report to FILE (GitHub Actions passes $GITHUB_STEP_SUMMARY) and exits 1 on errors.
"""
import collections
import csv
import re
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checking  # noqa: E402
import periodical_collections as collections_rules  # noqa: E402
from title_case import is_title_case  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
AUTH = SHEETS / "authorities"

MONTH = r"(Jan|Feb|Mar|Apr|May|June|July|Aug|Sept|Oct|Nov|Dec|Spring|Summer|Autumn|Fall|Winter)"
MONTH_RE = re.compile(rf"^{MONTH}(-{MONTH})*$")
PAGES_RE = re.compile(r"^(p\. \d+|pp\. \d+-\d+(, ?\d+(-\d+)?)*|pp\. \d+(, ?\d+(-\d+)?)+|insert .+|Web \[n\.p\.\])( \(\d+ p\))?$")
AUTHOR_RE = re.compile(r"^[^,]+, [^,]+$")
# Collective bylines that need no "Last, First" form and no check. Other names with no comma are accepted as
# collective or corporate bylines but listed for checking (the Catalogue forms accept any of them).
COLLECTIVE_RE = re.compile(r"^(the )?(editors?|editorial (staff|board|team)|staff|staff writers?|others)$", re.I)
SECTION_DASH_RE = re.compile(r"^([^-:]{2,40}?) - (?=\S)")  # "Opening shots - Must-see movies."
FILM_ONLY_RE = re.compile(r"^<em>[^<]+</em>\.?$")  # title is just an italicised film title
FILM_RE = re.compile(r"^(?P<title>.+) \((?P<countries>[A-Z]{1,3}(/[A-Z]{1,3})*), (?P<rest>.*)\)$")
REVIEW_NATURES = {"R", "S"}
HEADING_FIELDS = ["biographical_heading", "corporate_name_heading", "film_description_heading",
                  "TV_description_heading", "subject"]
AUTHORITY_FILES = {"biographical_heading": "persons", "corporate_name_heading": "corporate_bodies",
                   "film_description_heading": "films", "TV_description_heading": "tv_titles",
                   "subject": "subjects"}

errors = collections.defaultdict(list)
warnings = collections.defaultdict(list)


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def split_multi(value):
    return [p.strip() for p in re.split(r"\s*;\s*", value or "") if p.strip()]


def codes(value):
    """'S Short Review; IL Illustration(s)' -> ['S', 'IL']"""
    return [p.split(" ", 1)[0] for p in split_multi(value)]


def main():
    periodicals = {p["periodical_name"] for p in read(SHEETS / "periodicals.csv")}
    issues = read(SHEETS / "issues.csv")
    articles = read(SHEETS / "articles.csv")
    countries = {c["code"] for c in read(AUTH / "countries.csv")}
    nature1 = {c["code"] for c in read(AUTH / "nature1.csv")}
    nature2 = {c["code"] for c in read(AUTH / "nature2.csv")}
    authorities = {}
    for field, name in AUTHORITY_FILES.items():
        rows = read(AUTH / f"{name}.csv")
        authorities[field] = {r["heading"] for r in rows} | {u.strip() for r in rows for u in split_multi(r["use_for"])}

    indexer_names, indexer_variants = checking.indexers()
    today = datetime.date.today().isoformat()

    seen = collections.Counter(r["objectid"] for r in issues + articles)
    for oid, n in seen.items():
        if n > 1:
            errors["Duplicate objectid"].append(oid)

    issue_ids = set()
    for i in issues:
        ref = i["identifier"] or i["objectid"]
        issue_ids.add(i["identifier"])
        if i["periodical_name"] not in periodicals:
            errors["Issue's periodical is not on the Periodicals tab"].append(f'{ref}: {i["periodical_name"]}')
        if not collections_rules.ISSUE_ID_RE.match(i["identifier"]):
            errors["Issue number not in a collection's series (UPFI-TCC-PER-00001, UPFI-PER-00001)"].append(f'{i["objectid"]}: {i["identifier"] or "(blank)"}')
        src = collections_rules.split_list(i.get("source"))
        for s in src:
            if s not in collections_rules.BY_SOURCE:
                warnings["Collection (source) not one of the periodical collections"].append(f'{ref}: {s}')
        loc, cop = collections_rules.split_list(i.get("location")), collections_rules.split_list(i.get("copies"))
        if len(src) > 1 and (len(loc) != len(src) or len(cop) != len(src)):
            errors["Issue held by several collections needs one shelf location and one number of copies for each"].append(
                f'{ref}: {i.get("source")} | {i.get("location")} | {i.get("copies")}')
        if any(not re.match(r"^[1-9]\d{0,2}$", c) for c in cop):
            errors["Copies must be whole numbers from 1 up"].append(f'{ref}: {i.get("copies")}')
        if i["month"] and not MONTH_RE.match(i["month"]):
            warnings["Month not in FIAF form (Jan, Sept, Mar-Apr, Summer)"].append(f'{ref}: {i["month"]}')
        if not re.match(r"^\d{4}(-\d{4})?$", i["date"]):
            warnings["Year missing or not four digits"].append(f'{ref}: {i["date"] or "(blank)"}')

    # sections a magazine uses 3+ times as "Section - Title" (UPFI writes "Section. Title")
    issue_mag = {i["identifier"]: i["periodical_name"] for i in issues}
    dash_count = collections.Counter()
    for a in articles:
        t = re.sub(r"<[^>]+>", "", a["title"]).strip()
        m = SECTION_DASH_RE.match(t)
        if m and not FILM_ONLY_RE.match(a["title"].split(" - ", 1)[0].strip()):
            dash_count[(issue_mag.get(a["issue_id"]), m.group(1).strip().lower())] += 1
    dash_sections = {k for k, n in dash_count.items() if n >= 3}
    for a in articles:
        ref = a["article_identifier"] or a["objectid"]
        if a["issue_id"] not in issue_ids:
            errors["Article points at an issue that does not exist"].append(f'{ref}: {a["issue_id"]}')
        if not collections_rules.ARTICLE_ID_RE.match(a["article_identifier"]):
            errors["Article identifier malformed"].append(f'{a["objectid"]}: {a["article_identifier"]}')
        n1 = codes(a["nature1_heading"])
        if not n1:
            errors["Nature 1 missing (obligatory)"].append(ref)
        for c in n1:
            if c not in nature1:
                errors["Nature 1 code not on the FIAF list"].append(f"{ref}: {c}")
        for c in codes(a["nature2_heading"]):
            if c not in nature2:
                errors["Nature 2 code not on the FIAF list"].append(f"{ref}: {c}")
        for film in split_multi(a["film_description_heading"]):
            m = FILM_RE.match(film)
            if not m:
                warnings["Film heading not in form TITLE (CC, Director, Year)"].append(f"{ref}: {film}")
                continue
            for c in m.group("countries").split("/"):
                if c not in countries:
                    errors["Film heading country code not on the FIAF list"].append(f"{ref}: {film}")
        for h in split_multi(a.get("lcsh_subject")):
            parts = h.split("--")
            if any(not p.strip() for p in parts) or " --" in h or "-- " in h:
                warnings["LC subject heading not in LC form (Heading--Subdivision, no spaces round --, no empty parts)"].append(f"{ref}: {h}")
        for field in HEADING_FIELDS:
            for h in split_multi(a[field]):
                if h not in authorities[field]:
                    warnings[f"Heading not yet on the {AUTHORITY_FILES[field]} authority tab"].append(f"{ref}: {h}")
        if not any(a[f].strip() for f in HEADING_FIELDS) and not a.get("lcsh_subject", "").strip():
            warnings["No heading (FIAF: every entry has at least one)"].append(ref)
        if not a["abstract"].strip() and not (set(n1) & REVIEW_NATURES):
            warnings["No abstract (FIAF: obligatory except film reviews)"].append(ref)
        for au in split_multi(a["creator"]):
            if not AUTHOR_RE.match(au) and not COLLECTIVE_RE.match(au):
                if "," not in au:
                    warnings["Creator with no comma: check it is a collective or corporate byline, not a person"].append(f"{ref}: {au}")
                else:
                    warnings["Author not in form 'Last, First'"].append(f"{ref}: {au}")
        if a["pages"] and not PAGES_RE.match(a["pages"]):
            warnings["Page field in an unexpected form"].append(f'{ref}: {a["pages"]}')
        check_articles(a, ref, indexer_names, indexer_variants, today)
        plain_title = re.sub(r"<[^>]+>", "", a["title"]).strip()
        if plain_title and not re.search(r"[.?!]$", plain_title):
            warnings["Title without final punctuation"].append(f"{ref}: {plain_title}")
        if is_title_case(a["title"]):
            warnings["Title in Title Case (FIAF: sentence case; suggestions in drafts/title-case-review.csv)"].append(f"{ref}: {plain_title}")
        # UPFI local rule on section names in titles (see README, "UPFI local rules")
        if "S" in n1 and FILM_ONLY_RE.match(a["title"].strip()):
            warnings["Short review titled with the film only (UPFI: 'Section name. Film title')"].append(f"{ref}: {plain_title}")
        m = SECTION_DASH_RE.match(plain_title)
        raw_prefix = a["title"].split(" - ", 1)[0].strip()
        if m and not FILM_ONLY_RE.match(raw_prefix) and (issue_mag.get(a["issue_id"]), m.group(1).strip().lower()) in dash_sections:
            warnings["Section name joined with ' - ' (UPFI: 'Section name. Article title')"].append(f"{ref}: {plain_title}")

    by_issue = collections.defaultdict(list)
    for a in articles:
        by_issue[a["issue_id"]].append(a)
    states = collections.Counter(checking.issue_status(by_issue[i["identifier"]])["state"]
                                 for i in issues if by_issue[i["identifier"]])
    n_checked = sum(1 for a in articles if checking.check_status(a)[0])
    lines = ["# Index validation", "",
             f"{len(issues)} issues and {len(articles)} articles checked. "
             f"{sum(map(len, errors.values()))} errors, {sum(map(len, warnings.values()))} warnings.", "",
             f"Checking: {n_checked:,} of {len(articles):,} articles marked as checked. Issues with articles: "
             f"{states['yes']} fully checked, {states['partly']} partly checked, {states['no']} not yet checked.", ""]
    for title, group in (("Errors (block publishing)", errors), ("Warnings", warnings)):
        lines += [f"## {title}", ""]
        if not group:
            lines += ["None.", ""]
        for k, items in sorted(group.items(), key=lambda kv: -len(kv[1])):
            lines += [f"<details><summary>{k}: {len(items)}</summary>", ""]
            lines += [f"- {x}" for x in items[:200]]
            if len(items) > 200:
                lines.append(f"- ... and {len(items) - 200} more")
            lines += ["", "</details>", ""]
    lines += clippings_report()
    report = "\n".join(lines)
    if "--summary" in sys.argv:
        with open(sys.argv[sys.argv.index("--summary") + 1], "a", encoding="utf-8") as fh:
            fh.write(report)
    for title, group in (("ERROR", errors), ("warning", warnings)):
        for k, items in sorted(group.items(), key=lambda kv: -len(kv[1])):
            print(f"{title}: {k}: {len(items)}")
    sys.exit(1 if errors else 0)


def clippings_report():
    """UPFI Newsclippings (sheets/clippings/). Its problems never stop the sync: a clipping with an
    error is simply left off the site (build_clippings.py) until it is fixed."""
    import clippings_rules as rules
    folders, papers, types, clippings = rules.load()
    if not clippings:
        return []
    errs, warns = collections.defaultdict(list), collections.defaultdict(list)
    for c in clippings:
        e, w = rules.problems(c, folders, papers, types)
        ref = c.get("clipping_id") or "(no ID)"
        for k in e:
            errs[k.split(" '")[0].split(" (")[0]].append(f"{ref}: {k}")
        for k in w:
            warns[k.split(" '")[0].split(" (")[0].split(":")[0]].append(f"{ref}: {k}")
    n_checked = sum(1 for c in clippings if checking.check_status(c)[0])
    lines = ["# UPFI Newsclippings", "",
             f"{len(clippings)} clippings in {len({c.get('vf_number') for c in clippings})} Vertical File folders. "
             f"{n_checked} checked (only checked clippings with no errors appear on the site).", ""]
    for title, group in (("Errors (keep the clipping off the site)", errs), ("Warnings", warns)):
        lines += [f"## {title}", ""]
        if not group:
            lines += ["None.", ""]
        for k, items in sorted(group.items(), key=lambda kv: -len(kv[1])):
            lines += [f"<details><summary>{k}: {len(items)}</summary>", ""] + [f"- {x}" for x in items[:200]] + ["", "</details>", ""]
    for title, group in (("clipping ERROR", errs), ("clipping warning", warns)):
        for k, items in sorted(group.items(), key=lambda kv: -len(kv[1])):
            print(f"{title}: {k}: {len(items)}")
    return lines


def check_articles(a, ref, names, variants, today):
    """Checked by / Date checked, and the indexing history's names and dates."""
    by, date = (a.get("checked_by") or "").strip(), (a.get("date_checked") or "").strip()
    if by and names and by not in names:
        hint = f" (use {variants[by]})" if by in variants else ""
        warnings["Checked by is not on the indexer list (data/indexers.csv)"].append(f"{ref}: {by}{hint}")
    if date and not checking.DATE_RE.match(date):
        warnings["Date checked not in the form YYYY-MM-DD"].append(f"{ref}: {date}")
    elif date and date > today:
        warnings["Date checked is in the future"].append(f"{ref}: {date}")
    if by and not date:
        warnings["Checked by without a date checked"].append(ref)
    if date and not by:
        warnings["Date checked without a Checked by name"].append(ref)
    history = a.get("indexing_history") or ""
    if history.strip() and not checking.parse_history(history):
        warnings["Indexing history not in the form 'YYYY-MM-DD (Action; Name)'"].append(f"{ref}: {history[:80]}")
    for e in checking.parse_history(history):
        if names and e["who"] in variants:
            warnings["Indexer's name spelled differently from data/indexers.csv"].append(f"{ref}: {e['who']} (use {variants[e['who']]})")
    edited = checking.edited_after_check(a)
    if edited:
        warnings["Edited after it was checked (check again)"].append(f"{ref}: edited {edited}")


if __name__ == "__main__":
    main()
