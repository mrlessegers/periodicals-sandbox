"""Build the site's metadata CSV from the sheet tabs.

Reads sheets/periodicals.csv, sheets/issues.csv and sheets/articles.csv (the tabs indexers
edit, exported from Google Sheets) and writes _data/upfifilmperiodical-index.csv, the single
file CollectionBuilder reads. Issue-level facts (periodical, publisher, year, volume, number,
month) are copied onto each article so articles can be browsed and filtered by them.

Usage:  python3 scripts/build_site_data.py
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pages  # noqa: E402
import build_browse  # noqa: E402
import build_heading_index
import build_articles  # noqa: E402
import build_clippings  # noqa: E402
import checking  # noqa: E402
from make_web_images import web_image  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
OUT = ROOT / "_data" / "upfifilmperiodical-index.csv"

SITE_COLS = [
    "objectid", "originalorder", "filename", "youtubeid", "vimeoid", "identifier", "record_level",
    "source", "periodical_name", "periodical_type", "volume", "month", "issue_number", "date",
    "contents", "article_identifier", "source_heading", "title", "creator", "creator_last name",
    "creator_first name", "creator_combined", "2nd name", "publisher", "pages", "nature1_heading",
    "nature2_heading", "abstract", "language", "biographical_heading", "corporate_name_heading",
    "film_description_heading", "TV_description_heading", "subject", "lcsh_subject", "indexing_history",
    "checked_by", "date_checked", "link",
    "type", "format", "availability", "copies", "link_external", "access_conditions",
    "rightsstatement", "location", "citation", "issue_page", "magazine_page",
]
INHERITED = ["periodical_name", "periodical_type", "publisher", "volume", "issue_number", "month", "date"]


def read(name):
    with open(SHEETS / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    periodicals = {p["periodical_name"]: p for p in read("periodicals.csv")}
    issues = read("issues.csv")
    articles = read("articles.csv")
    # use the small WebP copies in objects/web/ instead of the full scans in the live repository
    for r in issues + articles:
        r["filename"] = web_image(r.get("filename", ""))
    by_id = {}
    for i in issues:
        p = periodicals.get(i["periodical_name"], {})
        i["record_level"] = "Issue Record"
        i["periodical_type"] = p.get("periodical_type", "")
        i["publisher"] = i.get("publisher") or p.get("publisher", "")
        by_id[i["identifier"]] = i

    out = []
    for i in issues:
        out.append(i)
        kids = [a for a in articles if a["issue_id"] == i["identifier"]]
        for a in kids:
            a["record_level"] = "Article Record"
            for f in INHERITED:
                if not a.get(f):
                    a[f] = i.get(f, "")
            out.append(a)
    orphans = [a for a in articles if a["issue_id"] not in by_id]
    if orphans:
        raise SystemExit(f"{len(orphans)} articles point at an issue that does not exist, e.g. {orphans[0]['objectid']}")

    slugs = build_pages.build(periodicals, issues, articles)
    for r in out:
        iid = r["identifier"] if r["record_level"] == "Issue Record" else r["issue_id"]
        r["issue_page"] = f"issues/{iid}.html"
        r["magazine_page"] = f"magazines/{slugs.get(r['periodical_name'], build_pages.slugify(r['periodical_name']))}.html"

    build_articles.build(periodicals, issues, articles, slugs)
    clippings = build_clippings.build()  # UPFI Newsclippings: only checked records are published
    build_browse.build(out, slugs, clippings)
    build_heading_index.build(articles)

    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=SITE_COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    write_stats(issues, articles)
    print(f"wrote {len(out)} records ({len(issues)} issues, {len(articles)} articles) to {OUT.relative_to(ROOT)}")


def write_stats(issues, articles):
    """Figures for the About page: _data/index-stats.json."""
    import json
    import re
    years = [int(m.group()) for i in issues for m in [re.search(r"\d{4}", i.get("date") or "")] if m]
    headed = [a for a in articles if any(a.get(f) for f in (
        "subject", "lcsh_subject", "biographical_heading", "corporate_name_heading", "film_description_heading", "TV_description_heading"))]
    ai_drafted = [a for a in articles if "from UPFI scan" in (a.get("indexing_history") or "")]
    stats = {
        "magazines": len({i["periodical_name"] for i in issues}),
        "issues": len(issues),
        "articles": len(articles),
        "articles_with_headings": len(headed),
        "articles_with_abstracts": sum(1 for a in articles if a.get("abstract")),
        "articles_checked": sum(1 for a in articles if checking.check_status(a)[0]),
        # Records drafted by an AI model from page scans carry "Created from UPFI scan" in their history.
        "articles_ai_drafted": len(ai_drafted),
        "articles_ai_drafted_checked": sum(1 for a in ai_drafted if checking.check_status(a)[0]),
        "issues_with_covers": sum(1 for i in issues if i.get("filename")),
        "year_from": min(years) if years else None,
        "year_to": max(years) if years else None,
    }
    for k in ("magazines", "issues", "articles", "articles_with_headings", "articles_with_abstracts", "articles_checked",
              "articles_ai_drafted", "articles_ai_drafted_checked"):
        stats[k + "_fmt"] = f"{stats[k]:,}"
    (ROOT / "_data" / "index-stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
