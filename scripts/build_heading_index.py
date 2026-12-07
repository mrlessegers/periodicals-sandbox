"""Write the A–Z heading indexes (indexes/*.md): one page per kind of index heading.

Called by build_site_data.py. Each page lists every heading used in at least one article,
with the number of articles, cross-references from the authority tabs (use_for -> "see",
broader / related -> "see also"), and a link to Browse filtered by that heading.
indexes/index.md is the overview page with the most used headings of each index.
"""
import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import build_pages
from build_articles import film_parts, load_countries

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "indexes"
AUTH = ROOT / "sheets" / "authorities"
LEADING_ARTICLES = re.compile(r"^(the|a|an|ang mga|ang|mga|le|la|les|l'|el|los|las|il|lo|gli|der|die|das|den)\s+", re.I)

# key -> page settings. "fields" are (article column, Browse filter key, authority file)
INDEXES = {
    "subjects": dict(title="Subjects", permalink="/subjects.html", fields=[("subject", "sub", "subjects")],
                     intro="FIAF general subject headings: the themes, genres, periods and topics the articles discuss. "
                           "Terms that are not used point to the heading that is (<em>see</em>), and related headings are "
                           "given as <em>see also</em>.",
                     style="caps"),
    "lc-subjects": dict(title="LC subjects", permalink="/lc-subjects.html", fields=[("lcsh_subject", "lcsh", None)],
                        intro="Library of Congress Subject Headings, with their subdivisions listed under each main heading, "
                              "as in <em>Motion pictures -- Philippines -- History</em>.",
                        style="lc"),
    "people": dict(title="Film personalities", permalink="/biographical.html", fields=[("biographical_heading", "per", "persons")],
                   intro="Directors, actors, writers, critics and other people the articles are about, filed by surname.",
                   style="name"),
    "organisations": dict(title="Film organisations", permalink="/corporate.html", fields=[("corporate_name_heading", "org", "corporate_bodies")],
                          intro="Studios, distributors, festivals, archives, guilds and other organisations, in the form of the FIAF list of corporate names.",
                          style="name"),
    "films": dict(title="Film titles", permalink="/titles.html",
                  fields=[("film_description_heading", "film", "films"), ("TV_description_heading", "tv", "tv_titles")],
                  intro="Films and television titles the articles discuss, filed by title without a leading article "
                        "(<em>The Swordsman</em> is under S). The director, country and year follow each title.",
                  style="film"),
}


def sort_key(text):
    t = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode().lower()
    t = LEADING_ARTICLES.sub("", t.strip().lstrip("\"'([¡¿"))
    return re.sub(r"[^a-z0-9 ]", "", t).strip()


def letter(key):
    return key[:1].upper() if key[:1].isalpha() else "#"


def read_csv(path):
    if not path.exists():
        return {}
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return {r["heading"]: r for r in csv.DictReader(fh)}


def load_authority(name):
    """The authority tab, with use_for / broader / related filled from the FIAF list (data/fiaf/) where the tab has none."""
    if not name:
        return {}
    tab, fiaf = read_csv(AUTH / f"{name}.csv"), read_csv(ROOT / "data" / "fiaf" / f"{name}.csv")
    for h, f in fiaf.items():
        r = tab.setdefault(h, {"heading": h})
        for c in ("use_for", "broader", "related"):
            if not (r.get(c) or "").strip():
                r[c] = f.get(c, "")
    return tab


def label_for(style, heading, countries):
    """(text shown, note under it)"""
    if style == "film":
        p = film_parts(heading, countries)
        meta = " · ".join(x for x in (p.get("director"), p.get("country"), p.get("year")) if x)
        return build_pages.smart_title(p["title"]), meta
    if style == "name":
        return build_pages.smart_title(heading), ""
    return heading, ""


def build_simple(cfg, articles, countries):
    counts, keys, auth = Counter(), {}, {}
    for field, key, auth_name in cfg["fields"]:
        a_tab = load_authority(auth_name)
        for a in articles:
            for h in build_pages.split_multi(a.get(field)):
                d = build_pages.display_heading(h)
                counts[d] += 1
                keys[d] = key
                if h in a_tab:
                    auth[d] = a_tab[h]
    shown = {build_pages.display_heading(h) for h in counts}
    entries = []
    for d, n in counts.items():
        text, meta = label_for(cfg["style"], d, countries)
        e = {"t": text, "v": d, "n": n, "k": keys[d], "s": sort_key(text)}
        if meta:
            e["m"] = meta
        r = auth.get(d) or {}
        also = [build_pages.display_heading(x) for x in build_pages.split_multi(r.get("broader")) + build_pages.split_multi(r.get("related"))]
        also = [x for x in also if x in shown and x != d]
        if also:
            e["also"] = [[label_for(cfg["style"], x, countries)[0], x, keys[x]] for x in also]
        if keys[d] == "tv":
            e["tv"] = 1
        entries.append(e)
        for u in build_pages.split_multi(r.get("use_for")):
            ut = label_for(cfg["style"], u, countries)[0] if cfg["style"] == "name" else u
            entries.append({"t": ut, "see": text, "v": d, "k": keys[d], "s": sort_key(ut)})
    return entries


def build_lc(articles):
    strings = Counter(h for a in articles for h in build_pages.split_multi(a.get("lcsh_subject")))
    mains = defaultdict(list)
    for h, n in strings.items():
        parts = [p.strip() for p in h.split("--") if p.strip()]
        if parts:
            mains[parts[0]].append((parts[1:], n, build_pages.lcsh_display(h)))
    entries = []
    for main, rows in mains.items():
        alone = sum(n for subs, n, _ in rows if not subs)
        subs = sorted(([" -- ".join(s), n, v] for s, n, v in rows if s), key=lambda x: sort_key(x[0]))
        e = {"t": main, "v": main, "n": sum(n for _, n, _ in rows), "k": "lcsh", "s": sort_key(main), "alone": alone}
        if subs:
            e["subs"] = subs
        entries.append(e)
    return entries


def group(entries):
    entries.sort(key=lambda e: (e["s"], e["t"]))
    letters = defaultdict(list)
    for e in entries:
        letters[letter(e["s"])].append({k: v for k, v in e.items() if k != "s"})
    order = sorted(letters, key=lambda l: (l == "#", l))
    return [{"l": l, "items": letters[l]} for l in order]


def write(path, data):
    lines = ["---"] + [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in data.items()] + ["---", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def build(articles):
    countries = load_countries()
    build_pages.reset(OUT)
    overview = []
    for key, cfg in INDEXES.items():
        entries = build_lc(articles) if cfg["style"] == "lc" else build_simple(cfg, articles, countries)
        headings = [e for e in entries if "see" not in e]
        top = sorted(headings, key=lambda e: (-e["n"], e["s"]))[:10]
        write(OUT / f"{key}.md", {
            "layout": "heading-index", "title": cfg["title"], "permalink": cfg["permalink"], "index_key": key,
            "intro": cfg["intro"], "style": cfg["style"], "total": len(headings),
            "refs": len(entries) - len(headings), "uses": sum(e["n"] for e in headings), "letters": group(entries),
        })
        overview.append({"key": key, "title": cfg["title"], "url": cfg["permalink"], "intro": cfg["intro"], "style": cfg["style"],
                         "total": len(headings), "top": [[e["t"], e["v"], e["n"], e["k"]] for e in top]})
    write(OUT / "index.md", {"layout": "heading-indexes", "title": "Indexes", "permalink": "/indexes.html", "indexes": overview})
    print(f"wrote {len(INDEXES)} heading indexes to {OUT.relative_to(ROOT)}/ ("
          + ", ".join(f"{o['key']} {o['total']}" for o in overview) + ")")
