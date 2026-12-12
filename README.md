# UPFI Film Periodical Index (sandbox)

A searchable index to the film magazines, journals and newsletters held by the **UP Film Institute (UPFI) Film Archives & Library**, University of the Philippines Diliman. Each issue gets a catalogue record, and each article in it gets its own record: source and pages, author, title as printed, type of article, an abstract where one has been written, and index headings for the people, organisations, films and subjects it discusses.

Records follow the indexing standards of the International Federation of Film Archives (FIAF): the *P.I.P. Indexing Rules* and *FIAFCat Procedures* (v1.4, 2016), with FIAF country codes.

**Site:** <https://mrlessegers.github.io/periodicals-sandbox/>

> This repository is the **sandbox** for the redesign. It is where changes are tried before they reach the live index at [upfifilmarchives/periodicals](https://github.com/upfifilmarchives/periodicals). Nothing here changes the live site.

## What the site offers

- **Magazines**: a cover wall of every title. Each magazine page lists its issues by year and lets you search all of its articles.
- **Issue and article pages**: the contents of each issue, with abstracts and headings. Every article has its own page with a citation.
- **Browse**: filters for magazine, year, type of article, people, films, subjects and LC subject headings.
- **Search**: plain words or fielded queries such as `author:"Lumbera"`, `film:Himala`, `subject:censorship`, `year:1985`, with `OR` and `-` (NOT).
- **Indexes**: A–Z lists of subjects, LC subjects, film personalities, organisations and film titles, with *see* and *see also* references.
- **Request access**: readers add issues or articles to a request list and send it as one reading-room request. Staff manage requests on the Requests page.
- **Catalogue**: forms for cataloguers to add or edit magazines, issues and articles, in batches if needed, and to upload covers. Shown only to staff who sign in with their Google account (admins also manage staff accounts and access requests); see [apps-script/README.md](apps-script/README.md#staff-sign-in).

## How it works

```
Google Sheet (cataloguing workbook)
   │  hourly "Sync from Google Sheet" Action
   ▼
sheets/*.csv ──► validate.py (FIAF + UPFI rules; errors stop the sync)
   │
   ▼
build_site_data.py ──► _data/, magazines/, issues/, articles/, indexes/, assets/data/
   │
   ▼
GitHub Pages (Jekyll) publishes the site
```

1. Cataloguers work in the **[cataloguing workbook](https://docs.google.com/spreadsheets/d/1lh6cm1p5jBTre3AcBNxtWycF-Obe1z7JY3CG1HRpQUU/edit)**, directly or through the site's Catalogue page. The Sheet's **UPFI Index** menu and the Catalogue page both run on the Apps Script in `apps-script/`.
2. The **Sync from Google Sheet** Action downloads the Sheet, checks it and rebuilds the site. It is scheduled hourly, but GitHub usually runs it only a few times a day. To publish straight away, run it from the **Actions** tab.
3. The Sheet must stay shared as "Anyone with the link: Viewer" so the sync can read it.

Generated files (`_data/upfifilmperiodical-index.csv`, `magazines/`, `issues/`, `articles/`, `indexes/`, `assets/data/`) are rebuilt on every sync. **Edit the Sheet, not these files.**

## How the data is organised

| Sheet tab | File | One row per |
| --- | --- | --- |
| Periodicals | `sheets/periodicals.csv` | magazine or journal title |
| Issues | `sheets/issues.csv` | issue (linked to its periodical by name) |
| Articles | `sheets/articles.csv` | article (linked to its issue by `issue_id`) |
| Countries, Nature 1, Nature 2 | `sheets/authorities/` | FIAF code |
| Persons, corporate bodies, films, TV titles, subjects | `sheets/authorities/` | approved heading (`use_for` holds other forms) |

Year, periodical, publisher, volume, number and month are entered once on the issue and copied onto each of its articles when the site is built. FIAF subject and corporate-name lists are in `data/fiaf/`, and the list of indexers is in `data/indexers.csv`.

## Images

Covers and article page scans are served from small WebP copies in `objects/web/`: covers about 50 KB each (787 covers, about 41 MB instead of 328 MB), page scans about 160 KB each (1,245 scans, about 195 MB). `scripts/make_web_images.py` makes them from the scans in the live repository, and the sync makes copies of new scans automatically. Full-resolution master scans are kept outside GitHub. More detail is in [SANDBOX.md](SANDBOX.md).

## Scripts

| Script | What it does |
| --- | --- |
| `scripts/pull_sheet.py` | Downloads the Sheet's tabs into `sheets/` |
| `scripts/validate.py` | Checks the tabs against FIAF and UPFI rules. Errors block publishing; warnings are a to-do list |
| `scripts/build_site_data.py` | Builds the site data and all generated pages (calls `build_pages`, `build_articles`, `build_browse`, `build_heading_index`) |
| `scripts/make_web_images.py` | Makes web-size WebP copies of covers, and with `--pages` of article page scans |
| `scripts/build_catalogue_page.py` | Builds `catalogue.html` from `apps-script/Form.html` |
| `scripts/checking.py` | Works out which articles and issues have been checked |
| `scripts/fetch_crossref_drafts.py`, `scripts/fetch_web_drafts.py` | Draft article lists for uncatalogued issues from Crossref and publishers' sites |
| `scripts/migrate_legacy.py` | One-time conversion from the live site's single CSV (see `migration-report.md`) |

GitHub Actions (in `.github/workflows/`):

- **Sync from Google Sheet**: hourly, or run by hand.
- **Validate index**: runs on every change to `sheets/` or `scripts/`.
- **Draft articles from Crossref** and **Draft articles from the web**: run by hand. Drafts go to `drafts/` and are imported into the Sheet's Draft articles tab for checking.

## Building the site locally

```sh
bundle install
python3 scripts/build_site_data.py   # after changing sheets/ or the scripts
bundle exec jekyll serve
```

A full build takes about 4–5 minutes because the site has over 14,000 article pages.

## UPFI local rules

These are deliberate departures from FIAF:

- Each short review (Nature 1 `S`) is indexed as its own entry, instead of grouping up to six.
- **Capitalization of article titles** (FIAF Procedures v1.4, "Article Title"; confirmed 2026-12-12): sentence case. Capitalize only the first word and proper nouns (names, places, organisations, film titles); a subtitle after a colon starts in lower case: *Joyce Wieland: word of mouth.* In "Section. Title" both parts start with a capital: *DVD reviews. United Red Army.* The checker warns about titles in Title Case, and `drafts/title-case-review.csv` (rebuilt at every sync, shown in the Sheet's "Title case review" tab) lists them with a suggested sentence-case form. The Catalogue form shows the same suggestion under the title box as an indexer types ("Use suggestion" / "Keep as typed"; in Add batch articles, Title Case cells are outlined in amber). Suggestions are a starting point only: the script cannot recognise every name or un-italicised film title, so check each one before copying it into the Articles tab.
- **Film titles** (adopted 2026-12-12): a film named inside an article title keeps its own title capitalization and goes in italics (`<em>…</em>`), as in *Short takes. <em>The Captive Heart</em>* or *The making of <em>Erik the Viking</em>*. This departs from strict Library of Congress / RDA capitalization, which would lowercase it (*The wizard of Oz*). The FIAF Procedures ignore italics, so this is allowed. Always italicize film titles: the sentence-case checker and the form hint leave italic text alone, but an un-italicized film title gets a wrong "lowercase it" suggestion. Fix those by adding the italics, not by taking the suggestion. Film *headings* (the Films authority list) are a separate field and keep the FIAF form: original title in capitals, then country code, director and year, e.g. `12 STOREYS (SI, Eric Khoo, 1997)`.
- **Section names in article titles** (adopted 2026-12-12, following RDA 2.3.1.7 and the FIAF rules on short reviews and book reviews):
  1. If the article has a title of its own that makes sense alone, use it. The section or column name can go in the abstract.
  2. If the title only makes sense with the section name, give the section name, a full stop, then the article's title: *Opening shots. Must-see movies.* (The 8,935 older entries written "Section - Title" were converted on 2026-12-12.)
  3. If the section name is the only title printed, use it alone: *Cult corner.*
  4. Short reviews: since each is its own entry, give the section name, a full stop, then the film title, so entries stay distinct: *Reviews. An American Tail.* (film title in italics) Use the section name as printed on the page.

  The checker warns about short reviews titled with the film only, and about a section name joined with ` - ` when that section recurs in the magazine.

## Credits and licence

Compiled by the UPFI Film Archives & Library. Indexers and project credits are on the site's [About page](https://mrlessegers.github.io/periodicals-sandbox/about.html).

The site is built on [CollectionBuilder-GH](https://github.com/CollectionBuilder/collectionbuilder-gh) from the University of Idaho Library, with [Jekyll](https://jekyllrb.com/) and [Bootstrap](https://getbootstrap.com/). The code is under the [MIT licence](LICENSE). Libraries in `assets/lib/` keep their own licences. Cover images and index records belong to the UPFI Film Archives & Library.
