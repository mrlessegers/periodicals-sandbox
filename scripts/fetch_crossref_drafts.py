"""Draft article records (title, authors, pages) for issues that have none yet, from Crossref.

Crossref holds the article lists of journals that register DOIs (publishers such as UC Press
and Intellect, and JSTOR for its back runs). For every magazine with uncatalogued issues the
script looks the magazine up in Crossref by title (or by ISSN, from ISSN_OVERRIDES), fetches
the articles published around each issue's year, and keeps those whose volume and number match
the issue. Nothing is written to the Sheet: the result is drafts/crossref-articles.csv, which
the Sheet's "Import draft articles" menu loads into a Draft articles tab for checking.

Run by the "Draft articles from Crossref" GitHub Action (Crossref is not reachable from every
machine). Locally:  python3 scripts/fetch_crossref_drafts.py [--magazine "Film Quarterly"]
"""
import argparse
import csv
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
OUT = ROOT / "drafts"
API = "https://api.crossref.org"
HEADERS = {"User-Agent": "UPFI-periodical-index-drafts/1.0 (https://github.com/upfifilmarchives/periodicals-index)"}

# Magazine name (as on the Periodicals tab) -> ISSNs, when the title search does not find it
# or finds the wrong journal. An empty list switches the magazine off.
ISSN_OVERRIDES = {
    # Film International (Tehran, 1993-) is not Intellect's Film International (2003-).
    "Film International: A Cross-Cultural Review": [],
}
# Not articles: JSTOR and publishers register these as items of an issue.
SKIP_TITLES = re.compile(r"^(front|back) matter$|^(table of )?contents$|^volume information$|^masthead$|^cover$|"
                         r"^index to volume|^issue information$|^editorial board$|^copyright page$", re.I)


def norm(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"&", " and ", s)
    s = re.sub(r"^the\s+", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def main_title(name):
    return re.split(r"\s*:\s*", name, maxsplit=1)[0]


def get(path, params=None, tries=4):
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if n == tries - 1:
                raise
        except Exception:  # noqa: BLE001
            if n == tries - 1:
                raise
        time.sleep(2 * (n + 1))
    return None


def read(name):
    with open(SHEETS / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def find_issns(magazine):
    if magazine in ISSN_OVERRIDES:
        return ISSN_OVERRIDES[magazine], "override"
    want = norm(main_title(magazine))
    j = get("/journals", {"query": main_title(magazine), "rows": 20}) or {}
    issns = []
    for it in j.get("message", {}).get("items", []):
        if norm(it.get("title")) == want:
            issns += it.get("ISSN") or []
    return sorted(set(issns)), "title match" if issns else "not in Crossref"


def numbers(s):
    """'82/83' -> {'82', '83'}; '5-6' -> {'5', '6'}; '1 & 2' -> {'1', '2'}"""
    return set(re.findall(r"\d+", s or ""))


def year_of(item):
    for k in ("published-print", "issued", "published-online", "published"):
        parts = (item.get(k) or {}).get("date-parts") or [[None]]
        if parts and parts[0] and parts[0][0]:
            return int(parts[0][0])
    return None


def fiaf_pages(page):
    """Crossref '12-19' -> 'pp. 12-19 (8 p)'; '12' -> 'p. 12 (1 p)'."""
    p = (page or "").strip()
    m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", p)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if b < a and len(m.group(2)) < len(m.group(1)):  # '112-19'
            b = int(m.group(1)[: len(m.group(1)) - len(m.group(2))] + m.group(2))
        return f"pp. {a}-{b} ({b - a + 1} p)" if b >= a else f"pp. {p}"
    if re.fullmatch(r"\d+", p):
        return f"p. {p} (1 p)"
    return p


def fiaf_name(a):
    fam, giv = (a.get("family") or "").strip(), (a.get("given") or "").strip()
    if fam and fam.isupper() and len(fam) > 2:
        fam = fam.title()
    if giv and giv.isupper() and len(giv) > 3:
        giv = giv.title()
    if fam and giv:
        return f"{fam}, {giv}"
    return fam or (a.get("name") or "").strip()


def clean_title(item):
    t = " ".join((item.get("title") or [""])[0].split())
    sub = " ".join((item.get("subtitle") or [""])[0].split()) if item.get("subtitle") else ""
    t = re.sub(r"</?(?:jats:)?(?:italic|i)>", "", t)
    if sub and sub.lower() not in t.lower():
        t = f"{t}: {sub}"
    if t.isupper() and len(t) > 6:
        t = build_pages.smart_title(t)
    return t


def issue_matches(issue, item):
    y = year_of(item)
    years = [int(x) for x in re.findall(r"\d{4}", issue.get("date") or "")]
    if years and y and not (min(years) - 1 <= y <= max(years) + 1):
        return False
    ours, theirs = numbers(issue.get("issue_number")), numbers(item.get("issue"))
    if not ours or not theirs or not (ours & theirs):
        return False
    if issue.get("volume") and item.get("volume"):
        return numbers(issue["volume"]) & numbers(item["volume"]) != set()
    return True


def first_page(row):
    m = re.search(r"\d+", row["pages"] or "")
    return int(m.group()) if m else 10 ** 6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--magazine", action="append", help="only this magazine (repeatable)")
    args = ap.parse_args()

    issues, articles = read("issues.csv"), read("articles.csv")
    have = Counter(a["issue_id"] for a in articles)
    empty = defaultdict(list)
    for i in issues:
        if not have[i["identifier"]] and (not args.magazine or i["periodical_name"] in args.magazine):
            empty[i["periodical_name"]].append(i)

    rows, report = [], []
    for mag in sorted(empty):
        its = empty[mag]
        issns, how = find_issns(mag)
        if not issns:
            report.append((mag, len(its), how, "", 0, 0))
            continue
        years = sorted({int(y) for i in its for y in re.findall(r"\d{4}", i.get("date") or "")})
        items = {}
        for issn in issns:
            for y in years:
                cursor = "*"
                while cursor:
                    j = get(f"/journals/{issn}/works", {
                        "filter": f"from-pub-date:{y - 1},until-pub-date:{y + 1}", "rows": 1000, "cursor": cursor,
                        "select": "DOI,title,subtitle,author,page,volume,issue,issued,published-print,published-online,type"})
                    msg = (j or {}).get("message", {})
                    for it in msg.get("items", []):
                        items[it["DOI"]] = it
                    cursor = msg.get("next-cursor") if msg.get("items") else None
                    time.sleep(0.2)
        matched = 0
        for i in its:
            found = [it for it in items.values() if issue_matches(i, it)]
            new = []
            for it in found:
                title = clean_title(it)
                if not title or SKIP_TITLES.search(title):
                    continue
                new.append({
                    "issue_id": i["identifier"], "source_heading": i["source_heading"], "pages": fiaf_pages(it.get("page")),
                    "title": title, "creator": "; ".join(n for n in (fiaf_name(a) for a in it.get("author") or []) if n),
                    "doi": it["DOI"], "link_external": "https://doi.org/" + it["DOI"], "source": "Crossref",
                })
            new.sort(key=lambda r: (first_page(r), r["title"]))
            rows += new
            matched += bool(new)
        ids = {i["identifier"] for i in its}
        report.append((mag, len(its), how, " ".join(issns), matched, sum(1 for r in rows if r["issue_id"] in ids)))
        print(f"{mag}: {matched}/{len(its)} issues found", flush=True)

    OUT.mkdir(exist_ok=True)
    cols = ["issue_id", "source_heading", "pages", "title", "creator", "doi", "link_external", "source"]
    with open(OUT / "crossref-articles.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    lines = ["# Draft articles from Crossref", "",
             f"{len(rows)} draft article records for {sum(r[4] for r in report)} of {sum(r[1] for r in report)} issues that had none.", "",
             "| Magazine | Issues without articles | Crossref | ISSN | Issues found | Draft articles |", "|---|---:|---|---|---:|---:|"]
    for mag, n, how, issn, m, k in sorted(report, key=lambda r: (-r[4], r[0])):
        lines.append(f"| {mag} | {n} | {how} | {issn} | {m} | {k} |")
    (OUT / "crossref-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} draft articles to drafts/crossref-articles.csv")


if __name__ == "__main__":
    sys.exit(main())
