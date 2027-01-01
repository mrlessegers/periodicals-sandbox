"""The periodical collections, for the website and the publishing check.

Keep in step with COLLECTIONS in apps-script/Code.gs (the forms use that copy; it also holds the shelf
locations). An issue records the collections that hold it in three parallel "; " lists:
    source    Teddy Co Collection; UPFI Periodicals Collection
    location  Teddy Co Periodical Collection Section; UPFI Periodical Collection Section
    copies    1; 2
One record per issue: a shared issue keeps the number it was first catalogued under.
"""
import re

COLLECTIONS = [
    {"key": "tcc", "label": "Teddy Co Film Periodical Collection", "short": "Teddy Co",
     "source": "Teddy Co Collection", "prefix": "UPFI-TCC-PER-"},
    {"key": "upfi", "label": "UPFI Film Periodical Collection", "short": "UPFI",
     "source": "UPFI Periodicals Collection", "prefix": "UPFI-PER-"},
]
BY_SOURCE = {c["source"]: c for c in COLLECTIONS}
ISSUE_ID_RE = re.compile(r"^(UPFI-(?:TCC-)?PER-)\d{5}$")
ARTICLE_ID_RE = re.compile(r"^UPFI-(?:[A-Z]+-)?PER-\d+\.\d+$")


def split_list(value):
    return [p.strip() for p in re.split(r"\s*;\s*", value or "") if p.strip()]


def holdings(issue):
    """[{key, label, short, source, location, copies}] for one issue row, in the order recorded."""
    src, loc, cop = split_list(issue.get("source")), split_list(issue.get("location")), split_list(issue.get("copies"))
    out = []
    for n, s in enumerate(src):
        c = BY_SOURCE.get(s, {})
        try:
            copies = int(cop[n]) if n < len(cop) else 1
        except ValueError:
            copies = 1
        out.append({"key": c.get("key", ""), "label": c.get("label", s), "short": c.get("short", s),
                    "source": s, "location": loc[n] if n < len(loc) else "", "copies": copies})
    return out
