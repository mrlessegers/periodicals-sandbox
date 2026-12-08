"""Find Internet Archive scans of issues that have no articles yet, and pull out their contents pages.

For every magazine with uncatalogued issues the script searches the Internet Archive for openly
readable scans (lending-only items such as the Serials in Microfilm collection are skipped), matches
them to our issues by year plus month or issue number, and reads the OCR of the first pages (hOCR,
which keeps word positions). It rebuilds the visual rows of each page, so that a page number and
its title on the same row end up on one line, and picks the page that looks most like a contents page.

Output (in drafts/ia/):
  ia-matches.csv       issue_id, the Internet Archive item, the contents page and its URL
  contents/<id>.txt    the rebuilt contents page text, for drafting article records
  ia-report.md         per-magazine coverage

Run by the "Draft articles from the Internet Archive" GitHub Action (archive.org is not reachable
from every machine). Locally:  python3 scripts/fetch_ia_contents.py [--magazine "Fangoria"]
"""
import argparse
import csv
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
OUT = ROOT / "drafts" / "ia"
HEADERS = {"User-Agent": "UPFI-periodical-index-drafts/1.0 (https://github.com/mrlessegers/periodicals-sandbox)"}
MONTHS = {m: n for n, ms in enumerate([
    ("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"), ("may",), ("jun", "june"),
    ("jul", "july"), ("aug", "august"), ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
    ("dec", "december")], 1) for m in ms}
SEASONS = {"winter": (12, 1, 2), "spring": (3, 4, 5), "summer": (6, 7, 8), "fall": (9, 10, 11), "autumn": (9, 10, 11)}
# Magazine name -> extra or different search title, when the main title finds the wrong things.
SEARCH_TITLES = {
    "Starlog The Magazine of the Future": "starlog",
    "Super 8 Filmaker": "super 8 filmmaker",
}
SKIP_COLLECTIONS = {"sim_microfilm", "printdisabled", "inlibrary", "internetarchivebooks"}
PAGES_TO_SCAN = 14


def get(url, raw=False, tries=4):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=90) as r:
                b = r.read()
            return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                return None
            if n == tries - 1:
                raise
        except Exception:  # noqa: BLE001
            if n == tries - 1:
                raise
        time.sleep(3 * (n + 1))
    return None


def read(name):
    with open(SHEETS / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def search_title(mag):
    return SEARCH_TITLES.get(mag) or re.split(r"\s*:\s*", mag, maxsplit=1)[0]


def words(s):
    if isinstance(s, list):
        s = " ".join(map(str, s))
    return re.findall(r"[a-z0-9]+", (s or "").lower())


def candidates(mag):
    t = search_title(mag).replace('"', "")
    q = f'title:("{t}") AND mediatype:texts'
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
        {"q": q, "fl[]": ["identifier", "title", "date", "volume", "issue", "collection", "access-restricted-item"],
         "rows": 2000, "output": "json"}, doseq=True)
    docs = ((get(url) or {}).get("response") or {}).get("docs") or []
    out = []
    for d in docs:
        cols = d.get("collection") or []
        cols = [cols] if isinstance(cols, str) else cols
        if str(d.get("access-restricted-item")).lower() == "true" or SKIP_COLLECTIONS & set(cols):
            continue
        # The item's title or identifier must begin with the magazine's title ("Fangoria #103",
        # "fangoria-1991-06"), so that one-word titles such as Eye do not match every book about eyes.
        want = " ".join(words(t))
        if not any(" ".join(words(x)).startswith(want) for x in (d.get("title"), d.get("identifier"))) and \
                not re.sub(r"[^a-z0-9]", "", str(d.get("identifier")).lower()).startswith(re.sub(r"[^a-z0-9]", "", t.lower())):
            continue
        out.append(d)
    return out


def issue_months(issue):
    s = (issue.get("month") or "").lower()
    ms = [MONTHS[w] for w in re.findall(r"[a-z]+", s) if w in MONTHS]
    for w, mm in SEASONS.items():
        if w in s:
            ms += list(mm)
    return set(ms)


def issue_years(issue):
    return {int(y) for y in re.findall(r"\b(19\d\d|20\d\d)\b", (issue.get("date") or "") + " " + (issue.get("month") or ""))}


def item_facts(d):
    """Year, months and numbers that an item's identifier, title, date and volume/issue fields mention."""
    text = " ".join(" ".join(map(str, v)) if isinstance(v, list) else str(v or "") for v in (d.get("identifier"), d.get("title")))
    low = text.lower()
    years = {int(y) for y in re.findall(r"(?<!\d)(19\d\d|20\d\d)(?!\d)", text + " " + str(d.get("date") or "")[:4])}
    months = set()
    for m in re.finditer(r"(?<!\d)(19\d\d|20\d\d)[-_ .]?(0[1-9]|1[0-2])(?!\d)", text + " " + str(d.get("date") or "")):
        if str(d.get("date") or "").endswith("-01-01") and m.group(0) in str(d.get("date")):
            continue  # "1991-01-01" is usually a year-only date
        months.add(int(m.group(2)))
    months |= {MONTHS[w] for w in re.findall(r"[a-z]+", low) if w in MONTHS}
    for w, mm in SEASONS.items():
        if w in low:
            months |= set(mm)
    nums = set()
    for m in re.finditer(r"(?:#|\bno\.?\s*|\bissue\s*|\biss\s*|\bn)(\d{1,4})\b", low):
        nums.add(int(m.group(1)))
    ident = re.sub(r"(19\d\d|20\d\d)[-_ .]?(0[1-9]|1[0-2])(?!\d)", "", str(d.get("identifier") or ""))
    for m in re.finditer(r"[-_](\d{1,3})(?=[-_]|$)", ident):
        nums.add(int(m.group(1)))
    title_wo_vol = re.sub(r"\bv(?:ol)?\.?\s*\d+", "", text.split(" ", 1)[-1].lower())
    nums |= {int(x) for x in re.findall(r"(?<![\d.])(\d{1,3})(?![\d.])", title_wo_vol)}
    if d.get("issue"):
        nums |= {int(x) for x in re.findall(r"\d+", str(d["issue"]))}
    vols = {int(x) for x in re.findall(r"\d+", str(d.get("volume") or ""))}
    vols |= {int(m.group(1)) for m in re.finditer(r"\bv(?:ol)?\.?\s*(\d{1,3})", low)}
    return years, months, nums, vols


def match_score(issue, d):
    years, months, nums, vols = item_facts(d)
    iy, im = issue_years(issue), issue_months(issue)
    inum = {int(x) for x in re.findall(r"\d+", issue.get("issue_number") or "")}
    ivol = {int(x) for x in re.findall(r"\d+", issue.get("volume") or "")}
    year_ok = bool(iy & years)
    month_ok = bool(im & months)
    num_ok = bool(inum & nums)
    vol_ok = not ivol or not vols or bool(ivol & vols)
    if not vol_ok:
        return 0
    if year_ok and month_ok and (num_ok or not nums):
        return 3
    if num_ok and (year_ok or not years) and (not ivol or ivol & vols or year_ok):
        return 2 if not months or month_ok else 0
    return 0


def rows_from_hocr(page_html):
    """Rebuild visual rows: words grouped by vertical position, left to right."""
    ws = []
    for m in re.finditer(r"<span class=['\"]ocrx_word['\"][^>]*title=['\"]bbox (\d+) (\d+) (\d+) (\d+)[^'\"]*['\"][^>]*>(.*?)</span>",
                         page_html, re.S):
        x0, y0, x1, y1 = map(int, m.group(1, 2, 3, 4))
        t = html.unescape(re.sub(r"<[^>]+>", "", m.group(5))).strip()
        if t:
            ws.append((y0, y1, x0, x1, t))
    if not ws:
        return []
    ws.sort()
    rows, cur = [], []
    for w in ws:
        if cur:
            cy0 = sum(c[0] for c in cur) / len(cur)
            cy1 = sum(c[1] for c in cur) / len(cur)
            h = max(cy1 - cy0, 1)
            if w[0] > cy0 + 0.6 * h:
                rows.append(cur)
                cur = []
        cur.append(w)
    if cur:
        rows.append(cur)
    out = []
    for r in rows:
        r.sort(key=lambda w: w[2])
        parts, last = [], None
        for y0, y1, x0, x1, t in r:
            if last is not None and x0 - last > 6 * max(y1 - y0, 10):
                parts.append("   |   ")
            elif parts:
                parts.append(" ")
            parts.append(t)
            last = x1
        out.append("".join(parts))
    return out


def contents_score(lines):
    text = "\n".join(lines).lower()
    s = 0
    if re.search(r"\bcontents\b|\binside\b|\bfeatures\b|\bdepartments\b|\bin this issue\b", text):
        s += 8
    s += sum(1 for l in lines if re.match(r"^\s*\d{1,3}\s+\S", l) or re.search(r"\S\s+\d{1,3}\s*$", l))
    return s


def contents_page(ident):
    """(leaf index, rebuilt lines) of the page in the first PAGES_TO_SCAN that looks most like contents."""
    raw = get(f"https://archive.org/download/{ident}/{urllib.parse.quote(ident)}_hocr.html", raw=True)
    if not raw:
        meta = get(f"https://archive.org/metadata/{ident}") or {}
        names = [f["name"] for f in meta.get("files", []) if f["name"].endswith("_hocr.html")]
        if not names:
            return None, []
        raw = get(f"https://archive.org/download/{ident}/{urllib.parse.quote(names[0])}", raw=True)
        if not raw:
            return None, []
    doc = raw.decode("utf-8", "replace")
    pages = re.split(r"(?=<div class=['\"]ocr_page['\"])", doc)[1:PAGES_TO_SCAN + 1]
    best = (0, None, [])
    for n, p in enumerate(pages):
        lines = rows_from_hocr(p)
        sc = contents_score(lines)
        if sc > best[0]:
            best = (sc, n, lines)
    if best[0] < 6:
        return None, []
    return best[1], best[2]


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

    (OUT / "contents").mkdir(parents=True, exist_ok=True)
    matches, report = [], []
    for mag in sorted(empty):
        its = empty[mag]
        try:
            cands = candidates(mag)
        except Exception as e:  # noqa: BLE001
            print(f"{mag}: search failed ({e})", flush=True)
            report.append((mag, len(its), 0, 0, 0))
            continue
        found = withc = 0
        for i in its:
            scored = sorted(((match_score(i, d), d["identifier"]) for d in cands), reverse=True)
            scored = [s for s in scored if s[0] > 0]
            if not scored:
                continue
            found += 1
            ident = scored[0][1]
            try:
                leaf, lines = contents_page(ident)
            except Exception as e:  # noqa: BLE001
                print(f"  {ident}: OCR failed ({e})", flush=True)
                leaf, lines = None, []
            url = f"https://archive.org/details/{ident}" + (f"/page/n{leaf}/mode/2up" if leaf is not None else "")
            matches.append({"issue_id": i["identifier"], "source_heading": i["source_heading"], "ia_item": ident,
                            "match": scored[0][0], "other_items": " ".join(s[1] for s in scored[1:4]),
                            "contents_leaf": "" if leaf is None else leaf, "url": url})
            if lines:
                withc += 1
                (OUT / "contents" / f"{i['identifier']}.txt").write_text(
                    f"# {i['source_heading']}\n# {url}\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
            time.sleep(0.5)
        report.append((mag, len(its), len(cands), found, withc))
        if cands:
            print(f"{mag}: {len(cands)} scans, {found}/{len(its)} issues matched, {withc} contents pages", flush=True)

    with open(OUT / "ia-matches.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["issue_id", "source_heading", "ia_item", "match", "other_items", "contents_leaf", "url"])
        w.writeheader()
        w.writerows(matches)
    lines = ["# Internet Archive scans of issues without articles", "",
             f"{sum(r[3] for r in report)} of {sum(r[1] for r in report)} issues matched to an open scan; "
             f"{sum(r[4] for r in report)} with a contents page found.", "",
             "| Magazine | Issues without articles | Open scans found | Issues matched | Contents pages |", "|---|---:|---:|---:|---:|"]
    for mag, n, c, f, k in sorted(report, key=lambda r: (-r[3], r[0])):
        if c:
            lines.append(f"| {mag} | {n} | {c} | {f} | {k} |")
    (OUT / "ia-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"matched {len(matches)} issues")


if __name__ == "__main__":
    sys.exit(main())
