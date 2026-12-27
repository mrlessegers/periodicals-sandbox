"""Generate the UPFI Newsclippings pages and figures from sheets/clippings/*.csv.

Called by build_site_data.py. Writes:

    clippings/index.md              the collection's home page (layout clippings-home)
    clippings/vf/<VF number>.md     one page per Vertical File folder (layout vertical-file)
    clippings/papers/<slug>.md      one page per newspaper (layout newspaper)
    clippings/c/<clipping ID>.md    one page per clipping (layout clipping)
    _data/clippings-stats.json      figures for the About page and the clippings home

Only CHECKED clippings without errors are published: unchecked records stay off the site
(clippings_rules.py has the rules). The public pages show the watermarked thumbnail only
(objects/web/clippings/), never the full scan.

Set CLIPPINGS_PREVIEW=1 to include unchecked records, marked "Not yet checked", for a local
preview. The sync Action never sets it.
"""
import json
import os
import re
from pathlib import Path

import build_pages
import checking
import clippings_rules as rules
from build_articles import film_parts, load_countries, people, join_names
from make_web_images import site_base

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "clippings"
STATS = ROOT / "_data" / "clippings-stats.json"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def long_date(iso):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", iso or "")
    if not m:
        return ""
    return f"{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}"


def us_date(iso):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", iso or "")
    return f"{MONTHS[int(m.group(2)) - 1]} {int(m.group(3))}, {m.group(1)}" if m else ""


def supplied_date(c):
    """'[1982]' from a date note such as '[1982] from pencil note on mount', else ''."""
    m = re.match(r"^\s*(\[[^\]]+\])", c.get("date_note") or "")
    return m.group(1) if m else ""


def date_display(c):
    return long_date(c.get("date")) or supplied_date(c) or "Date unknown"


def year_of(c):
    m = re.search(r"\d{4}", (c.get("date") or "") or (c.get("date_note") or ""))
    return m.group() if m else ""


def label(code_label):
    parts = (code_label or "").split(" ", 1)
    return parts[1] if len(parts) == 2 and parts[0].isupper() else code_label or ""


def citation(c):
    """Chicago note style for a newspaper item."""
    head = (c.get("headline") or "").strip().rstrip(".")
    ppl = [p for p in people(c.get("creator")) if p["name"].lower() != "unsigned"]
    who = join_names([p["first_last"] for p in ppl])
    paper = c.get("newspaper", "")
    out = (f"{who}, " if who else "") + f"“{head},” "
    if paper and paper != rules.NOT_IDENTIFIED:
        out += f"<em>{paper}</em>, "
    out += us_date(c.get("date")) or supplied_date(c) or "n.d."
    if c.get("section"):
        out += f", {c['section']}"
    pages = (c.get("pages") or "").strip()
    if pages and pages != "[n.p.]":
        out += f", {pages}"
    out += f". UPFI Newsclippings, {c['vf_number']}, sheet {c.get('sheet') or ''}."
    return out


def headings(c, countries):
    h = {
        "films": [dict(film_parts(build_pages.display_heading(x), countries), heading=build_pages.display_heading(x))
                  for x in build_pages.split_multi(c.get("film_description_heading"))],
        "people": [build_pages.display_heading(x) for x in build_pages.split_multi(c.get("biographical_heading"))],
        "organisations": [build_pages.display_heading(x) for x in build_pages.split_multi(c.get("corporate_name_heading"))],
        "subjects": [build_pages.display_heading(x) for x in build_pages.split_multi(c.get("subject"))],
        "lcsh": [build_pages.lcsh_display(x) for x in build_pages.split_multi(c.get("lcsh_subject"))],
    }
    return h


def write(path, page):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_pages.front_matter(page), encoding="utf-8")


def build():
    """Write the pages and figures; return the published clipping rows (for Browse and Search)."""
    preview = os.environ.get("CLIPPINGS_PREVIEW") == "1"
    folders, papers, types, clippings = rules.load()
    countries = load_countries()
    base = site_base()
    build_pages.reset(OUT)

    published, problems = [], 0
    for c in clippings:
        errs, _ = rules.problems(c, folders, papers, types)
        c["_checked"] = checking.check_status(c)
        if errs:
            problems += 1
            continue
        if c["_checked"][0] or preview:
            published.append(c)
    published.sort(key=lambda c: (c["vf_number"], c["clipping_id"]))

    paper_slug = {p: build_pages.slugify(p) for p in papers}
    by_folder, by_paper = {}, {}
    for c in published:
        by_folder.setdefault(c["vf_number"], []).append(c)
        by_paper.setdefault(c["newspaper"], []).append(c)

    def thumb(c):
        return f"{base}/objects/web/clippings/{rules.sheet_id(c)}.webp" if rules.thumb_path(c).exists() else ""

    def summary(c):
        return {"id": c["clipping_id"], "headline": c["headline"], "paper": c["newspaper"],
                "paper_slug": paper_slug.get(c["newspaper"], ""), "date": date_display(c),
                "sort": c.get("date") or year_of(c), "pages": c.get("pages", ""), "type": label(c.get("clipping_type")),
                "thumb": thumb(c), "vf": c["vf_number"], "checked": bool(c["_checked"][0])}

    # one page per clipping
    for c in published:
        sibs = by_folder[c["vf_number"]]
        pos = sibs.index(c)
        by, date, _ = c["_checked"]
        folder = folders[c["vf_number"]]
        write(OUT / "c" / f"{c['clipping_id']}.md", {
            "layout": "clipping",
            "title": c["headline"],
            "permalink": f"/clippings/c/{c['clipping_id']}.html",
            "clipping_id": c["clipping_id"],
            "headline": c["headline"],
            "headline_english": c.get("headline_english", ""),
            "authors": [p for p in people(c.get("creator")) if p["name"].lower() != "unsigned"],
            "unsigned": (c.get("creator") or "").strip().lower() == "unsigned",
            "column_name": c.get("column_name", ""),
            "newspaper": c["newspaper"],
            "newspaper_slug": paper_slug.get(c["newspaper"], ""),
            "identified": c["newspaper"] != rules.NOT_IDENTIFIED,
            "date": c.get("date", ""),
            "date_display": date_display(c),
            "date_note": c.get("date_note", ""),
            "edition": c.get("edition", ""),
            "section": c.get("section", ""),
            "pages": c.get("pages", ""),
            "type": label(c.get("clipping_type")),
            "type_code": c.get("clipping_type", ""),
            "language": rules.LANGUAGES.get((c.get("language") or "").strip(), c.get("language", "")),
            "abstract": c.get("abstract", ""),
            "headings": headings(c, countries),
            "thumb": thumb(c),
            "vf": c["vf_number"],
            "vf_title": folder.get("folder_title", ""),
            "sheet": c.get("sheet", ""),
            "condition": c.get("condition", ""),
            "access_conditions": c.get("access_conditions", ""),
            "citation": citation(c),
            "history": checking.history_entries(c.get("indexing_history")),
            "checked": {"by": by, "date": date, "date_display": checking.long_date(date)},
            "preview": not by,
            "prev": summary(sibs[pos - 1]) if pos > 0 else None,
            "next": summary(sibs[pos + 1]) if pos + 1 < len(sibs) else None,
        })

    # one page per folder (only folders with something published)
    for vf, items in by_folder.items():
        f = folders[vf]
        films = [dict(film_parts(build_pages.display_heading(x), countries), heading=build_pages.display_heading(x))
                 for x in build_pages.split_multi(f.get("film_description_heading"))]
        write(OUT / "vf" / f"{vf}.md", {
            "layout": "vertical-file", "title": f"{vf}: {f.get('folder_title', '')}", "permalink": f"/clippings/vf/{vf}.html",
            "vf": vf, "folder_title": f.get("folder_title", ""), "films": films, "sheets": f.get("sheets", ""),
            "note": f.get("note", ""), "clippings": [summary(c) for c in items],
        })

    # one page per newspaper
    for paper, items in by_paper.items():
        p = papers[paper]
        items = sorted(items, key=lambda c: (c.get("date") or year_of(c) or "9999", c["clipping_id"]))
        years = sorted({year_of(c) for c in items if year_of(c)})
        write(OUT / "papers" / f"{paper_slug[paper]}.md", {
            "layout": "newspaper", "title": paper, "permalink": f"/clippings/papers/{paper_slug[paper]}.html",
            "newspaper": paper, "use_for": p.get("use_for", ""), "language": p.get("language", ""), "kind": p.get("kind", ""),
            "place": p.get("place", ""), "years_published": p.get("years", ""), "note": p.get("note", ""),
            "years": years, "clippings": [summary(c) for c in items],
        })

    # home page
    paper_cards = sorted(({"title": t, "slug": paper_slug[t], "count": len(v),
                           "years": f"{min(year_of(c) for c in v)}–{max(year_of(c) for c in v)}" if any(year_of(c) for c in v) else "",
                           "meta": " · ".join(x for x in (papers[t].get("language", ""), papers[t].get("kind", ""), papers[t].get("place", "")) if x)}
                          for t, v in by_paper.items()), key=lambda x: (x["title"] == rules.NOT_IDENTIFIED, -x["count"], x["title"]))
    folder_cards = [{"vf": vf, "title": folders[vf].get("folder_title", ""), "count": len(v),
                     "thumb": next((thumb(c) for c in v if thumb(c)), "")} for vf, v in sorted(by_folder.items())]
    write(OUT / "index.md", {
        "layout": "clippings-home", "title": "UPFI Newsclippings", "permalink": "/clippings/",
        "papers": paper_cards, "folders": folder_cards,
        "recent": [summary(c) for c in sorted(published, key=lambda c: c.get("date") or year_of(c))[:8]],
        "preview": preview,
    })
    write_stats(clippings, published, folders, papers, types)
    print(f"wrote {len(published)} clipping pages ({len(by_folder)} folders, {len(by_paper)} newspapers); "
          f"{len(clippings) - len(published)} not published ({problems} with errors)"
          + (" [PREVIEW: unchecked records included]" if preview else ""))
    return published


def write_stats(clippings, published, folders, papers, types):
    years = [int(y) for c in clippings for y in [year_of(c)] if y]
    headed = [c for c in clippings if any((c.get(f) or "").strip() for f in rules.HEADING_FIELDS)]
    checked = [c for c in clippings if checking.check_status(c)[0]]
    stats = {
        "folders": len({c["vf_number"] for c in clippings if c.get("vf_number")}),
        "newspapers": len({c["newspaper"] for c in clippings if c.get("newspaper") and c["newspaper"] != rules.NOT_IDENTIFIED}),
        "clippings": len(clippings),
        "clippings_with_headings": len(headed),
        "clippings_checked": len(checked),
        "clippings_published": sum(1 for c in published if c["_checked"][0]),
        "year_from": min(years) if years else None,
        "year_to": max(years) if years else None,
    }
    for k in ("folders", "newspapers", "clippings", "clippings_with_headings", "clippings_checked", "clippings_published"):
        stats[k + "_fmt"] = f"{stats[k]:,}"
    STATS.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
