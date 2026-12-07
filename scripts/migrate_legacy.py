"""One-time migration of the live site's single CSV into the sheet layout.

Reads the legacy CSV (issue and article rows mixed) and writes:
  sheets/periodicals.csv, sheets/issues.csv, sheets/articles.csv
  sheets/authorities/*.csv  (FIAF code lists + headings seeded from the data)
  migration-report.md       (every automatic change, and what still needs a person)

Usage:
  python3 scripts/migrate_legacy.py LEGACY_CSV FIAF_COUNTRIES_CSV
"""
import collections
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
AUTH = SHEETS / "authorities"
LIVE_OBJECTS = "https://raw.githubusercontent.com/upfifilmarchives/periodicals/main"

ISSUE_COLS = [
    "objectid", "identifier", "periodical_name", "volume", "issue_number", "month", "date",
    "source_heading", "title", "publisher", "pages", "contents", "language", "filename",
    "link", "link_external", "availability", "copies", "location", "source", "type", "format",
    "access_conditions", "rightsstatement", "indexing_history", "originalorder",
]
ARTICLE_COLS = [
    "objectid", "issue_id", "article_identifier", "source_heading", "pages", "title", "creator",
    "creator_last name", "creator_first name", "creator_combined", "2nd name",
    "nature1_heading", "nature2_heading", "abstract", "language", "biographical_heading",
    "corporate_name_heading", "film_description_heading", "TV_description_heading", "subject",
    "citation", "filename", "link", "link_external", "availability", "copies", "location",
    "source", "type", "format", "access_conditions", "rightsstatement", "indexing_history",
    "originalorder",
]

# ISO 3166 codes found in film headings -> FIAF P.I.P. codes (see Country_abbreviations.xls).
# Only codes actually present in the data are listed. MO (Macau) has no FIAF code: left for review.
ISO_TO_FIAF = {
    "AF": "AF", "AR": "AG", "AU": "AT", "BA": "BS", "BD": "BA", "BE": "BE", "BR": "BL",
    "CA": "CN", "CH": "SZ", "DK": "DK", "ES": "SP", "FI": "FI", "FR": "FR", "GB": "UK",
    "HK": "HK", "HU": "HU", "ID": "IO", "IE": "IE", "IL": "IS", "IN": "II", "IR": "IR",
    "IS": "IC", "IT": "IT", "JP": "JA", "KG": "KI", "KH": "CB", "KR": "KO", "KZ": "KA",
    "LK": "CE", "MK": "ME", "MN": "MP", "MY": "MY", "NO": "NO", "NP": "NP", "PH": "PH",
    "PK": "PK", "PS": "PA", "SE": "SW", "SG": "SI", "TH": "TH", "TJ": "TA", "TN": "TI",
    "TR": "TU", "TW": "TZ", "UK": "UK", "US": "US",
}

MONTHS = {
    "january": "Jan", "janvier": "Jan", "february": "Feb", "febuary": "Feb", "feb": "Feb",
    "march": "Mar", "mar": "Mar", "april": "Apr", "apr": "Apr", "may": "May", "mai": "May",
    "june": "June", "july": "July", "august": "Aug", "augutst": "Aug", "aug": "Aug",
    "september": "Sept", "septembre": "Sept", "sept": "Sept", "october": "Oct", "octobre": "Oct",
    "oct": "Oct", "november": "Nov", "nov": "Nov", "december": "Dec", "dec": "Dec",
    "spring": "Spring", "summer": "Summer", "autumn": "Autumn", "fall": "Fall", "winter": "Winter",
}

NATURE1 = [("A", "Article"), ("BE", "Book Extract(s)"), ("BR", "Book Review"), ("CO", "Correspondence"),
           ("CR", "Conference Report"), ("D", "Discussion"), ("DS", "Dossier"), ("DY", "Diary"),
           ("ED", "Editorial"), ("FR", "Festival Report"), ("I", "Interview"), ("L", "List"),
           ("O", "Obituary"), ("P", "Preview"), ("PH", "Photo Section"), ("PR", "Production Report"),
           ("R", "Review"), ("S", "Short Review"), ("SC", "Script"), ("SI", "Special Issue"),
           ("SP", "Speech"), ("Y", "Synopsis")]
NATURE2 = [("B", "Bibliography"), ("BF", "Bio-filmography"), ("C", "Credits"), ("DG", "Diagram(s)"),
           ("DI", "Discography"), ("F", "Filmography"), ("IL", "Illustration(s)"), ("P", "Posteriography"),
           ("ST", "Statistics"), ("T", "Teleography"), ("TH", "Theatrography"), ("V", "Videography")]

changes = collections.Counter()
review = collections.defaultdict(list)


def split_multi(value):
    return [p.strip() for p in re.split(r"\s*;\s*", value or "") if p.strip()]


def norm_month(value):
    v = value.strip()
    if not v:
        return v
    parts = re.split(r"\s*[/\-]\s*", v)
    out = []
    for p in parts:
        key = p.strip().rstrip(",").lower()
        if key not in MONTHS:
            review["month"].append(v)
            return v
        out.append(MONTHS[key])
    new = "-".join(out)
    if new != v:
        changes["month normalised"] += 1
    return new


def norm_pages(value):
    v = value.strip()
    new = re.sub(r"^pp?\.?\s+(?=\d)", lambda m: "pp. " if m.group(0).startswith("pp") else "p. ", v)
    if re.match(r"^p\. \d+\s*-\s*\d+", new):
        new = "pp. " + new[3:]
    new = re.sub(r"(\d)\s*-\s+(\d)", r"\1-\2", new)
    if new != v:
        changes["page field normalised"] += 1
    return new


def norm_nature2(value):
    parts = [p.strip() for p in re.split(r"[;,]", value) if p.strip()]
    new = "; ".join(parts)
    if new != value.strip():
        changes["Nature 2 separators normalised"] += 1
    return new


def norm_history(value):
    new = re.sub(r"\((Entry Created|Entry Checked|Created & Indexed|Created|Indexed):\s*", r"(\1; ", value)
    if new != value:
        changes["indexing history separator normalised"] += 1
    return new


def norm_film_heading(value, year_hint=""):
    out = []
    for f in split_multi(value):
        m = re.match(r"^(.*\()([^,()]+)(,.*)$", f)
        if m:
            codes = [c.strip() for c in re.split(r"[/|]", m.group(2))]
            yr = re.search(r"(\d{4})\)\s*$", f)
            new_codes = []
            for c in codes:
                if c == "CN":
                    new_codes.append("CC" if not yr or int(yr.group(1)) >= 1949 else "C")
                elif c == "DE":
                    y = int(yr.group(1)) if yr else 2000
                    new_codes.append("GG" if y >= 1990 else "GW" if y >= 1949 else "G")
                elif c == "VN":
                    y = int(yr.group(1)) if yr else 2000
                    new_codes.append("V" if y > 1976 or y < 1954 else "VN")
                elif c == "RU":
                    new_codes.append("RU")
                elif c in ISO_TO_FIAF:
                    new_codes.append(ISO_TO_FIAF[c])
                else:
                    new_codes.append(c)
                    review["film country code"].append(f)
            new = m.group(1) + "/".join(new_codes) + m.group(3)
            if new != f:
                changes["film heading country codes converted to FIAF"] += 1
            out.append(new)
        else:
            out.append(f)
    return "; ".join(out)


def write_csv(path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main(legacy_csv, countries_csv):
    rows = list(csv.DictReader(open(legacy_csv, encoding="utf-8-sig")))
    if "" in rows[0]:
        changes["unnamed spreadsheet column dropped (TRUE / #REF! values)"] = sum(1 for r in rows if r[""])
    issues, articles = [], []
    for r in rows:
        r = {k: (v or "") for k, v in r.items() if k}
        if r["filename"].startswith("/objects/"):
            r["filename"] = LIVE_OBJECTS + r["filename"]
            changes["image path pointed at the live site's copy"] += 1
        r["indexing_history"] = norm_history(r["indexing_history"])
        if r["record_level"] == "Issue Record":
            r["month"] = norm_month(r["month"])
            issues.append(r)
        else:
            r["issue_id"] = r["article_identifier"].rsplit(".", 1)[0]
            r["pages"] = norm_pages(r["pages"])
            r["nature2_heading"] = norm_nature2(r["nature2_heading"])
            r["film_description_heading"] = norm_film_heading(r["film_description_heading"])
            if not re.match(r"^UPFI-[A-Z]+-PER-\d+\.\d+$", r["article_identifier"]):
                review["article identifier"].append(f'{r["objectid"]}: {r["article_identifier"]}')
            if r["creator"].strip().lower() == "no byline":
                r["creator"] = ""  # FIAF: leave the author field empty when there is no author
                changes["'No byline' removed from author field"] += 1
            for a in split_multi(r["creator"]):
                if "," not in a:
                    review["author not 'Last, First'"].append(f'{r["objectid"]}: {a}')
            articles.append(r)

    # Periodicals tab: one row per title, publisher = most common on its issues.
    per = collections.OrderedDict()
    for i in issues:
        p = per.setdefault(i["periodical_name"], {"periodical_name": i["periodical_name"],
                                                  "periodical_type": i.get("periodical_type", ""),
                                                  "publishers": collections.Counter(), "issues": 0})
        p["issues"] += 1
        if i["publisher"]:
            p["publishers"][i["publisher"]] += 1
    per_rows = [{"periodical_name": k, "periodical_type": v["periodical_type"],
                 "publisher": v["publishers"].most_common(1)[0][0] if v["publishers"] else "",
                 "country": "", "language": "", "issues_indexed": v["issues"]}
                for k, v in sorted(per.items())]

    write_csv(SHEETS / "periodicals.csv", ["periodical_name", "periodical_type", "publisher", "country",
                                           "language", "issues_indexed"], per_rows)
    write_csv(SHEETS / "issues.csv", ISSUE_COLS, issues)
    write_csv(SHEETS / "articles.csv", ARTICLE_COLS, articles)

    # FIAF key lists.
    countries = []
    for line in csv.reader(open(countries_csv, encoding="utf-8", errors="replace")):
        if len(line) >= 2 and line[0].strip() and line[0] != "Abbreviation":
            countries.append({"code": line[0].strip(), "country": line[1].strip(),
                              "note": line[2].strip() if len(line) > 2 else ""})
    write_csv(AUTH / "countries.csv", ["code", "country", "note"], countries)
    write_csv(AUTH / "nature1.csv", ["code", "label"], [{"code": c, "label": l} for c, l in NATURE1])
    write_csv(AUTH / "nature2.csv", ["code", "label"], [{"code": c, "label": l} for c, l in NATURE2])

    # Heading authorities seeded from what indexers have used so far.
    for field, name in [("biographical_heading", "persons"), ("corporate_name_heading", "corporate_bodies"),
                        ("film_description_heading", "films"), ("TV_description_heading", "tv_titles"),
                        ("subject", "subjects")]:
        c = collections.Counter(h for a in articles for h in split_multi(a[field]))
        write_csv(AUTH / f"{name}.csv", ["heading", "use_for", "note", "times_used"],
                  [{"heading": h, "use_for": "", "note": "", "times_used": n} for h, n in sorted(c.items())])

    with open(ROOT / "migration-report.md", "w", encoding="utf-8") as fh:
        fh.write("# Migration report\n\n")
        fh.write(f"{len(per_rows)} periodicals, {len(issues)} issues, {len(articles)} articles.\n\n")
        fh.write("## Changed automatically\n\n")
        for k, v in changes.most_common():
            fh.write(f"- {k}: {v}\n")
        fh.write("\n## Needs a person to check\n\n")
        for k, items in review.items():
            uniq = sorted(set(items))
            fh.write(f"### {k} ({len(uniq)})\n\n")
            for it in uniq:
                fh.write(f"- {it}\n")
            fh.write("\n")
    print(f"periodicals={len(per_rows)} issues={len(issues)} articles={len(articles)}")
    for k, v in changes.most_common():
        print(f"  {k}: {v}")
    for k, items in review.items():
        print(f"  review {k}: {len(set(items))}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
