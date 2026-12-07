"""Check the sheet tabs against the FIAF P.I.P. rules and UPFI's local rules.

Errors stop the site from being published (broken links between tabs, codes not on the FIAF
lists). Warnings are listed for indexers to work through but do not block publishing.

Usage:  python3 scripts/validate.py [--summary FILE]
Writes a Markdown report to FILE (GitHub Actions passes $GITHUB_STEP_SUMMARY) and exits 1 on errors.
"""
import collections
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
AUTH = SHEETS / "authorities"

MONTH = r"(Jan|Feb|Mar|Apr|May|June|July|Aug|Sept|Oct|Nov|Dec|Spring|Summer|Autumn|Fall|Winter)"
MONTH_RE = re.compile(rf"^{MONTH}(-{MONTH})*$")
PAGES_RE = re.compile(r"^(p\. \d+|pp\. \d+-\d+(, ?\d+(-\d+)?)*|pp\. \d+(, ?\d+(-\d+)?)+|insert .+|Web \[n\.p\.\])( \(\d+ p\))?$")
AUTHOR_RE = re.compile(r"^[^,]+, [^,]+$")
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
        if i["month"] and not MONTH_RE.match(i["month"]):
            warnings["Month not in FIAF form (Jan, Sept, Mar-Apr, Summer)"].append(f'{ref}: {i["month"]}')
        if not re.match(r"^\d{4}(-\d{4})?$", i["date"]):
            warnings["Year missing or not four digits"].append(f'{ref}: {i["date"] or "(blank)"}')

    for a in articles:
        ref = a["article_identifier"] or a["objectid"]
        if a["issue_id"] not in issue_ids:
            errors["Article points at an issue that does not exist"].append(f'{ref}: {a["issue_id"]}')
        if not re.match(r"^UPFI-[A-Z]+-PER-\d+\.\d+$", a["article_identifier"]):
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
            if au != "others" and not AUTHOR_RE.match(au):
                warnings["Author not in form 'Last, First'"].append(f"{ref}: {au}")
        if a["pages"] and not PAGES_RE.match(a["pages"]):
            warnings["Page field in an unexpected form"].append(f'{ref}: {a["pages"]}')
        plain_title = re.sub(r"<[^>]+>", "", a["title"]).strip()
        if plain_title and not re.search(r"[.?!]$", plain_title):
            warnings["Title without final punctuation"].append(f"{ref}: {plain_title}")

    lines = ["# Index validation", "",
             f"{len(issues)} issues and {len(articles)} articles checked. "
             f"{sum(map(len, errors.values()))} errors, {sum(map(len, warnings.values()))} warnings.", ""]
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
    report = "\n".join(lines)
    if "--summary" in sys.argv:
        with open(sys.argv[sys.argv.index("--summary") + 1], "a", encoding="utf-8") as fh:
            fh.write(report)
    for title, group in (("ERROR", errors), ("warning", warnings)):
        for k, items in sorted(group.items(), key=lambda kv: -len(kv[1])):
            print(f"{title}: {k}: {len(items)}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
