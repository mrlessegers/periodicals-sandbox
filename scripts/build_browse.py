"""Write assets/data/browse.json, the data the Browse page filters.

Called by build_site_data.py with the site rows (issues and their articles, in order), and
the published UPFI Newsclippings records (record level "Clipping", see build_clippings.py).
Every repeated value (magazine, author, heading, ...) is stored once in a facet list and
items point at it by number, which keeps the file small enough to load in one go.
"""
import csv
import json
import re
from pathlib import Path

import build_pages

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "data" / "browse.json"
ABSTRACT_CHARS = 400
from make_web_images import web_prefix  # noqa: E402

IMG_PREFIX = web_prefix()  # the small WebP copies in objects/web/ (see make_web_images.py)
IMG_SUFFIX = ".webp"


def short_img(url):
    """image URLs share one prefix and suffix; store them once (the page adds them back)."""
    if url.startswith(IMG_PREFIX) and url.endswith(IMG_SUFFIX):
        return url[len(IMG_PREFIX):-len(IMG_SUFFIX)]
    return url

# key in browse.json -> (label shown in the sidebar, source field)
FACETS = {
    "lvl": ("Record level", None),
    "mag": ("Magazine or newspaper", "periodical_name"),
    "iss": ("Issue", None),
    "yr": ("Year", "date"),
    "au": ("Author", "creator"),
    "n1": ("Article type", "nature1_heading"),
    "n2": ("Article contents", "nature2_heading"),
    "per": ("Person", "biographical_heading"),
    "org": ("Corporate body", "corporate_name_heading"),
    "film": ("Film", "film_description_heading"),
    "tv": ("TV title", "TV_description_heading"),
    "sub": ("Subject", "subject"),
    "lcsh": ("LC subject", "lcsh_subject"),
    "cty": ("Film country", None),
    "lang": ("Language", "language"),
}
FILM_COUNTRY = re.compile(r"\(([A-Z]{2,3})(?:/[A-Z]{2,3})*,")


def load_countries():
    path = ROOT / "sheets" / "authorities" / "countries.csv"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return {r["code"].strip(): r["country"].strip() for r in csv.DictReader(fh) if r.get("code")}


def film_countries(r, countries):
    codes = []
    for film in build_pages.split_multi(r.get("film_description_heading")):
        m = FILM_COUNTRY.search(film)
        if m:
            codes += re.findall(r"[A-Z]{2,3}", film[m.start():m.end()])
    return sorted({countries.get(c, c) for c in codes})


def facet_entry(key, label, vals):
    """Facet values, plus display labels for headings (title case, film year) used by the result tags."""
    f = {"key": key, "label": label, "values": vals}
    if key == "film":
        parts = [build_pages.film_label(v) for v in vals]
        f["labels"] = [f"{t} ({y})" if y else t for t, y, _ in parts]
        f["notes"] = [n for _, _, n in parts]
    elif key in ("per", "org", "tv"):
        f["labels"] = [build_pages.smart_title(v) for v in vals]
    return f


def clipping_item(c, pos, ref, use_for, countries):
    """One UPFI Newsclippings record. Clippings have their own page (u), newspaper page (su),
    folder (ii = Vertical File number) and date label (dt) instead of an issue."""
    import build_clippings
    import clippings_rules
    paper = c["newspaper"]
    it = {
        "id": c["clipping_id"],
        "o": pos,
        "t": build_pages.strip_tags(c.get("headline") or ""),
        "lvl": [ref("lvl", "Clipping")],
        "mag": [ref("mag", paper)],
        "iss": [ref("iss", f"UPFI Newsclippings — {c['vf_number']}")],
        "ii": c["vf_number"],
        "u": f"clippings/c/{c['clipping_id']}.html",
        "su": f"clippings/papers/{build_pages.slugify(paper)}.html",
        "dt": build_clippings.date_display(c),
    }
    if clippings_rules.thumb_path(c).exists():
        it["img"] = f"clippings/{clippings_rules.sheet_id(c)}"
    year = build_clippings.year_of(c)
    if year:
        it["yr"] = [ref("yr", year)]
    if c.get("pages") and c["pages"] != "[n.p.]":
        it["pg"] = c["pages"]
    extra = []
    fields = dict(FACETS)
    c = dict(c, clipping_type_label=build_clippings.label(c.get("clipping_type")))
    fields["n1"] = (None, "clipping_type_label")
    fields["n2"] = (None, None)
    for key, (_, field) in fields.items():
        if not field or key in ("mag", "yr"):
            continue
        vals = build_pages.split_multi(c.get(field))
        if key == "au":
            vals = [v for v in vals if v != "Unsigned"]
        if not vals:
            continue
        for v in vals:
            extra.extend(use_for.get(v, []))
        show = build_pages.lcsh_display if key == "lcsh" else build_pages.display_heading
        it[key] = [ref(key, show(v)) for v in vals]
    names = film_countries(c, countries)
    if names:
        it["cty"] = [ref("cty", n) for n in names]
    if key_text := " ".join(x for x in (c.get("headline_english"), c.get("column_name"), c.get("section")) if x):
        extra.append(key_text)
    ab = build_pages.strip_tags(c.get("abstract", ""))
    if ab:
        it["ab"] = ab if len(ab) <= ABSTRACT_CHARS else ab[:ABSTRACT_CHARS].rsplit(" ", 1)[0] + "…"
        if len(ab) > ABSTRACT_CHARS:
            it["abf"] = ab
    if extra:
        it["x"] = " ".join(sorted(set(extra)))
    return it


def build(rows, slugs, clippings=()):
    use_for = build_pages.load_use_for()
    countries = load_countries()
    values = {k: [] for k in FACETS}
    index = {k: {} for k in FACETS}

    def ref(key, value):
        if value not in index[key]:
            index[key][value] = len(values[key])
            values[key].append(value)
        return index[key][value]

    issue_info = {}
    for r in rows:
        if r["record_level"] == "Issue Record":
            issue_info[r["identifier"]] = {
                "label": build_pages.issue_label(r),
                "cover": r.get("filename", ""),
            }

    items = []
    for pos, r in enumerate(rows):
        is_issue = r["record_level"] == "Issue Record"
        iid = r["identifier"] if is_issue else r["issue_id"]
        mag = r["periodical_name"]
        info = issue_info.get(iid, {"label": iid, "cover": ""})
        it = {
            "id": r["objectid"],
            "o": pos,
            "t": build_pages.strip_tags(r.get("title") or r.get("source_heading") or ""),
            "lvl": [ref("lvl", "Issue" if is_issue else "Article")],
            "mag": [ref("mag", mag)],
            "iss": [ref("iss", f"{mag} — {info['label']}")],
            "ms": slugs.get(mag, build_pages.slugify(mag)),
            "ii": iid,
            "img": short_img(info["cover"] if is_issue else (r.get("filename") or info["cover"])),
        }
        year = re.search(r"\d{4}", r.get("date") or "")
        if year:
            it["yr"] = [ref("yr", year.group())]
        if not is_issue and r.get("pages"):
            it["pg"] = r["pages"]
        extra = []
        for key, (_, field) in FACETS.items():
            if not field or key in ("mag", "yr"):
                continue
            vals = build_pages.split_multi(r.get(field))
            if not vals:
                continue
            for v in vals:
                extra.extend(use_for.get(v, []))
            show = build_pages.lcsh_display if key == "lcsh" else build_pages.display_heading
            it[key] = [ref(key, show(v)) for v in vals]
        names = film_countries(r, countries)
        if names:
            it["cty"] = [ref("cty", n) for n in names]
        ab = build_pages.strip_tags(r.get("abstract", ""))
        if ab:
            it["ab"] = ab if len(ab) <= ABSTRACT_CHARS else ab[:ABSTRACT_CHARS].rsplit(" ", 1)[0] + "…"
            if len(ab) > ABSTRACT_CHARS:
                it["abf"] = ab  # full text, for the search page
        if extra:
            it["x"] = " ".join(sorted(set(extra)))
        items.append(it)

    for pos, c in enumerate(clippings, start=len(items)):
        items.append(clipping_item(c, pos, ref, use_for, countries))

    data = {
        "img": [IMG_PREFIX, IMG_SUFFIX],
        "facets": [facet_entry(k, label, values[k]) for k, (label, _) in FACETS.items() if values[k]],
        "issues": {k: v["label"] for k, v in issue_info.items()},
        "items": items,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB, {len(items)} records)")
