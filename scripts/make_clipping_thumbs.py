"""Make the public thumbnails of newspaper clipping scans, with the UPFI watermark.

UPFI Newsclippings shows only thumbnails on the public site (full scans are on request at UPFI).
This script reads full scans from a local folder (PDF, JPG, PNG or TIFF, one file per mount sheet,
named by sheet, e.g. VF0675-01.pdf), shrinks each one to fit THUMB_BOX and adds the UPFI watermark
(STYLE below: a faint UPFI logo in the lower-right corner, UPFI's standard for uploaded images; "centre" puts it across the middle as on the magazine scans).
Output: objects/web/clippings/<sheet>.webp (about 30-60 KB each).

The full scans are NOT copied into the repository: only the thumbnails are.
PDFs need pdftoppm (poppler-utils).

Usage:  python3 scripts/make_clipping_thumbs.py FOLDER [--force]
        python3 scripts/make_clipping_thumbs.py --from-sheet

--from-sheet (run by the hourly sync): copies the thumbnails uploaded with the clipping form. The form
makes each thumbnail in the browser with the same watermark and saves it to Google Drive; its address is
in the Clippings tab's thumbnail column. This downloads each new or changed one into objects/web/clippings/
(objects/web/clippings/sources.json remembers which address each file came from).
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "objects" / "web" / "clippings"
LOGO = ROOT / "assets" / "img" / "upfi-logo.png"
THUMB_BOX = (480, 480)
QUALITY = 70
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
STYLE = "corner"  # "centre": logo and name across the middle, as on UPFI's magazine scans; "corner": small logo lower right
LOGO_SIZE = 0.22  # logo height, as a share of the thumbnail's shorter side
OPACITY = 0.45  # faint, a watermark only
EXTS = {".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def load_scan(path):
    if path.suffix.lower() == ".pdf":
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["pdftoppm", "-r", "100", "-png", "-singlefile", "-f", "1", "-l", "1",
                            str(path), f"{tmp}/p"], check=True)
            return Image.open(f"{tmp}/p.png").convert("RGB")
    return Image.open(path).convert("RGB")


def font(size):
    try:
        return ImageFont.truetype(str(FONT), size)
    except OSError:
        return ImageFont.load_default()


def watermark(img):
    return centre_mark(img) if STYLE == "centre" else corner_mark(img)


def faint_logo(height, opacity):
    logo = Image.open(LOGO).convert("RGBA")
    logo = logo.resize((int(logo.width * height / logo.height), height), Image.LANCZOS)
    logo.putalpha(logo.getchannel("A").point(lambda a: int(a * opacity)))
    return logo


def centre_mark(img):
    """Faint logo with UNIVERSITY OF THE PHILIPPINES / FILM INSTITUTE across it, centred,
    the watermark already on UPFI's magazine scans."""
    w, h = img.size
    base = img.convert("RGBA")
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    lh = int(min(w, h) * 0.45)
    logo = faint_logo(lh, 0.35)
    ly = (h - lh) // 2
    layer.alpha_composite(logo, ((w - logo.width) // 2, ly))
    draw = ImageDraw.Draw(layer)
    small, big = font(max(7, int(w * 0.03))), font(max(10, int(w * 0.075)))
    grey = (90, 90, 90, 110)
    t1, t2 = "UNIVERSITY OF THE PHILIPPINES", "FILM INSTITUTE"
    y2 = ly + int(lh * 0.62)
    y1 = y2 - int(w * 0.04)
    draw.text(((w - draw.textlength(t1, font=small)) / 2, y1), t1, font=small, fill=grey)
    draw.text(((w - draw.textlength(t2, font=big)) / 2, y2), t2, font=big, fill=grey)
    return Image.alpha_composite(base, layer).convert("RGB")


def corner_mark(img):
    """Small faint logo in the lower-right corner."""
    w, h = img.size
    base = img.convert("RGBA")
    logo = faint_logo(max(24, int(min(w, h) * LOGO_SIZE)), OPACITY)
    margin = max(6, int(min(w, h) * 0.03))
    base.alpha_composite(logo, (w - logo.width - margin, h - logo.height - margin))
    return base.convert("RGB")


def from_sheet():
    """Copy thumbnails uploaded with the clipping form (Clippings tab, thumbnail column) into objects/web/clippings/."""
    import csv
    import io
    import json
    import urllib.request
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import clippings_rules as rules
    path = ROOT / "sheets" / "clippings" / "clippings.csv"
    if not path.exists():
        return
    src_file = OUT / "sources.json"
    sources = json.loads(src_file.read_text()) if src_file.exists() else {}
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    made = failed = 0
    for c in rows:
        url = (c.get("thumbnail") or "").strip()
        sid = rules.sheet_id(c)
        if not url.startswith("https://") or not rules.ID_RE.match((c.get("clipping_id") or "").strip()):
            continue
        out = OUT / f"{sid}.webp"
        if sources.get(sid) == url and out.exists():
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "upfi-periodicals-sandbox"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(5 * 1024 * 1024)
            img = Image.open(io.BytesIO(data)).convert("RGB")  # already watermarked by the form
            img.thumbnail(THUMB_BOX, Image.LANCZOS)
            OUT.mkdir(parents=True, exist_ok=True)
            img.save(out, "WEBP", quality=QUALITY, method=4)
            sources[sid] = url
            made += 1
            print(f"{out.relative_to(ROOT)} from the Sheet ({out.stat().st_size // 1024} KB)")
        except Exception as e:  # keep going; the clipping just has no thumbnail yet
            failed += 1
            print(f"FAILED {sid} ({url}): {e}", file=sys.stderr)
    if made:
        src_file.write_text(json.dumps(dict(sorted(sources.items())), indent=2) + "\n")
    print(f"clipping thumbnails from the Sheet: {made} copied, {failed} failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?")
    ap.add_argument("--force", action="store_true", help="remake thumbnails that already exist")
    ap.add_argument("--from-sheet", action="store_true", help="copy thumbnails uploaded with the clipping form")
    args = ap.parse_args()
    if args.from_sheet:
        return from_sheet()
    if not args.folder:
        ap.error("give a FOLDER of scans, or --from-sheet")
    OUT.mkdir(parents=True, exist_ok=True)
    scans = sorted(p for p in Path(args.folder).iterdir() if p.suffix.lower() in EXTS and not p.name.startswith("."))
    if not scans:
        sys.exit(f"No scans found in {args.folder}")
    made = 0
    for p in scans:
        out = OUT / f"{p.stem}.webp"
        if out.exists() and not args.force:
            continue
        img = load_scan(p)
        img.thumbnail(THUMB_BOX, Image.LANCZOS)
        watermark(img).save(out, "WEBP", quality=QUALITY, method=4)
        made += 1
        print(f"{out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
    print(f"{made} thumbnails made, {len(scans) - made} already there")


if __name__ == "__main__":
    main()
