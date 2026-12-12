# UPFI Periodical Index – sandbox

Test bed for the redesign of the [UPFI Film Periodical Index](https://github.com/upfifilmarchives/periodicals).
Nothing here touches the live site.

## How the data is organised

The index is kept as separate tabs, one CSV per tab. These mirror the Google Sheets workbook indexers will use:

| Tab | File | One row per |
| --- | --- | --- |
| Periodicals | `sheets/periodicals.csv` | journal title |
| Issues | `sheets/issues.csv` | issue (links to a periodical by name) |
| Articles | `sheets/articles.csv` | article (links to its issue by `issue_id`) |
| Countries, Nature 1, Nature 2 | `sheets/authorities/` | FIAF code |
| Persons, corporate bodies, films, TV titles, subjects | `sheets/authorities/` | approved heading (`use_for` holds non-preferred forms) |

Year, periodical, publisher, volume, number and month are entered once on the issue and copied onto every article when the site is built.

## Magazine and issue pages

The build also writes a page for every magazine (`magazines/<name>.md`, listing its issues by year, with a search across all its articles) and every issue (`issues/<identifier>.md`, listing its articles, with a search within the issue), plus the search data in `assets/data/magazines/`. These files are generated: edit the Sheet, not them. Their layouts are `_layouts/magazines.html`, `magazine.html` and `issue.html`.

## Editing in Google Sheets

Indexers edit the [cataloguing workbook](https://docs.google.com/spreadsheets/d/1lh6cm1p5jBTre3AcBNxtWycF-Obe1z7JY3CG1HRpQUU/edit). The **Sync from Google Sheet** action downloads it on an hourly schedule (in practice GitHub runs it a few times a day; run it by hand from the Actions tab to publish at once), runs the FIAF check, and if there are no errors rebuilds the site. If the check finds errors, nothing is published and the run summary lists them. The Sheet must be shared as "Anyone with the link: Viewer". Tab IDs are in `sheets/source.json`.

## Scripts

- `python3 scripts/pull_sheet.py` downloads the Sheet's tabs into `sheets/`.
- `python3 scripts/build_site_data.py` builds `_data/upfifilmperiodical-index.csv`, the file the site reads, and the magazine and issue pages (`scripts/build_pages.py`).
- `python3 scripts/validate.py` checks the tabs against the FIAF P.I.P. rules. Errors block publishing; warnings are a to-do list.
- `python3 scripts/migrate_legacy.py LEGACY_CSV FIAF_COUNTRIES_CSV` was the one-time conversion from the live site's single CSV. What it changed, and what still needs a person, is in `migration-report.md`.

The **Validate index** GitHub Action runs the check on every change to `sheets/` or `scripts/`.

## UPFI local rules (deliberate departures from FIAF)

- Each short review (Nature 1 `S`) is indexed as its own entry, rather than grouping up to six.

## Images

Covers are served from small WebP copies in `objects/web/` (fitted inside 600 x 850 px, about 50 KB each; 787 covers come to about 41 MB, against about 328 MB for the original scans). `scripts/make_web_images.py` makes them from the scans in the live repository, mirroring its folder names, Article page scans get web copies too, fitted inside 1400 x 1400 px so the text stays readable (about 160 KB each; 1,245 scans come to about 195 MB). The hourly sync runs `make_web_images.py --pages`, so a scan added later gets a web copy too. `build_site_data.py` swaps in the web copy wherever one exists; anything without one (Drive uploads, the few scans missing from the live repository) keeps its original link. The Sheet itself keeps the original links.

Full-resolution master scans are not kept in this repository.
