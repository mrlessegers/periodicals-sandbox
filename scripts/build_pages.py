"""Generate a page for every magazine and every issue, plus per-magazine search data.

Called by build_site_data.py after it writes the site CSV. Writes:
  magazines/index.md            all magazines, A-Z
  magazines/<slug>.md           one magazine: its issues grouped by year, search across its articles
  issues/<identifier>.md        one issue: its details and articles, search within the issue
  assets/data/magazines/<slug>.json   article data the magazine search loads
The pages only hold front matter; the layouts in _layouts/ (magazines, magazine, issue) draw them.
"""
import collections
import csv
import json
import re
import shutil
from pathlib import Path

import checking
import periodical_collections as pc

ROOT = Path(__file__).resolve().parent.parent
MAG_DIR = ROOT / "magazines"
ISSUE_DIR = ROOT / "issues"
JSON_DIR = ROOT / "assets" / "data" / "magazines"
HEADING_FIELDS = ["subject", "lcsh_subject", "biographical_heading", "corporate_name_heading",
                  "film_description_heading", "TV_description_heading"]
AUTHORITY_FILES = ["persons", "corporate_bodies", "films", "tv_titles", "subjects"]


def split_multi(value):
    return [p.strip() for p in re.split(r"\s*;\s*", value or "") if p.strip()]


def load_use_for():
    """heading -> non-preferred forms listed on the authority tabs, so searches find either form."""
    out = {}
    for name in AUTHORITY_FILES:
        path = ROOT / "sheets" / "authorities" / f"{name}.csv"
        if not path.exists():
            continue
        with open(path, encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                forms = split_multi(row.get("use_for", ""))
                if forms:
                    out[row["heading"]] = forms
    return out


def display_heading(h):
    return re.sub(r"\s*\((F|T) (Film|TV)[^)]*\)\s*$", "", h)


def lcsh_display(h):
    """'Motion pictures--Philippines--History' -> 'Motion pictures -- Philippines -- History'"""
    return " -- ".join(p.strip() for p in (h or "").split("--") if p.strip())


def article_terms(a, use_for):
    """(headings to show, extra search text) for one article."""
    shown, extra = [], []
    for f in HEADING_FIELDS:
        for h in split_multi(a.get(f)):
            shown.append(lcsh_display(h) if f == "lcsh_subject" else display_heading(h))
            extra.extend(use_for.get(h, []))
    return shown, extra


SMALL_WORDS = {"a", "an", "and", "as", "at", "by", "de", "for", "from", "in", "of", "on", "or", "the", "to", "vs.", "vs", "with"}
FILM_HEADING = re.compile(r"^(?P<title>.*?)\s*\((?P<inner>[^()]*)\)\s*$")


def smart_title(text):
    """'GODZILLA VS. MECHAGODZILLA II' -> 'Godzilla vs. Mechagodzilla II' (display only; links keep the heading)."""
    out = []
    for n, w in enumerate(text.split()):
        lw = w.lower()
        if re.fullmatch(r"[IVXLC]+[.,:]?", w) and len(w.strip(".,:")) > 1 or re.fullmatch(r"\d+\S*", w):
            out.append(w)
        elif n and lw in SMALL_WORDS:
            out.append(lw)
        else:
            out.append("-".join(re.sub(r"^(\W*)(\w)", lambda m: m.group(1) + m.group(2).upper(), p.lower(), count=1) for p in w.split("-")))
    return " ".join(out)


def film_label(heading):
    """'THE SWORDSMAN (HK, Tsui Hark, 1990)' -> ('The Swordsman', '1990', 'HK, Tsui Hark, 1990')."""
    m = FILM_HEADING.match(heading)
    if not m:
        return smart_title(heading), "", ""
    year = re.findall(r"\d{4}(?:-\d{4})?", m.group("inner"))
    return smart_title(m.group("title")), (year[-1] if year else ""), m.group("inner")


def grouped_headings(a):
    """Headings by category for display: films, people & organisations, TV, subjects, LC subjects.
    Each entry is [label shown, heading value used for the Browse link, tooltip]."""
    g = {"f": [], "p": [], "t": [], "s": [], "l": []}
    for h in split_multi(a.get("film_description_heading")):
        d = display_heading(h)
        title, year, inner = film_label(d)
        g["f"].append([f"{title} ({year})" if year else title, d, inner])
    for field, kind in (("biographical_heading", "per"), ("corporate_name_heading", "org")):
        for h in split_multi(a.get(field)):
            d = display_heading(h)
            g["p"].append([smart_title(d), d, kind])
    for h in split_multi(a.get("TV_description_heading")):
        d = display_heading(h)
        g["t"].append([smart_title(d), d, ""])
    for h in split_multi(a.get("subject")):
        d = display_heading(h)
        g["s"].append([d, d, ""])
    for h in split_multi(a.get("lcsh_subject")):
        d = lcsh_display(h)
        g["l"].append([d, d, ""])
    return {k: v for k, v in g.items() if v}


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "untitled"


def strip_tags(text):
    return re.sub(r"<[^>]+>", "", text or "").strip()


def first_int(text):
    m = re.search(r"\d+", text or "")
    return int(m.group()) if m else 0


def issue_label(i):
    parts = []
    if i.get("volume"):
        parts.append(f"Vol. {i['volume']}")
    if i.get("issue_number"):
        parts.append(f"no. {i['issue_number']}")
    when = " ".join(p for p in [i.get("month", ""), i.get("date", "")] if p)
    label = ", ".join(parts)
    if when:
        label = f"{label} ({when})" if label else when
    return label or i.get("source_heading") or i["identifier"]


def front_matter(data):
    # JSON is valid YAML, so every value is written as JSON to keep quoting safe.
    lines = ["---"] + [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in data.items()] + ["---", ""]
    return "\n".join(lines)


def reset(path):
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)


def build(periodicals, issues, articles):
    use_for = load_use_for()
    reset(MAG_DIR)
    reset(ISSUE_DIR)
    reset(JSON_DIR)
    slugs = {}
    for name in periodicals:
        base = slug = slugify(name)
        n = 2
        while slug in slugs.values():
            slug = f"{base}-{n}"
            n += 1
        slugs[name] = slug

    by_issue = collections.defaultdict(list)
    for a in articles:
        by_issue[a["issue_id"]].append(a)
    for lst in by_issue.values():
        lst.sort(key=lambda a: first_int(a["article_identifier"].rsplit(".", 1)[-1]))

    by_mag = collections.defaultdict(list)
    for i in issues:
        by_mag[i["periodical_name"]].append(i)

    index_rows = []
    for name, iss in sorted(by_mag.items(), key=lambda kv: kv[0].lower()):
        slug = slugs.get(name) or slugify(name)
        iss.sort(key=lambda i: (first_int(i.get("date")), first_int(i.get("volume")),
                                first_int(i.get("issue_number")), i["identifier"]))
        years = collections.OrderedDict()
        search = []
        for pos, i in enumerate(iss):
            arts = by_issue.get(i["identifier"], [])
            label = issue_label(i)
            held = pc.holdings(i)
            years.setdefault(i.get("date") or "Undated", []).append(
                {"id": i["identifier"], "label": label, "articles": len(arts),
                 "cover": i.get("filename", ""),
                 "colls": [{"key": h["key"], "short": h["short"]} for h in held]})
            prev_i = iss[pos - 1] if pos > 0 else None
            next_i = iss[pos + 1] if pos + 1 < len(iss) else None
            page = {
                "layout": "issue",
                "title": i.get("source_heading") or label,
                "permalink": f"/issues/{i['identifier']}.html",
                "issue_id": i["identifier"],
                "objectid": i["objectid"],
                "magazine": name,
                "magazine_slug": slug,
                "label": label,
                "volume": i.get("volume", ""),
                "issue_number": i.get("issue_number", ""),
                "month": i.get("month", ""),
                "year": i.get("date", ""),
                "publisher": i.get("publisher") or periodicals[name].get("publisher", ""),
                "pages": i.get("pages", ""),
                "cover": i.get("filename", ""),
                "link_external": i.get("link_external", ""),
                "availability": i.get("availability", ""),
                "location": i.get("location", ""),
                "holdings": held,
                "access_conditions": i.get("access_conditions", ""),
                "indexing_history": i.get("indexing_history", ""),
                "checking": checking.issue_status(arts),
                "history": checking.history_entries(i.get("indexing_history")),
                "prev": {"id": prev_i["identifier"], "label": issue_label(prev_i)} if prev_i else None,
                "next": {"id": next_i["identifier"], "label": issue_label(next_i)} if next_i else None,
                "articles": [dict(headings=grouped_headings(a), find=" ".join(article_terms(a, use_for)[1]).strip(),
                                  id=a["objectid"], title=a["title"], creator=a.get("creator", ""),
                                  pages=a.get("pages", ""), nature=a.get("nature1_heading", ""),
                                  abstract=strip_tags(a.get("abstract", "")))
                             for a in arts],
            }
            (ISSUE_DIR / f"{i['identifier']}.md").write_text(front_matter(page), encoding="utf-8")
            for a in arts:
                shown, extra = article_terms(a, use_for)
                search.append({
                    "id": a["objectid"], "t": strip_tags(a["title"]), "a": a.get("creator", ""),
                    "p": a.get("pages", ""), "n": a.get("nature1_heading", ""),
                    "i": i["identifier"], "l": label,
                    "h": shown, "g": grouped_headings(a), "x": " ".join(extra),
                    "ab": strip_tags(a.get("abstract", "")),
                })
        yrs = sorted({int(y) for k in years for y in re.findall(r"\d{4}", k)})
        span = "" if not yrs else str(yrs[0]) if yrs[0] == yrs[-1] else f"{yrs[0]}–{yrs[-1]}"
        n_articles = sum(len(by_issue.get(i["identifier"], [])) for i in iss)
        coll_count = collections.OrderedDict()
        for i in iss:
            for h in pc.holdings(i):
                c = coll_count.setdefault(h["source"], {"key": h["key"], "label": h["label"], "short": h["short"], "issues": 0})
                c["issues"] += 1
        page = {
            "layout": "magazine",
            "title": name,
            "permalink": f"/magazines/{slug}.html",
            "slug": slug,
            "publisher": periodicals.get(name, {}).get("publisher", ""),
            "periodical_type": periodicals.get(name, {}).get("periodical_type", ""),
            "issue_count": len(iss),
            "article_count": n_articles,
            "span": span,
            "years": [{"year": y, "issues": v} for y, v in years.items()],
            "collections": list(coll_count.values()),
        }
        (MAG_DIR / f"{slug}.md").write_text(front_matter(page), encoding="utf-8")
        (JSON_DIR / f"{slug}.json").write_text(json.dumps(search, ensure_ascii=False, separators=(",", ":")),
                                               encoding="utf-8")
        index_rows.append({"name": name, "slug": slug, "issues": len(iss), "articles": n_articles,
                           "span": span, "publisher": page["publisher"],
                           "covers": [i["filename"] for i in iss if i.get("filename")]})

    (MAG_DIR / "index.md").write_text(front_matter({
        "layout": "magazines", "title": "Magazines", "permalink": "/magazines/", "magazines": index_rows,
    }), encoding="utf-8")
    print(f"wrote {len(index_rows)} magazine pages and {len(issues)} issue pages")
    return slugs
