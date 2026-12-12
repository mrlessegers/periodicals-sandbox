"""Sentence case for article titles (FIAF Procedures v1.4, "Article Title").

FIAF: "Only capitalize first word of the article title and proper nouns"; a subtitle after
a colon starts with lower case; UPFI writes "Section. Title" with both parts capitalised.

- is_title_case(title): True when a title is clearly in Title Case (used by validate.py).
- suggest(title, names): a sentence-case suggestion for an indexer to accept or correct.
  It cannot tell every proper noun or un-italicised film title from an ordinary word, so
  suggestions are never applied automatically.

Usage:  python3 scripts/title_case.py   ->  drafts/title-case-review.csv, assets/data/title-case.json
(needs `pip install english-words` for the word list)
"""
import collections
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SMALL = set("a an and the of in on at to for by with from or nor but as vs vs. via is are".split())
WORD = re.compile(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’\-]*")
EM = re.compile(r"(<em>.*?</em>|<[^>]+>)")


def _words_outside_italics(title):
    """Words of the title outside <em>…</em>, skipping the first word of each sentence part."""
    out = []
    first = True
    for part in EM.split(title):
        if part.startswith("<em>"):
            first = False
            continue
        if part.startswith("<"):
            continue
        for i, piece in enumerate(re.split(r"(?<=[.?!])\s", part)):
            ws = WORD.findall(piece)
            if (first or i > 0) and ws:
                ws = ws[1:]
            first = False
            out += ws
    return out


def is_title_case(title):
    ws = [w for w in _words_outside_italics(title) if not (w.isupper() and len(w) > 1)]
    caps = [w for w in ws if w[0].isupper()]
    lowers = [w for w in ws if w[0].islower() and w.lower() not in SMALL]
    return len(caps) >= 3 and not lowers


def name_tokens(articles, authorities_dir):
    names = set()
    def add(s):
        for t in WORD.findall(s or ""):
            names.add(t.lower())
    for a in articles:
        for f in ("creator", "biographical_heading", "corporate_name_heading",
                  "film_description_heading", "TV_description_heading"):
            add(a.get(f))
    for fn in ("persons", "corporate_bodies", "films", "tv_titles"):
        p = authorities_dir / f"{fn}.csv"
        if p.exists():
            for r in csv.DictReader(open(p, encoding="utf-8-sig")):
                add(r["heading"])
    return names


def make_suggester(articles, authorities_dir):
    from english_words import get_english_words_set
    lower_words = {w for w in get_english_words_set(["web2"], lower=False) if w.islower()}
    names = name_tokens(articles, authorities_dir)
    seen_lower = collections.Counter()
    for a in articles:
        t = re.sub(r"<[^>]+>", "", re.sub(r"<em>.*?</em>", " ", a["title"]))
        for w in WORD.findall(t)[1:]:
            if w[0].islower():
                seen_lower[w.lower()] += 1

    def common(w):
        lw = w.lower()
        if (w.isupper() and len(w) > 1) or any(c.isupper() for c in w[1:]) or lw == "i":
            return False
        if lw in names and seen_lower[lw] < 3:
            return False
        return lw in lower_words or seen_lower[lw] >= 3

    suggest_words = {}
    for a in articles:
        t = re.sub(r"<[^>]+>", " ", (a["title"] or "") + " " + (a.get("abstract") or ""))
        for w in WORD.findall(t):
            c = w[0].upper() + w[1:].lower()
            if common(c):
                suggest_words[w.lower()] = 1

    def suggest(title):
        out, start = [], True
        for part in EM.split(title):
            if part.startswith("<"):
                out.append(part)
                if part.startswith("<em>"):
                    start = False
                continue
            res = []
            for i, piece in enumerate(re.split(r"(?<=[.?!])\s", part)):
                if i > 0:
                    start = True
                def fix(m):
                    nonlocal start
                    w = m.group(0)
                    if start:
                        start = False
                        return w
                    return w[0].lower() + w[1:] if w[0].isupper() and common(w) else w
                res.append(WORD.sub(fix, piece))
            out.append(" ".join(res))
        return "".join(out)
    suggest.common_words = sorted(suggest_words)
    return suggest


def main():
    articles = list(csv.DictReader(open(ROOT / "sheets" / "articles.csv", encoding="utf-8-sig")))
    issues = {i["identifier"]: i for i in csv.DictReader(open(ROOT / "sheets" / "issues.csv", encoding="utf-8-sig"))}
    suggest = make_suggester(articles, ROOT / "sheets" / "authorities")
    rows = []
    for a in articles:
        if is_title_case(a["title"]):
            s = suggest(a["title"])
            if s != a["title"]:
                rows.append([issues.get(a["issue_id"], {}).get("periodical_name", ""), a["issue_id"],
                             a["article_identifier"], a["title"], s])
    rows.sort(key=lambda r: (r[0], r[2]))
    out = ROOT / "drafts" / "title-case-review.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["magazine", "issue_id", "article_identifier", "current_title", "suggested_title"])
        w.writerows(rows)
    print(f"wrote {len(rows)} titles to {out.relative_to(ROOT)}")
    # word list for the Catalogue form's title hint: capitalised words in titles that are
    # ordinary words (so the hint may lower-case them). Anything else is left as typed.
    import json
    js = ROOT / "assets" / "data" / "title-case.json"
    js.write_text(json.dumps({"common": suggest.common_words, "small": sorted(SMALL)},
                             separators=(",", ":")), encoding="utf-8")
    print(f"wrote {len(suggest.common_words)} words to {js.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
