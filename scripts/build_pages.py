"""Generate a page for every magazine and every issue, plus per-magazine search data.

Called by build_site_data.py after it writes the site CSV. Writes:
  magazines/index.md            all magazines, A-Z
  magazines/<slug>.md           one magazine: its issues grouped by year, search across its articles
  issues/<identifier>.md        one issue: its details and articles, search within the issue
  assets/data/magazines/<slug>.json   article data the magazine search loads
The pages only hold front matter; the layouts in _layouts/ (magazines, magazine, issue) draw them.
"""
import collections
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAG_DIR = ROOT / "magazines"
ISSUE_DIR = ROOT / "issues"
JSON_DIR = ROOT / "assets" / "data" / "magazines"
HEADING_FIELDS = ["subject", "biographical_heading", "corporate_name_heading",
                  "film_description_heading", "TV_description_heading"]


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
            years.setdefault(i.get("date") or "Undated", []).append(
                {"id": i["identifier"], "label": label, "articles": len(arts),
                 "cover": i.get("filename", "")})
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
                "prev": {"id": prev_i["identifier"], "label": issue_label(prev_i)} if prev_i else None,
                "next": {"id": next_i["identifier"], "label": issue_label(next_i)} if next_i else None,
                "articles": [{"id": a["objectid"], "title": a["title"], "creator": a.get("creator", ""),
                              "pages": a.get("pages", ""), "nature": a.get("nature1_heading", "")}
                             for a in arts],
            }
            (ISSUE_DIR / f"{i['identifier']}.md").write_text(front_matter(page), encoding="utf-8")
            for a in arts:
                search.append({
                    "id": a["objectid"], "t": strip_tags(a["title"]), "a": a.get("creator", ""),
                    "p": a.get("pages", ""), "n": a.get("nature1_heading", ""),
                    "i": i["identifier"], "l": label,
                    "h": "; ".join(a[f] for f in HEADING_FIELDS if a.get(f)),
                    "ab": strip_tags(a.get("abstract", "")),
                })
        yrs = sorted({int(y) for k in years for y in re.findall(r"\d{4}", k)})
        span = "" if not yrs else str(yrs[0]) if yrs[0] == yrs[-1] else f"{yrs[0]}–{yrs[-1]}"
        n_articles = sum(len(by_issue.get(i["identifier"], [])) for i in iss)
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
        }
        (MAG_DIR / f"{slug}.md").write_text(front_matter(page), encoding="utf-8")
        (JSON_DIR / f"{slug}.json").write_text(json.dumps(search, ensure_ascii=False, separators=(",", ":")),
                                               encoding="utf-8")
        index_rows.append({"name": name, "slug": slug, "issues": len(iss), "articles": n_articles,
                           "span": span, "publisher": page["publisher"]})

    (MAG_DIR / "index.md").write_text(front_matter({
        "layout": "magazines", "title": "Magazines", "permalink": "/magazines/", "magazines": index_rows,
    }), encoding="utf-8")
    print(f"wrote {len(index_rows)} magazine pages and {len(issues)} issue pages")
    return slugs
