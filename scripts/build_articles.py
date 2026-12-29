"""Generate one page per article: articles/<objectid>.md (front matter only, drawn by _layouts/article.html).

Called by build_site_data.py after build_pages.build(). Each page carries everything it shows,
so the article record needs no JavaScript and no site-wide data file to display.
"""
import csv
import re
from pathlib import Path

import build_pages
import checking

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "articles"
NEIGHBOURS = 3  # articles shown either side of this one, from the same issue
FILM = re.compile(r"^(?P<title>.*?)\s*\((?P<inner>[^()]*)\)\s*$")
NATURE_WORD = {"R": "Review", "S": "Short review", "A": "Article", "I": "Interview"}


def load_countries():
    path = ROOT / "sheets" / "authorities" / "countries.csv"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return {r["code"].strip(): r["country"].strip() for r in csv.DictReader(fh) if r.get("code")}


def check_info(a):
    by, date, _ = checking.check_status(a)
    return {"by": by, "date": date, "date_display": checking.long_date(date)}


def page_range(pages):
    """'pp. 13-15 (3 p)' -> '13–15'; 'p. 12 (1 p)' -> '12'."""
    p = re.sub(r"\(.*?\)", "", pages or "")
    p = re.sub(r"(?i)\bpp?\.\s*", "", p).strip().rstrip(".,")
    return re.sub(r"\s*-\s*", "–", p)


def nature_label(code_heading):
    """'R Review' -> 'Review', 'BR Book Review' -> 'Book Review'."""
    parts = (code_heading or "").split(" ", 1)
    return parts[1] if len(parts) == 2 and parts[0].isupper() else code_heading or ""


def people(creator):
    """'Jones, Alan; Goldman, Lowell' -> [{'name': 'Jones, Alan', 'first_last': 'Alan Jones', 'last': 'Jones', 'initials': 'A.'}]"""
    out = []
    for c in build_pages.split_multi(creator):
        if "," in c:
            last, first = [x.strip() for x in c.split(",", 1)]
        else:
            last, first = c, ""
        initials = " ".join(f"{w[0]}." for w in re.split(r"[\s-]+", first) if w)
        out.append({"name": c, "first_last": f"{first} {last}".strip(), "last": last, "first": first, "initials": initials})
    return out


def join_names(names, last_sep=" and "):
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + last_sep + names[-1]


def stop(text):
    """End text with a full stop, unless it already ends in one or in a ? or ! (also inside </em>)."""
    return text if re.sub(r"</?em>", "", text).endswith((".", "?", "!")) else text + "."


def citations(a, issue, mag):
    """Chicago (notes), MLA and APA strings. Titles keep their <em> for film titles inside them."""
    title = (a.get("title") or "").strip().rstrip(".")
    ppl = people(a.get("creator"))
    vol, no = issue.get("volume", ""), issue.get("issue_number", "")
    month, year = issue.get("month", ""), issue.get("date", "")
    pr = page_range(a.get("pages"))
    when = " ".join(x for x in [month, year] if x)

    # Chicago 17 note
    who = join_names([p["first_last"] for p in ppl])
    c = (f"{who}, " if who else "") + f"“{title},” <em>{mag}</em>"
    if vol:
        c += f" {vol}"
    if no:
        c += f", no. {no}" if vol else f" no. {no}"
    if when:
        c += f" ({when})"
    c += (f": {pr}." if pr else ".")

    # MLA 9
    if ppl:
        first = f"{ppl[0]['last']}, {ppl[0]['first']}".strip(", ")
        who = first if len(ppl) == 1 else (f"{first}, and {ppl[1]['first_last']}" if len(ppl) == 2 else f"{first}, et al")
        m = f"{stop(who)} "
    else:
        m = ""
    m += f"“{stop(title)}” <em>{mag}</em>"
    bits = [f"vol. {vol}" if vol else "", f"no. {no}" if no else "", when, (f"pp. {pr}" if "–" in pr else f"p. {pr}") if pr else ""]
    m += ", " + ", ".join(b for b in bits if b) + "." if any(bits) else "."

    # APA 7
    names = [f"{p['last']}, {p['initials']}".strip(", ") for p in ppl]
    who = join_names(names, ", & ") if len(names) > 2 else " & ".join(names)
    apa_title = re.sub(r"</?em>", "", title)
    p = (f"{who} " if who else "") + f"({year or 'n.d.'}{', ' + month if month else ''}). {stop(apa_title)} <em>{mag}</em>"
    if vol:
        p += f", <em>{vol}</em>"
    if no:
        p += f"({no})"
    p += (f", {pr}." if pr else ".")
    return {"chicago": c, "mla": m, "apa": p}


def film_parts(heading, countries):
    """'VIOLENT CLASSROOM (JA, Akihisa Okamoto, 1976)' -> title, country names, director, year."""
    m = FILM.match(heading)
    if not m:
        return {"title": heading}
    bits = [b.strip() for b in m.group("inner").split(",")]
    out = {"title": m.group("title")}
    if bits and re.fullmatch(r"[A-Z]{2,3}(/[A-Z]{2,3})*", bits[0]):
        out["country"] = ", ".join(countries.get(c, c) for c in bits.pop(0).split("/"))
    if bits and re.fullmatch(r"\d{4}", bits[-1]):
        out["year"] = bits.pop()
    if bits:
        out["director"] = ", ".join(bits)
    return out


def build(periodicals, issues, articles, slugs):
    countries = load_countries()
    build_pages.reset(OUT_DIR)
    issue_by_id = {i["identifier"]: i for i in issues}
    by_issue = {}
    for a in articles:
        by_issue.setdefault(a["issue_id"], []).append(a)
    for lst in by_issue.values():
        lst.sort(key=lambda a: build_pages.first_int(a["article_identifier"].rsplit(".", 1)[-1]))

    count = 0
    for iid, arts in by_issue.items():
        issue = issue_by_id[iid]
        mag = issue["periodical_name"]
        slug = slugs.get(mag, build_pages.slugify(mag))
        label = build_pages.issue_label(issue)
        for pos, a in enumerate(arts):
            lo, hi = max(0, pos - NEIGHBOURS), min(len(arts), pos + NEIGHBOURS + 1)
            headings = {
                "films": [dict(film_parts(build_pages.display_heading(h), countries), heading=build_pages.display_heading(h))
                          for h in build_pages.split_multi(a.get("film_description_heading"))],
                "people": [build_pages.display_heading(h) for h in build_pages.split_multi(a.get("biographical_heading"))],
                "organisations": [build_pages.display_heading(h) for h in build_pages.split_multi(a.get("corporate_name_heading"))],
                "tv": [build_pages.display_heading(h) for h in build_pages.split_multi(a.get("TV_description_heading"))],
                "subjects": [build_pages.display_heading(h) for h in build_pages.split_multi(a.get("subject"))],
            }
            lcsh = [build_pages.lcsh_display(h) for h in build_pages.split_multi(a.get("lcsh_subject"))]
            if lcsh:  # only when present, so older pages stay unchanged
                headings["lcsh"] = lcsh
            page = {
                "layout": "article",
                "title": build_pages.strip_tags(a["title"]) or a["article_identifier"],
                "title_html": a["title"],
                "permalink": f"/articles/{a['objectid']}.html",
                "objectid": a["objectid"],
                "article_identifier": a["article_identifier"],
                "nature": nature_label(a.get("nature1_heading")),
                "nature_code": a.get("nature1_heading", ""),
                "nature2": [nature_label(n) for n in build_pages.split_multi(a.get("nature2_heading"))],
                "nature2_raw": build_pages.split_multi(a.get("nature2_heading")),
                "authors": people(a.get("creator")),
                "pages": a.get("pages", ""),
                "page_range": page_range(a.get("pages")),
                "abstract": a.get("abstract", ""),
                "language": a.get("language", ""),
                "headings": headings,
                "image": a.get("filename", ""),
                "magazine": mag,
                "magazine_slug": slug,
                "issue_id": iid,
                "issue_label": label,
                "issue_cover": issue.get("filename", ""),
                "issue_publisher": issue.get("publisher") or periodicals.get(mag, {}).get("publisher", ""),
                "issue_year": issue.get("date", ""),
                "link_external": a.get("link_external") or issue.get("link_external", ""),
                "position": pos + 1,
                "issue_total": len(arts),
                "nearby": [{"id": b["objectid"], "title": b["title"], "pages": b.get("pages", ""),
                            "here": b is a} for b in arts[lo:hi]],
                "prev": {"id": arts[pos - 1]["objectid"], "title": arts[pos - 1]["title"]} if pos > 0 else None,
                "next": {"id": arts[pos + 1]["objectid"], "title": arts[pos + 1]["title"]} if pos + 1 < len(arts) else None,
                "citations": citations(a, issue, mag),
                "location": a.get("location") or issue.get("location", ""),
                "access_conditions": a.get("access_conditions") or issue.get("access_conditions", ""),
                "rightsstatement": a.get("rightsstatement") or issue.get("rightsstatement", ""),
                "source": a.get("source") or issue.get("source", ""),
                "indexing_history": a.get("indexing_history", ""),
                "history": checking.history_entries(a.get("indexing_history"),
                                                   any((a.get(f) or "").strip() for f in build_pages.HEADING_FIELDS)),
                "checked": check_info(a),
            }
            (OUT_DIR / f"{a['objectid']}.md").write_text(build_pages.front_matter(page), encoding="utf-8")
            count += 1
    print(f"wrote {count} article pages")
