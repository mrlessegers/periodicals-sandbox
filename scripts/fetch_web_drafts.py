"""Draft article records (title, authors, pages) for issues that have none yet, from two web sources.

0. The Hong Kong Film Archive's page for each Newsletter issue lists its articles under section
   headings, with the issue as a PDF. Each title is looked up in the PDF's text for its start page.
   Authors are not in the list: the cataloguer adds them from the PDF (check_url opens that page).
1. BOMB's own website lists every piece in each back issue with its author and kind
   (bombmagazine.org/issues/<number>/). No page numbers.
2. Internet Archive scans. For the magazine runs listed in IA_SERIES the script matches openly
   readable scans to our issues (by year and month or number, checked against the date printed on
   the contents page), rebuilds the contents page from the OCR word positions, and reads each
   entry's start page and title (and author, where the contents page gives "Title by Author").
   check_url opens the article's first page in the scan. Lending-only scans (Serials in Microfilm)
   cannot be read and are skipped.

Nothing is written to the Sheet: the result is drafts/web-articles.csv, which the Sheet's
"Import draft articles" menu loads into the Draft articles tab together with the Crossref drafts.
check_url points at the page a cataloguer should look at to confirm a draft.

Run by the "Draft articles from the web" GitHub Action (these sites are not reachable from every
machine). Locally:  python3 scripts/fetch_web_drafts.py [--magazine Bomb]
"""
import argparse
import csv
import subprocess
import tempfile
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
OUT = ROOT / "drafts"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; UPFI-periodical-index-drafts/1.0; +https://github.com/upfifilmarchives/periodicals-index)"}
COLS = ["issue_id", "source_heading", "pages", "title", "creator", "nature1_heading", "note", "check_url", "link_external", "doi", "source"]

# Magazine (as on the Periodicals tab) -> (Internet Archive search title, identifier pattern of the scans to trust).
# Only runs checked by hand are listed: one-word titles and look-alikes (the Spanish edition of
# Fangoria, festival catalogues called Filmmaker, reports about bombs) would otherwise match.
# Left out after checking: Starlog and Realms of Fantasy (their contents pages do not OCR into
# page-number rows), Fangoria (the open scans are the Spanish edition, numbered differently).
IA_SERIES = {
    "American Cinematographer": ("american cinematographer", r"^ac_ac\d{6}$"),
    "American Film: Magazine of the Film and Television Arts": ("american film", r"^(AmericanFilm\d{6}|americanfilmmagazine)"),
    "Femme Fatales": ("femme fatales", r"^Femme_Fatales_v"),
    "Imagi-Movies": ("imagi-movies", r"^Imagi"),
    "Little White Lies": ("little white lies", r"^little-white-lies-\d+$"),
    "Fantastic Films: The Magazine of Visual Fantasy & Science Fiction": ("fantastic films", r"^Fantastic_Films"),
    "Psychotronic": ("psychotronic", r"^Psychotronic_Video"),
    "Sci -Fi Universe": ("sci-fi universe", r"^scifiuniverse"),
    "CineAction": ("cineaction", r"^CineAction"),
    "Science Fantasy Film Classics": ("science fantasy film classics", r"^ScienceFantasyFilmClassics"),
}
BOMB = "Bomb"
HKFA = "Hong Kong Film Archive Newsletter"
HKFA_PAGES = ["https://www.lcsd.gov.hk/CE/CulturalService/HKFA/en_US/web/hkfa/rp-newsletter-{n}.html",
              "https://www.filmarchive.gov.hk/en/web/hkfa/rp-newsletter-{n}.html"]
HKFA_NATURE = {"editorial@chatroom": "ED Editorial", "editorial": "ED Editorial"}
HKFA_SKIP = re.compile(r"^(donors?|acknowledgements?)$", re.I)
BOMB_NATURE = {"interview": "I Interview", "nonfiction": "A Article", "essay": "A Article", "criticism": "A Article",
               "review": "R Review", "book review": "BR Book Review", "film": "A Article"}

MONTHS = {m: n for n, ms in enumerate([
    ("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"), ("may",), ("jun", "june"),
    ("jul", "july"), ("aug", "august"), ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
    ("dec", "december")], 1) for m in ms}
SEASONS = {"winter": (12, 1, 2), "spring": (3, 4, 5), "summer": (6, 7, 8), "fall": (9, 10, 11), "autumn": (9, 10, 11)}
# Contents entries that are not articles.
NOT_ARTICLES = re.compile(
    r"^(letters?( to the editor)?|classified( ads?)?|ad(vertisers'?)? index|index to advertisers|new products|calendar|"
    r"contents|on (our|the) cover|subscri\w*|next issue|coming (next|soon)|masthead|from the clubhouse|"
    r"(asc )?members roster|roster|back issues|mail ?order|readers'? poll)\b", re.I)
PAGES_TO_SCAN = 14


def get(url, raw=False, tries=4):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=90) as r:
                b = r.read()
            return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404, 410):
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


def tidy(s):
    s = " ".join(html.unescape(s or "").split()).strip(" .|-—–:;,")
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    if s.isupper() and len(s) > 6:
        s = build_pages.smart_title(s)
    return s


def fiaf_person(name):
    """'Patrick McGrath' -> 'McGrath, Patrick'; drops ', ASC' and similar society initials."""
    n = re.sub(r",?\s+\b(ASC|BSC|CSC|ACS|AFC|GSC)\b\.?$", "", tidy(name)).strip()
    if not n or "," in n:
        return n
    parts = n.split()
    suffix = ""
    if len(parts) > 2 and re.fullmatch(r"(Jr|Sr|II|III|IV)\.?", parts[-1]):
        suffix = ", " + parts.pop()
    if len(parts) == 1:
        return parts[0]
    i = len(parts) - 1
    while i > 1 and parts[i - 1].lower() in ("de", "del", "van", "von", "der", "da", "di", "le", "la"):
        i -= 1
    return " ".join(parts[i:]) + ", " + " ".join(parts[:i]) + suffix


def people(s):
    return "; ".join(fiaf_person(p) for p in re.split(r"\s*(?:,\s*and\s+|&|\band\b|,)\s*", s or "") if p.strip())


# ---------------------------------------------------------------- Hong Kong Film Archive Newsletter

def hkfa_list(page):
    """[(section, title)] from the issue page's nested lists (a list item holding a list is a section)."""
    i = page.find("06-03_newsletter")
    block = page[i:page.find("You will need Adobe", i)] if i >= 0 else ""
    out, stack = [], []
    for m in re.finditer(r"<(/?)(ul|li)\b[^>]*>([^<]*)", block):
        close, tag, text = m.group(1), m.group(2), tidy(m.group(3))
        if tag == "li" and not close:
            stack.append(text)
        elif tag == "li" and close:
            t = stack.pop() if stack else ""
            if t and not HKFA_SKIP.match(t) and t not in [x for x, _ in out]:
                out.append((t, " / ".join(x for x in stack if x)))
    sections = {sec.split(" / ")[-1] for _, sec in out if sec}
    return [(sec, t) for t, sec in out if t not in sections]


def pdf_pages(url):
    raw = get(url, raw=True)
    if not raw:
        return []
    with tempfile.TemporaryDirectory() as d:
        pdf = Path(d) / "n.pdf"
        pdf.write_bytes(raw)
        r = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True)
        return r.stdout.decode("utf-8", "replace").split("\f")


def norm_text(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower().replace("’", "'")).strip()


def find_page(title, pages):
    t = norm_text(title).split()
    keys = list(dict.fromkeys(" ".join(t[:n]) for n in (len(t), 6, 4) if n <= len(t) and (n >= 3 or n == len(t))))
    texts = [norm_text(p) for p in pages]
    for key in keys:
        for i, p in enumerate(texts[1:], 2):  # page 1 is the cover, which repeats the main features
            if key in p:
                return i
    return None


def hkfa_issue(issue):
    num = re.search(r"\d+", issue.get("issue_number") or "")
    if not num:
        return [], ""
    page, url = None, ""
    for pat in HKFA_PAGES:
        url = pat.format(n=int(num.group()))
        raw = get(url, raw=True)
        if raw and b"06-03_newsletter" in raw:
            page = raw.decode("utf-8", "replace")
            break
    if not page:
        return [], url
    base = re.match(r"https://[^/]+(?:/CE/CulturalService/HKFA)?", url).group(0)
    m = re.search(r'href="([^"]*06-03_newsletter/newsletter[^"]*\.pdf)"', page)
    pdf_url = urllib.parse.urljoin(base + "/", m.group(1).lstrip("/")) if m else ""
    pages = pdf_pages(pdf_url) if pdf_url else []
    rows = []
    for section, title in hkfa_list(page):
        p = find_page(title, pages) if pages else None
        rows.append({
            "issue_id": issue["identifier"], "source_heading": issue["source_heading"], "pages": f"p. {p}" if p else "",
            "title": title, "creator": "", "nature1_heading": HKFA_NATURE.get(title.lower(), ""),
            "note": (f"Section: {section}. " if section else "") + ("Start page found in the PDF; add the last page and the author." if p else "Page not found in the PDF; add pages and the author."),
            "check_url": (pdf_url + (f"#page={p}" if p else "")) or url, "link_external": "", "doi": "", "source": "Hong Kong Film Archive website",
        })
    return rows, url


# ---------------------------------------------------------------- BOMB

def bomb_issue(issue):
    num = re.search(r"\d+", issue.get("issue_number") or "")
    if not num:
        return [], ""
    url = f"https://bombmagazine.org/issues/{int(num.group())}/"
    raw = get(url, raw=True)
    if not raw:
        return [], url
    page = raw.decode("utf-8", "replace")
    rows = []
    for m in re.finditer(r'<h4[^>]*>\s*<a[^>]*>([^<]+)</a>\s*</h4>\s*<h3[^>]*>\s*<a href="([^"]+)">(.*?)</a>\s*</h3>((?:(?!<h[34]).){0,1500})',
                         page, re.S):
        kind, link, head, after = tidy(m.group(1)), m.group(2), tidy(re.sub(r"<[^>]+>", " ", m.group(3))), m.group(4)
        author = ""
        a = re.match(r'\s*<p class="authorTitle[^"]*">\s*by\s*(.*?)</p>', after, re.S)
        if a:
            author = tidy(re.sub(r"<[^>]+>", " ", a.group(1)))
        title = head
        if " by " in head and not author:
            title, author = head.rsplit(" by ", 1)
        rows.append({
            "issue_id": issue["identifier"], "source_heading": issue["source_heading"], "pages": "",
            "title": tidy(title), "creator": people(author), "nature1_heading": BOMB_NATURE.get(kind.lower(), ""),
            "note": f"BOMB: {kind}", "check_url": link, "link_external": link, "doi": "", "source": "BOMB website",
        })
    seen, out = set(), []
    for r in rows:
        if r["check_url"] not in seen:
            seen.add(r["check_url"])
            out.append(r)
    return out, url


# ---------------------------------------------------------------- Internet Archive

def ia_candidates(search, pattern):
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
        {"q": f'title:("{search}") AND mediatype:texts', "fl[]": ["identifier", "title", "date", "volume", "issue",
                                                                  "access-restricted-item"],
         "rows": 3000, "output": "json"}, doseq=True)
    docs = ((get(url) or {}).get("response") or {}).get("docs") or []
    return [d for d in docs if re.search(pattern, d.get("identifier") or "")
            and str(d.get("access-restricted-item")).lower() != "true"]


def issue_months(issue):
    s = (issue.get("month") or "").lower()
    ms = {MONTHS[w] for w in re.findall(r"[a-z]+", s) if w in MONTHS}
    for w, mm in SEASONS.items():
        if w in s:
            ms |= set(mm)
    return ms


def issue_years(issue):
    return {int(y) for y in re.findall(r"\b(19\d\d|20\d\d)\b", (issue.get("date") or "") + " " + (issue.get("month") or ""))}


def as_text(v):
    return " ".join(map(str, v)) if isinstance(v, list) else str(v or "")


def item_facts(d):
    """Years, months and issue numbers named by an item's identifier, title, date and issue fields."""
    ident, title = as_text(d.get("identifier")), as_text(d.get("title"))
    date = as_text(d.get("date"))
    text = ident + " " + title
    years = {int(y) for y in re.findall(r"(?<!\d)(19\d\d|20\d\d)(?!\d)", text + " " + date[:4])}
    months = set()
    for m in re.finditer(r"(?<!\d)(19\d\d|20\d\d)[-_ .]?(0[1-9]|1[0-2])(?!\d)", text + " " + ("" if date.endswith("-01-01") else date)):
        months.add(int(m.group(2)))
    low = text.lower()
    months |= {MONTHS[w] for w in re.findall(r"[a-z]+", low) if w in MONTHS}
    for w, mm in SEASONS.items():
        if w in low:
            months |= set(mm)
    nums = {int(m.group(1)) for m in re.finditer(r"(?:#|\bno\.?\s*|\bissue[\s_]*|\biss\s*|n)(\d{1,4})\b", low)}
    bare = re.sub(r"(19\d\d|20\d\d)[-_ .]?(0[1-9]|1[0-2])(?!\d)", "", ident)
    nums |= {int(m.group(1)) for m in re.finditer(r"[-_](\d{1,3})(?=[-_]|$)", bare)}
    nums |= {int(x) for x in re.findall(r"(?<![\d.])(\d{1,3})(?![\d.])", re.sub(r"\bv(?:ol)?\.?\s*\d+", "", title.lower()))}
    if d.get("issue"):
        nums |= {int(x) for x in re.findall(r"\d+", as_text(d["issue"]))}
    return years, months, nums


def match_score(issue, d):
    years, months, nums = item_facts(d)
    iy, im = issue_years(issue), issue_months(issue)
    inum = {int(x) for x in re.findall(r"\d+", issue.get("issue_number") or "")}
    if iy & years and im & months:
        return 3
    if inum & nums and (not years or iy & years or not iy):
        return 2
    return 0


def hocr_pages(ident):
    raw = get(f"https://archive.org/download/{ident}/{urllib.parse.quote(ident)}_hocr.html", raw=True)
    if not raw:
        meta = get(f"https://archive.org/metadata/{ident}") or {}
        names = [f["name"] for f in meta.get("files", []) if f["name"].endswith("_hocr.html")]
        raw = get(f"https://archive.org/download/{ident}/{urllib.parse.quote(names[0])}", raw=True) if names else None
    if not raw:
        return []
    return re.split(r"(?=<div class=['\"]ocr_page['\"])", raw.decode("utf-8", "replace"))[1:]


def page_numbers(ident):
    """Printed page number -> leaf index (0-based), from the scan's page_numbers.json."""
    j = get(f"https://archive.org/download/{ident}/{urllib.parse.quote(ident)}_page_numbers.json") or {}
    out = {}
    for p in j.get("pages") or []:
        if p.get("pageNumber") and p.get("leafNum"):
            out.setdefault(str(p["pageNumber"]), int(p["leafNum"]) - 1)
    return out


def rows_from_hocr(page_html):
    """Rebuild visual rows (words grouped by vertical position, left to right); wide gaps become ' | '."""
    ws = []
    for m in re.finditer(r"<span class=['\"]ocrx_word['\"][^>]*title=['\"]bbox (\d+) (\d+) (\d+) (\d+)[^'\"]*['\"][^>]*>(.*?)</span>",
                         page_html, re.S):
        x0, y0, x1, y1 = map(int, m.group(1, 2, 3, 4))
        t = html.unescape(re.sub(r"<[^>]+>", "", m.group(5))).strip()
        if t:
            ws.append((y0, y1, x0, x1, t))
    ws.sort()
    rows, cur = [], []
    for w in ws:
        if cur:
            cy0 = sum(c[0] for c in cur) / len(cur)
            h = max(sum(c[1] for c in cur) / len(cur) - cy0, 1)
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
                parts.append(" | ")
            elif parts:
                parts.append(" ")
            parts.append(t)
            last = x1
        out.append("".join(parts))
    return out


def contents_score(lines):
    s = 8 if re.search(r"\bcontents\b|\bfeatures\b|\bdepartments\b|\bin this issue\b", "\n".join(lines), re.I) else 0
    return s + sum(1 for l in lines if re.match(r"^\s*\d{1,3}\s+[A-Za-z\"']", l))


def printed_date_ok(issue, lines):
    """False when the contents page prints a month and year and they are not this issue's."""
    text = " ".join(lines[:25])
    found = [(MONTHS[m.group(1).lower()], int(m.group(2))) for m in
             re.finditer(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(19\d\d|20\d\d)\b", text)]
    if not found:
        return True
    return any(y in issue_years(issue) and mo in issue_months(issue) for mo, y in found)


def parse_contents(lines):
    entries = []
    for i, line in enumerate(lines):
        first = line.split(" | ")[0].strip()
        m = re.match(r"^(\d{1,3})[.,]?\s+([A-Z0-9\"'¡¿].{3,})$", first)
        if not m:
            continue
        page, title = int(m.group(1)), tidy(m.group(2))
        if not 0 < page < 400 or not re.search(r"[A-Za-z]{4}", title) or NOT_ARTICLES.match(title):
            continue
        if re.search(r"\bvol\.?\s*\d+\s*no\b", title, re.I):
            continue
        dek = ""
        if i + 1 < len(lines):
            nxt = lines[i + 1].split(" | ")[0].strip()
            if re.match(r"^[A-Z\"']", nxt) and len(nxt.split()) >= 3:
                dek = tidy(nxt)
        entries.append({"page": page, "title": title, "dek": dek})
    seen, out = set(), []
    for e in entries:
        k = (e["page"], e["title"].lower())
        if k not in seen:
            seen.add(k)
            out.append(e)
    return sorted(out, key=lambda e: e["page"])


def ia_issue(issue, cands):
    scored = sorted(((match_score(issue, d), d["identifier"]) for d in cands), reverse=True)
    for score, ident in [s for s in scored if s[0] > 0][:3]:
        pages = hocr_pages(ident)
        if not pages:
            continue
        best = max(((contents_score(rows_from_hocr(p)), n) for n, p in enumerate(pages[:PAGES_TO_SCAN])), default=(0, None))
        if best[0] < 6:
            continue
        lines = rows_from_hocr(pages[best[1]])
        if not printed_date_ok(issue, lines):
            continue
        entries = parse_contents(lines)
        if len(entries) < 2:
            continue
        leaves = page_numbers(ident)
        rows = []
        for e in entries:
            leaf = leaves.get(str(e["page"]))
            title, author = e["title"], ""
            m = re.match(r"^(.+?)\s+by\s+([A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){1,3}(?:\s+(?:and|&)\s+[A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){1,3})?)$", title)
            if m:
                title, author = m.group(1), people(m.group(2))
            check = f"https://archive.org/details/{ident}/page/n{leaf if leaf is not None else best[1]}/mode/2up"
            rows.append({
                "issue_id": issue["identifier"], "source_heading": issue["source_heading"], "pages": f"p. {e['page']}",
                "title": title, "creator": author, "nature1_heading": "",
                "note": "Start page from the contents page; add the last page." + (f" Contents note: {e['dek']}" if e["dek"] else ""),
                "check_url": check, "link_external": "", "doi": "", "source": "Internet Archive scan",
            })
        return rows, f"https://archive.org/details/{ident}/page/n{best[1]}/mode/2up"
    return [], ""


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
        if mag == HKFA:
            source, found = "HKFA website", 0
            for i in its:
                try:
                    new, _ = hkfa_issue(i)
                except Exception as e:  # noqa: BLE001
                    print(f"  {i['source_heading']}: failed ({e})", flush=True)
                    new = []
                rows += new
                found += bool(new)
                time.sleep(1)
        elif mag == BOMB:
            source, found = "BOMB website", 0
            for i in its:
                new, _ = bomb_issue(i)
                rows += new
                found += bool(new)
                time.sleep(1)
        elif mag in IA_SERIES:
            source, found = "Internet Archive", 0
            try:
                cands = ia_candidates(*IA_SERIES[mag])
            except Exception as e:  # noqa: BLE001
                print(f"{mag}: search failed ({e})", flush=True)
                cands = []
            for i in its:
                try:
                    new, _ = ia_issue(i, cands)
                except Exception as e:  # noqa: BLE001
                    print(f"  {i['source_heading']}: failed ({e})", flush=True)
                    new = []
                rows += new
                found += bool(new)
                time.sleep(0.5)
        else:
            continue
        ids = {i["identifier"] for i in its}
        report.append((mag, len(its), source, found, sum(1 for r in rows if r["issue_id"] in ids)))
        print(f"{mag}: {found}/{len(its)} issues, {report[-1][4]} drafts", flush=True)

    OUT.mkdir(exist_ok=True)
    with open(OUT / "web-articles.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    lines = ["# Draft articles from the web", "",
             f"{len(rows)} draft article records for {sum(r[3] for r in report)} of the issues that had none.", "",
             "| Magazine | Issues without articles | Source | Issues found | Draft articles |", "|---|---:|---|---:|---:|"]
    for mag, n, src, f, k in sorted(report, key=lambda r: (-r[3], r[0])):
        lines.append(f"| {mag} | {n} | {src} | {f} | {k} |")
    (OUT / "web-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} draft articles to drafts/web-articles.csv")


if __name__ == "__main__":
    sys.exit(main())
