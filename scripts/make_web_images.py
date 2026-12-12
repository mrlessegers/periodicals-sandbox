"""Make small web copies of the cover and page scans the index points at.

The Sheet's `filename` column holds links to full-size scans in the live repository
(raw.githubusercontent.com/upfifilmarchives/periodicals/...). Those scans are large (often
1-3 MB each) and keep the live repository at ~1.8 GB. This script downloads each scan once,
shrinks it and saves it as WebP under objects/web/, mirroring the live folder names:

    .../objects/Fangoria Covers/UPFI-PER-2025-00274.jpg  ->  objects/web/Fangoria Covers/UPFI-PER-2025-00274.webp

By default only covers (images used as an issue's cover) are made, fitted inside 600 x 850 px
(about 50 KB each). With --pages, article page scans are made too, inside 1400 x 1400 px so the
text stays readable (about 150 KB each). Files that already exist are skipped, so it is cheap to
re-run; the sync Action runs it with --pages so new scans get web copies automatically.
build_site_data.py then points the site at the web copy whenever one exists (see web_image()).

The full-resolution masters are NOT kept here: they stay in the archive's own storage.

Usage:  python3 scripts/make_web_images.py [--pages] [--originals DIR] [--workers 8]
"""
import argparse
import csv
import io
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "sheets"
WEB = ROOT / "objects" / "web"
LIVE_PREFIX = "https://raw.githubusercontent.com/upfifilmarchives/periodicals/main/objects/"
COVER_BOX = (600, 850)
PAGE_BOX = (1400, 1400)
COVER_QUALITY = 70
PAGE_QUALITY = 60


def rel_path(url):
    """objects/web-relative path for a live-repo URL, or None if the URL is not one."""
    if not url.startswith(LIVE_PREFIX):
        return None
    rel = urllib.parse.unquote(url[len(LIVE_PREFIX):].split("?", 1)[0])
    return str(Path(rel).with_suffix(".webp"))


def site_base():
    """Public address of this site, e.g. https://mrlessegers.github.io/periodicals-sandbox.

    Taken from _config.yml url + baseurl when set, else the GitHub Pages address of this
    repository (GITHUB_REPOSITORY in Actions, or the git remote locally). If the repository
    moves, the next sync rewrites the links."""
    cfg = (ROOT / "_config.yml").read_text(encoding="utf-8")
    url = re.search(r"^url:\s*(\S+)", cfg, re.M)
    base = re.search(r"^baseurl:\s*(\S+)", cfg, re.M)
    if url:
        return url.group(1).rstrip("/") + (base.group(1).rstrip("/") if base else "")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        remote = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"],
                                capture_output=True, text=True).stdout.strip()
        m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", remote)
        repo = m.group(1) if m else "mrlessegers/periodicals-sandbox"
    owner, name = repo.split("/")
    return f"https://{owner.lower()}.github.io/{name}"


_BASE = None


def web_prefix():
    global _BASE
    if _BASE is None:
        _BASE = site_base() + "/objects/web/"
    return _BASE


def web_image(url):
    """The web copy's address for a live-repo scan if one has been made, else the URL unchanged."""
    rel = rel_path(url or "")
    if rel and (WEB / rel).exists():
        return web_prefix() + urllib.parse.quote(rel)
    return url


def read(name):
    with open(SHEETS / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def wanted():
    """{url: is_cover} for every live-repo image the Sheet uses."""
    out = {}
    for r in read("issues.csv"):
        if rel_path(r.get("filename", "")):
            out[r["filename"]] = True
    for r in read("articles.csv"):
        u = r.get("filename", "")
        if rel_path(u):
            out.setdefault(u, False)
    return out


def convert(data, cover):
    from PIL import Image, ImageOps  # imported here so build_site_data.py runs without Pillow
    box, quality = (COVER_BOX, COVER_QUALITY) if cover else (PAGE_BOX, PAGE_QUALITY)
    im = Image.open(io.BytesIO(data))
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    im.thumbnail(box, Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality, method=6)
    return buf.getvalue()


def fetch(url):
    req = urllib.request.Request(url.split("?", 1)[0], headers={"User-Agent": "upfi-periodicals-sandbox"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--originals", help="also save the downloaded originals here (for size reports)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--pages", action="store_true", help="also make web copies of article page scans")
    args = ap.parse_args()

    todo = [(u, c) for u, c in wanted().items()
            if (c or args.pages) and not (WEB / rel_path(u)).exists()]
    print(f"{len(todo)} images need a web copy")
    failed = []

    def one(item):
        url, cover = item
        try:
            local = Path(args.originals or "") / urllib.parse.unquote(url[len(LIVE_PREFIX):].split("?", 1)[0])
            data = local.read_bytes() if args.originals and local.exists() else fetch(url)
            if args.originals:
                o = Path(args.originals) / urllib.parse.unquote(url[len(LIVE_PREFIX):].split("?", 1)[0])
                o.parent.mkdir(parents=True, exist_ok=True)
                o.write_bytes(data)
            out = WEB / rel_path(url)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(convert(data, cover))
        except Exception as e:  # keep going; the site falls back to the live link
            failed.append((url, str(e)))

    with ThreadPoolExecutor(args.workers) as ex:
        for n, _ in enumerate(ex.map(one, todo), 1):
            if n % 100 == 0:
                print(f"  {n}/{len(todo)}", flush=True)
    for u, e in failed:
        print(f"FAILED {u}: {e}", file=sys.stderr)
    print(f"done; {len(todo) - len(failed)} made, {len(failed)} failed (those keep their live link)")


if __name__ == "__main__":
    main()
