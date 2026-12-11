# UPFI Periodical Index – sandbox

Test bed for the redesign of the [UPFI Film Periodical Index](https://github.com/upfifilmarchives/periodicals).
Nothing here touches the live site.

This repository lives at [upfifilmarchives/periodicals-index](https://github.com/upfifilmarchives/periodicals-index) (moved from mrlessegers/periodicals-sandbox) and its site at <https://upfifilmarchives.github.io/periodicals-index/>. If it is renamed or moved again, change `REPO_RAW` in `apps-script/Code.gs` (then re-paste it in the Sheet and deploy a new version), `source-code` in `_config.yml`, and the User-Agent lines in `scripts/fetch_*_drafts.py`. Cover images keep loading from `raw.githubusercontent.com/upfifilmarchives/periodicals/main/objects/`.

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

Indexers edit the [cataloguing workbook](https://docs.google.com/spreadsheets/d/1lh6cm1p5jBTre3AcBNxtWycF-Obe1z7JY3CG1HRpQUU/edit). The **Sync from Google Sheet** action downloads it every day at 02:00 Manila time (or when run by hand from the Actions tab), runs the FIAF check, and if there are no errors rebuilds the site. If the check finds errors, nothing is published and the run summary lists them. The Sheet must be shared as "Anyone with the link: Viewer". Tab IDs are in `sheets/source.json`.

## Scripts

- `python3 scripts/pull_sheet.py` downloads the Sheet's tabs into `sheets/`.
- `python3 scripts/build_site_data.py` builds `_data/upfifilmperiodical-index.csv`, the file the site reads, and the magazine and issue pages (`scripts/build_pages.py`).
- `python3 scripts/validate.py` checks the tabs against the FIAF P.I.P. rules. Errors block publishing; warnings are a to-do list.
- `python3 scripts/migrate_legacy.py LEGACY_CSV FIAF_COUNTRIES_CSV` was the one-time conversion from the live site's single CSV. What it changed, and what still needs a person, is in `migration-report.md`.

The **Validate index** GitHub Action runs the check on every change to `sheets/` or `scripts/`.

## UPFI local rules (deliberate departures from FIAF)

- Each short review (Nature 1 `S`) is indexed as its own entry, rather than grouping up to six.

## Images

Cover scans are not copied here; image links point at the files in the live repository (raw.githubusercontent.com), because the live repository has no GitHub Pages site so this repository stays small.
