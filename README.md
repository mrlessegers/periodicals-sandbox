# UPFI Film Periodical Index (sandbox)

A searchable index to the film magazines, journals and newsletters held by the **UP Film Institute (UPFI) Film Archives & Library**, University of the Philippines Diliman. Each issue gets a catalogue record, and each article in it gets its own record: source and pages, author, title as printed, type of article, an abstract where one has been written, and index headings for the people, organisations, films and subjects it discusses.

Records follow the indexing standards of the International Federation of Film Archives (FIAF): the *P.I.P. Indexing Rules* and *FIAFCat Procedures* (v1.4, 2016), with FIAF country codes. Library of Congress Subject Headings (LCSH) can be added beside the FIAF subjects, and article titles follow RDA sentence case.

**Site:** <https://mrlessegers.github.io/periodicals-sandbox/>
**Cataloguing workbook:** [Google Sheet](https://docs.google.com/spreadsheets/d/1lh6cm1p5jBTre3AcBNxtWycF-Obe1z7JY3CG1HRpQUU/edit)

> This repository is the **sandbox** for the redesign. It is where changes are tried before they reach the live index at [upfifilmarchives/periodicals](https://github.com/upfifilmarchives/periodicals). Nothing here changes the live site.

**Which document do I need?**

| You want to | Read |
| --- | --- |
| Understand, change, deploy or copy the site | this README |
| Use the site: search it, catalogue in it, check records, answer access requests | [Manual of Operations](docs/manual-of-operations.md) |
| See what was decided, what is finished and what is still to be built | [Handoff](docs/handoff.md) |
| Install or update the Google Sheet's script | [apps-script/README.md](apps-script/README.md) |

## Contents

- [At a glance](#at-a-glance)
- [How the site works](#how-the-site-works)
- [Changing the basic elements of the site](#changing-the-basic-elements-of-the-site)
- [Workflow map](#workflow-map)
- [Site map](#site-map)
- [What the site offers](#what-the-site-offers)
- [Collections](#collections)
- [How the data is organised](#how-the-data-is-organised)
- [Cataloguing standards](#cataloguing-standards)
- [Staff sign-in and roles](#staff-sign-in-and-roles)
- [Cataloguing tools](#cataloguing-tools)
- [Checking and edit history](#checking-and-edit-history)
- [Access requests](#access-requests)
- [Publishing: the sync and its checks](#publishing-the-sync-and-its-checks)
- [UPFI Newsclippings](#upfi-newsclippings)
- [Images](#images)
- [Scripts and GitHub Actions](#scripts-and-github-actions)
- [Setting up and deploying](#setting-up-and-deploying)
- [Looking after the site](#looking-after-the-site)
- [Troubleshooting](#troubleshooting)
- [Replicating or copying this setup](#replicating-or-copying-this-setup)
- [Repository layout](#repository-layout)
- [UPFI local rules](#upfi-local-rules)
- [Credits and licence](#credits-and-licence)

## At a glance

| | |
| --- | --- |
| **What** | Article-level index of film periodicals: 166 titles, 792 issues and 14,585 article records, plus the first newspaper clippings (1 January 2027; the home and About pages show live counts) |
| **Site generator** | [CollectionBuilder-GH](https://github.com/CollectionBuilder/collectionbuilder-gh): Jekyll and Bootstrap, published by GitHub Pages. Search and Browse run in the reader's browser from one data file (`assets/data/browse.json`) |
| **Source of truth** | A Google Sheet (the cataloguing workbook). The repository keeps a CSV copy of each tab in `sheets/` |
| **Build** | Python scripts in `scripts/` turn the CSVs into the site's data file and one page per magazine, issue and article |
| **Staff back end** | Google Apps Script bound to the Sheet (`apps-script/Code.gs`, `Form.html`), published as a web app. There is no other server |
| **Sign-in** | Google sign-in for staff; roles *indexer* and *admin* |
| **Standards** | FIAF P.I.P. Indexing Rules and FIAFCat Procedures v1.4; FIAF country codes; LCSH; RDA sentence case for titles |

## How the site works

The public site is a set of ready-made web pages. There is no database behind it and no server to look after. Three free services do the work:

| Part | Service | Its job |
| --- | --- | --- |
| **The records** | Google Sheet | The only place records are kept. Everything else is made from it |
| **The staff tools** | Google Apps Script, attached to the Sheet | Saves what staff enter on the website's forms, checks who is signed in, emails access requests |
| **The public pages** | GitHub | Keeps the site's files, rebuilds the pages when records change, and publishes them |

**What happens to a record**

1. An indexer saves a record, in a form on the website, in a form in the Sheet, or by typing in the Sheet. All three write to the same tabs.
2. Several times a day, GitHub downloads the Sheet as CSV files into `sheets/`.
3. A script checks every record against the FIAF and UPFI rules. One error in the magazine tabs stops the run, and the site stays as it was.
4. If there are no errors, Python scripts write one small page file for each magazine, issue, article and clipping, plus the data file that Search and Browse use.
5. GitHub Pages puts those files through the templates in `_layouts/` and publishes the result. This takes about three minutes.

**Three kinds of files.** Before changing anything, check which kind it is:

| Kind | Where | How to change it |
| --- | --- | --- |
| **Records** | the Google Sheet | With the forms or in the Sheet. Changes made to `sheets/` on GitHub are overwritten at the next sync |
| **Generated files** | `magazines/`, `issues/`, `articles/`, `indexes/`, `clippings/`, `assets/data/`, `catalogue.html`, `_data/upfifilmperiodical-index.csv` and the `_data/*-stats.json` files | Never by hand. Change the Sheet, the script or `Form.html` that makes them |
| **The site itself** | `_config.yml`, `_data/` (menu and theme), `_layouts/`, `_includes/`, `_sass/`, `assets/`, `pages/` | On GitHub, as described in the next section |

Data moves one way, from the Sheet to the site and to the Other Sheet. Nothing typed on GitHub or in the Other Sheet goes back to the Sheet.

## Changing the basic elements of the site

### How to make a change safely

You need a GitHub account with write access to this repository. Small text changes need no other software.

1. Open the file on GitHub and click the **pencil** (*Edit this file*).
2. Make the change, then click **Commit changes…**.
3. Choose **Create a new branch for this commit and start a pull request**. The pull request shows exactly what will change, and nothing is published yet.
4. Read it over and click **Merge pull request**. The site rebuilds in about three minutes. Reload the page with Ctrl+Shift+R (Cmd+Shift+R on a Mac).

**To undo a change**, open the merged pull request and click **Revert**, then merge the new pull request it makes.

Change one thing at a time. If a page looks wrong afterwards, you will know why. For anything larger than text, [build the site on your own computer](#setting-up-and-deploying) first.

### Where everything is

| To change | Open |
| --- | --- |
| Site name, tagline, description, organisation | [`_config.yml`](_config.yml) |
| Menu | [`_data/config-nav.csv`](_data/config-nav.csv) |
| Home page | [`_layouts/home-infographic.html`](_layouts/home-infographic.html) |
| About page: collections, access rules, opening hours, privacy, AI use, credits | [`pages/about.md`](pages/about.md) |
| Access request form | [`pages/request-access.html`](pages/request-access.html) |
| Introductions on Search and Browse | [`pages/search.md`](pages/search.md), [`pages/browse.md`](pages/browse.md) |
| Footer | [`_includes/footer.html`](_includes/footer.html) |
| Dark band at the top, with logo and name | [`_includes/collection-banner.html`](_includes/collection-banner.html) |
| Logo and browser-tab icon | `assets/img/`, `favicon.ico` |
| Colours and fonts | [`_sass/_custom.scss`](_sass/_custom.scss), [`_data/theme.yml`](_data/theme.yml), [`_data/config-theme-colors.csv`](_data/config-theme-colors.csv) |
| Layout of one kind of page | `_layouts/`: `magazines`, `magazine`, `issue`, `article`, `clippings-home`, `vertical-file`, `clipping`, `newspaper`, `heading-index`, `search`, `browse` |
| Citation box | [`_includes/cite-box.html`](_includes/cite-box.html). The citations themselves are written by `scripts/build_articles.py` and `scripts/build_clippings.py` |
| Staff tabs | [`_includes/staff-tabs.html`](_includes/staff-tabs.html) |
| Cataloguing forms | [`apps-script/Form.html`](apps-script/Form.html) and [`apps-script/Code.gs`](apps-script/Code.gs) |
| A record, cover or heading | The Google Sheet, never this repository |

### Site name, tagline and description

In `_config.yml`:

```yaml
title: UPFI Film Periodical Index (SANDBOX)
tagline: An index of film periodicals from the UPFI Film Archives & Library
description: "The UPFI Film Periodical Index is a curated, searchable database …"
organization-name: "UPFI Film Archives & Library"
organization-link: https://www.facebook.com/…
```

- `title` appears in the top band, the home page, the footer, browser tabs and search engine results. At launch, remove the words ` (SANDBOX)`, with the space in front. The small **Sandbox** badge beside the name has to be removed separately: in `_includes/collection-banner.html`, delete the part of the line that reads `{% if is_sandbox %} … {% endif %}`. (It was meant to follow the title, but it always shows.)
- `description` is the paragraph under "A finding aid for film writing" on the home page, and it is also in the footer.
- `organization-link` is where the name under "The archive" in the footer leads.
- Keep the quotation marks around any text that contains a colon.

### Menu

Each line of `_data/config-nav.csv` is one menu item: its name, its address, and the menu it belongs under.

```csv
display_name,stub,dropdown_parent
About,/about.html
Indexes,
Subjects,/subjects.html,Indexes
```

- **Rename or reorder:** change the name, or move the line.
- **Remove:** delete the line. The page still exists for anyone with its address.
- **Add:** add a line with the new page's address.
- **Dropdown:** an item with no address becomes a dropdown, and lines that name it in the third column go inside it.
- Put quotation marks around a name that contains a comma.
- The footer's *Explore* list follows the same file. The line for `/catalogue.html` is shown only to signed-in staff.

### Home page

Everything on it is in `_layouts/home-infographic.html`, from top to bottom:

| What you see | What to look for in the file |
| --- | --- |
| Opening sentence | `hero-lead` |
| Example text in the search box | `placeholder="Search by film, director, critic or subject"` |
| Two buttons under the search box | `Browse magazines`, `Filter all articles` |
| Figures (magazines, issues, articles, years) | `stats-bar`. The numbers are counted from the records, so do not type them |
| "On the shelf" covers | `coverReel`. A random choice of covers at every visit |
| "A finding aid for film writing" | `section-title`. Its paragraph is `description` in `_config.yml` |
| Four cards (Magazines, Browse & filter, Film personalities, Film titles) | `way-in` |
| Frequent subjects | the line with `featured-terms.html`. Add `max=8` inside it to show eight instead of five |

To leave out a whole block, delete it from its `<section …>` to the matching `</section>`.

### About page

`pages/about.md` is written in Markdown: `## Heading`, `**bold**`, `*italic*`, `- list item`, `[words](address)`. Change the text freely, with three cautions:

- Leave the parts in `{{ … }}` and `{% … %}` alone. They fill in the current counts and links.
- Keep `{#privacy}` and `{#ai-use}` after their headings. The footer, the sign-in page and the Google sign-in settings link to them.
- The orange notes marked `<span class="todo">…</span>` are reminders of missing details: a contact email or phone, the UP Diliman Data Protection Officer's contact, and the project lead. Replace the whole span with the real text.

**Opening hours and address** appear in two places. Change both: `pages/about.md` and the function `emailRequester_` in `apps-script/Code.gs`, which writes them in the emails to readers.

### Adding a new page

1. Create a file in `pages/`, for example `pages/visit.md`:

   ```markdown
   ---
   title: Plan a visit
   layout: page-narrow
   permalink: /visit.html
   ---

   ## Before you come

   Your text here.
   ```

2. Add it to the menu with the line `Plan a visit,/visit.html` in `_data/config-nav.csv`.

To link to another page of the site from your text, write `[About]({{ '/about.html' | relative_url }})`, so the link still works if the site moves.

### Logo and icons

Replace these files with new ones of the **same name**:

| File | Size now | Where it shows |
| --- | --- | --- |
| `assets/img/upfi-logo.png` | 87 × 160 px, transparent | Top band, and the watermark on clipping thumbnails |
| `assets/img/favicon-32.png`, `favicon.ico` | 32 × 32 px; 16 × 16 px and larger | Browser tab |
| `assets/img/apple-touch-icon.png` | 180 × 180 px | Phone home screen |

A logo with different proportions also needs the `width` and `height` in `_includes/collection-banner.html` changed. Thumbnails that were already made keep the old watermark.

### Colours

The palette is at the top of `_sass/_custom.scss`:

| Name | Colour | Used for |
| --- | --- | --- |
| `$ink` | `#141210` | Top band, footer, headings |
| `$paper`, `$paper-2` | `#faf7f1`, `#f1ebe0` | Page background, shaded bands |
| `$crimson`, `$crimson-dark` | `#8e1b1b`, `#6b1212` | Links, buttons, the figures on the home page |
| `$amber` | `#d9a21b` | Small accents and the Sandbox badge |
| `$muted`, `$rule` | `#6d655c`, `#e2d9ca` | Secondary text, thin lines |

**To change the crimson**, change it in all of these, or the site will show two reds:

1. `$crimson` and `$crimson-dark` in `_sass/_custom.scss`
2. `link-color` in `_data/theme.yml`
3. `primary` in `_data/config-theme-colors.csv` (buttons)
4. `--crimson` near the top of `staff.html`, `requests.html`, `sign-in.html` and `apps-script/Form.html`, then [republish the forms](#cataloguing-forms)

Keep text dark enough to read against the page background.

### Fonts

Headings use Playfair Display and text uses Inter. Both are stored in `assets/fonts/`, so the site does not load them from Google. To change one, add its `.woff2` files to that folder, edit the matching `@font-face` lines in `_sass/_custom.scss`, and then change `$serif` there (headings) or `base-font-family` in `_data/theme.yml` (text). The general text size is `base-font-size` in `_data/theme.yml`.

### Collections

Collection descriptions are in `pages/about.md`. The periodical collections, with their names, number series and shelf locations, are listed in **`COLLECTIONS` in `apps-script/Code.gs`** (the forms use it) and again in **`scripts/periodical_collections.py`** (the website and the publishing check use it). Keep the two lists the same.

- **To rename a shelf location**, change `location` in `COLLECTIONS` in `Code.gs`, paste the script into the Sheet and publish a new version. New records then get the new name. Records already saved keep the old one until they are corrected in the Issues tab (and on their articles). The UPFI shelf name, *UPFI Periodical Collection Section*, is a placeholder until UPFI confirms it.
- **To add a collection** with its own number series, add an entry to both lists. The form, the number series and the checks follow from them.

### Accession number format

Every issue has an accession number, and every article's number is built on its issue's:

| Number | How it is made |
| --- | --- |
| `UPFI-TCC-PER-00206` | the series `UPFI-TCC-PER-`, then the issue in 5 digits |
| `UPFI-TCC-PER-00206.024` | the issue's number, a full stop, then the article in 3 digits |

| Series | Used for | Example |
| --- | --- | --- |
| `UPFI-TCC-PER-` | Teddy Co Film Periodical Collection | `UPFI-TCC-PER-00206` |
| `UPFI-PER-` | UPFI Film Periodical Collection | `UPFI-PER-00001` |

The script gives the next free number in each series when a record is saved. These numbers are in the Sheet's `identifier` column (Issues) and `issue_id` and `article_identifier` columns (Articles). Do not confuse them with `objectid` (`upfiperiod_…`), which makes the article pages' addresses and should never change. Clipping numbers (`VF0675-07`) follow their own rule in `scripts/clippings_rules.py` and `Code.gs`.

**Choose a format that works.** Use only capital letters, numbers and hyphens, and end the series with a hyphen. Spaces, slashes and full stops break page addresses or article numbers. Each collection needs its own series.

**To change the format for new issues.** Existing issues keep their numbers. The example changes the Teddy Co series from `UPFI-TCC-PER-` to `UPFI-TC-`.

1. In `apps-script/Code.gs`, find `COLLECTIONS` and change that collection's `prefix`:

   ```js
   location: 'Teddy Co Periodical Collection Section', prefix: 'UPFI-TC-' },
   ```

2. In `scripts/periodical_collections.py`, change the same `"prefix"`. In the two rules below it, **add** the new series and keep the old one. Without the old one, every existing record becomes an error and the site stops updating:

   ```python
   ISSUE_ID_RE = re.compile(r"^(UPFI-(?:TCC-)?PER-|UPFI-TC-)\d{5}$")
   ARTICLE_ID_RE = re.compile(r"^(?:UPFI-(?:[A-Z]+-)?PER-|UPFI-TC-)\d+\.\d+$")
   ```

3. Run `python3 scripts/validate.py`. It should report no errors. Commit both files and merge them.
4. **Only then** paste `Code.gs` into the Sheet and publish a *New version* ([steps 3 and 4 here](#cataloguing-forms)). In the other order, the first new issue would stop the site from updating.
5. Open **New issue**, choose the collection, and check the number shown. Save one real issue, run the sync, and look for a green tick.
6. Correct the examples in this README, the [Manual](docs/manual-of-operations.md) and the messages in `scripts/validate.py`.

**A new series starts again at `00001`,** because the script counts only numbers that begin with the current series. To start from another number, such as `00793`, correct the first new issue's `identifier` in the Sheet straight after saving it, before a sync runs and before adding articles to it. The next issue continues from there.

**To put the year in the number,** use a series such as `UPFI-PER-2027-`, which gives `UPFI-PER-2027-00001`. The year does not change by itself: repeat the steps each January.

**To change the number of digits**

| Part | Change all of these |
| --- | --- |
| Issue, now 5 digits | The `5` in `nextIssueNumber_` in `Code.gs`; `'0000'` and `-5` where `i_num` is filled in `Form.html`; `\d{5}` in `ISSUE_ID_RE`. To move to 6 digits and still accept old numbers, write `\d{5,6}` |
| Article, now 3 digits | The `3` in `saveArticle` and in `addTickedDrafts` in `Code.gs`. The check accepts any length |

After editing `Form.html`, rebuild the Catalogue page too. Keep the full stop between the issue and article numbers, because several scripts split the number there.

**Renumbering existing records is a separate project.** It would:

- change the address of every renumbered issue page, so saved links and citations stop working
- need `identifier`, `issue_id` and `article_identifier` changed together for 792 issues and 14,585 articles
- make the Other Sheet sync treat them as new records, because it matches by number
- no longer match numbers already written on shelves, labels or the files of scans

If it is ever needed, have a script do it on a copy of the Sheet first, and correct the Other Sheet at the same time.

### Lists used by the forms

| List | Where |
| --- | --- |
| Staff accounts and roles | The **Staff** tab on the website |
| Names offered under *Checked by* | Everyone with a staff account, plus `INDEXERS` in `Code.gs`. The forms follow the staff list at once. For the dropdown in the Sheet, run **UPFI Index → Set up checking** again. Also add the name to `data/indexers.csv`, which the publishing check uses to spot misspelled names |
| Newspapers, Vertical File folders | Their tabs in the Sheet, or the clipping form |
| Clipping types | The *Clipping types* tab |
| Months in the issue form | `MONTHS` in `Form.html`, and `MONTHS` in `Code.gs` for the full names in headings |
| Periodical collections and their shelf locations | `COLLECTIONS` in `Code.gs` and `scripts/periodical_collections.py` (see [Collections](#collections) above) |
| Accession numbers | See [Accession number format](#accession-number-format) above |
| People, films, subjects, organisations, TV titles | Their tabs in the Sheet |
| Countries, Nature 1 and 2 | Fixed FIAF lists. Do not change them |
| Who receives access requests | `REQUEST_INBOXES` in `Code.gs`. The addresses on the About page are typed separately |
| Kinds of reader on the request form | `REQUEST_AFFILIATIONS` and `UP_AFFILIATIONS` in `Code.gs` **and** the list in `pages/request-access.html`. The wording must match exactly |

### Cataloguing forms

The forms exist in two copies, so a change is finished only after every step that applies:

1. Edit `apps-script/Form.html` or `apps-script/Code.gs` in this repository.
2. If `Form.html` changed, run `python3 scripts/build_catalogue_page.py` and commit the new `catalogue.html` with it. The website's copy is then up to date.
3. In the Sheet, open **Extensions → Apps Script** and paste the whole file over the old one. Save, and reload the Sheet.
4. If `Code.gs` changed, choose **Deploy → Manage deployments → Edit (pencil) → Version: New version → Deploy**. Never choose *New deployment*: that gives the script a new address, and the website would still use the old one.

**Adding a field to the records** touches five places: the column in the Sheet, `Form.html`, `Code.gs`, the script that builds the page (`scripts/build_articles.py`, `build_pages.py` or `build_clippings.py`) and its layout in `_layouts/`. Add a rule to `scripts/validate.py` if the field must follow one.

### Clipping thumbnails

The size, watermark position and strength are set twice: at the top of `scripts/make_clipping_thumbs.py` (`STYLE`, `LOGO_SIZE`, `OPACITY`), and in the scan-upload part of `Form.html` (`CLIP_BOX`, `CLIP_LOGO_SIZE`, `CLIP_OPACITY`). Change both. At the present size, readers can make out a headline but not the article, which fits the rule that full scans are seen only in the reading room.

### How often the site updates

The schedule is the `cron` line in `.github/workflows/sync-from-sheet.yml`. `"17 * * * *"` means 17 minutes past every hour. GitHub treats this as a request and really runs it a few times a day, so a more frequent schedule would not help much. To publish at once, use [**Run workflow**](https://github.com/mrlessegers/periodicals-sandbox/actions/workflows/sync-from-sheet.yml).

### Letting search engines find the site

The site asks search engines not to list it while it is a sandbox. At launch, change `noindex: true` to `noindex: false` in `_config.yml`.

## Workflow map

How a record travels from the shelf to the public site. Solid arrows are the main path; dotted arrows are optional routes.

```mermaid
flowchart TD
    subgraph SRC["1. Source material"]
        A1["Print issue on the shelf"]
        A2["Scan of the issue<br/>(PDF / CBR in a project folder,<br/>or an Internet Archive copy)"]
    end

    subgraph DRAFT["2. Draft records"]
        B1["Draft articles from Crossref<br/>(GitHub Action)"]
        B2["Draft articles from the web<br/>(GitHub Action: HKFA, BOMB,<br/>Internet Archive contents pages)"]
        B3["drafts/*.csv"]
        B4["Sheet: Draft articles tab<br/>(UPFI Index > Import draft articles)"]
        B5["Indexer checks each row against<br/>the page, picks Nature 1, ticks add"]
    end

    subgraph CAT["3. Catalogue"]
        C1["New magazine form<br/>(duplicate title warning)"]
        C2["New issue form<br/>(collection and copies, next UPFI-TCC-PER<br/>or UPFI-PER id, duplicate check, cover)"]
        C3["New article form<br/>(FIAF headings, LoC / Wikidata<br/>lookups, LCSH builder)"]
        C4["Add batch articles<br/>(table: add or edit many rows)"]
        C5["Typing straight into the Sheet"]
    end

    subgraph SHEET["Google Sheet (cataloguing workbook)"]
        D1["Periodicals / Issues / Articles tabs"]
        D2["Authority tabs<br/>(new headings marked 'to be checked')"]
        D3["indexing_history<br/>(Created; name) (Indexed; name)<br/>(Edited; name) (Checked; name)"]
    end

    subgraph CHK["4. Check"]
        E1["Checker picks a name in Checked by<br/>(or Mark unchecked articles as checked)"]
        E2["Edit a record / Edit this record<br/>for corrections"]
        E3["Title case review tab<br/>(sentence-case suggestions)"]
    end

    subgraph PUB["5. Publish (Sync from Google Sheet, hourly or by hand)"]
        F1["pull_sheet.py<br/>download tabs to sheets/"]
        F2{"validate.py<br/>FIAF + UPFI rules"}
        F3["make_web_images.py<br/>WebP covers and page scans"]
        F4["title_case.py<br/>drafts/title-case-review.csv"]
        F5["build_site_data.py<br/>data file + magazine, issue,<br/>article and index pages"]
        F6["Commit to main"]
        F7["GitHub Pages (Jekyll)<br/>public site"]
        FX["Run stops: errors listed<br/>in the Action summary"]
    end

    A1 --> C2
    A2 -.-> B1
    A2 -.-> B2
    A2 --> C3
    B1 --> B3
    B2 --> B3
    B3 --> B4 --> B5 -->|"Add ticked drafts to Articles"| D1
    C1 --> D1
    C2 --> D1
    C3 --> D1
    C3 --> D2
    C4 --> D1
    C5 --> D1
    D1 --> D3
    D1 --> E1 --> D3
    E2 --> D1
    D1 --> F1 --> F2
    F2 -->|"errors"| FX
    FX -.->|"fix in the Sheet"| D1
    F2 -->|"no errors"| F3 --> F4 --> F5 --> F6 --> F7
    F4 -.-> E3 -.-> D1
```

Reading-room access requests run beside this, on their own private spreadsheet:

```mermaid
flowchart LR
    R1["Visitor adds issues or articles<br/>to the request list<br/>(issue and article pages)"]
    R2["Request access page<br/>(/request-access.html)"]
    R3["Apps Script<br/>submitAccessRequest"]
    R4[("Private Requests spreadsheet<br/>AR-YYYYMMDD-NNN")]
    R5["Email to upfi.research.upd<br/>and upfi.archives.upd<br/>(Reply-to: requester)"]
    R6["Admin signs in:<br/>Access requests page<br/>(/requests.html)"]
    R7["Set status: New, Approved,<br/>Scheduled, Done, Declined<br/>+ visit date, time, note"]
    R8["Save and email requester"]

    R1 --> R2 --> R3
    R3 --> R4
    R3 --> R5
    R4 --> R6 --> R7 --> R8
    R7 --> R4
```

## Site map

Pages marked *staff* are reached through [Staff sign in](#staff-sign-in-and-roles); their links are hidden from visitors, and every save is checked again by the Apps Script.

```mermaid
flowchart TD
    HOME["Home /<br/>cover wall, search, figures"]

    subgraph PUBLIC["Public pages"]
        MAGS["Magazines /magazines/<br/>cover wall or sortable list"]
        MAG["Magazine /magazines/SLUG.html<br/>issues by year, search in this magazine"]
        ISS["Issue /issues/ISSUE-ID.html<br/>contents, abstracts, Add to request list"]
        ART["Article /articles/OBJECTID.html<br/>record, headings, LCSH, citation"]
        ITEM["/item.html?id=…<br/>forwards old record links"]
        BROWSE["Browse /browse.html<br/>filters: magazine, year, type,<br/>people, films, subjects, LCSH"]
        SEARCH["Search /search/<br/>plain or fielded queries"]
        IDX["Indexes /indexes.html"]
        SUBJ["Subjects /subjects.html"]
        LCS["LC subjects /lc-subjects.html"]
        BIO["Film personalities /biographical.html"]
        CORP["Film organisations /corporate.html"]
        TITLES["Film titles /titles.html"]
        CLIP["Clippings /clippings/<br/>folders, finder once there are more than 12"]
        VF["Folder /clippings/vf/VF0675.html"]
        CLIPREC["Clipping /clippings/c/VF0675-07.html<br/>thumbnail, record, citation"]
        PAPER["Newspaper /clippings/papers/…<br/>its clippings by year"]
        ABOUT["About /about.html<br/>collections, standards, access, privacy"]
        REQ["Request access /request-access.html<br/>request list, visit form"]
    end

    subgraph STAFF["Staff pages"]
        SIGN["Staff sign in /sign-in.html<br/>Google, or an older cataloguer key"]
        CATP["Catalogue /catalogue.html"]
        T1["New magazine ?mode=magazine"]
        T2["New issue ?mode=issue"]
        T3["New article ?mode=article"]
        T4["Add batch articles ?mode=bulk"]
        T5["Issue covers ?mode=cover"]
        T6["Edit a record ?mode=edit"]
        T7["New clipping ?mode=clipping"]
        T8["Edit a clipping ?mode=clipedit"]
        REQS["Access requests /requests.html<br/>admins and named staff"]
        STF["Staff /staff.html<br/>admins only"]
    end

    HOME --> MAGS --> MAG --> ISS --> ART
    HOME --> CLIP --> VF --> CLIPREC
    CLIP --> PAPER --> CLIPREC
    VF --> REQ
    HOME --> BROWSE --> ART
    BROWSE --> CLIPREC
    HOME --> SEARCH --> ART
    HOME --> IDX
    IDX --> SUBJ & LCS & BIO & CORP & TITLES
    SUBJ & LCS & BIO & CORP & TITLES --> BROWSE
    HOME --> ABOUT --> REQ
    ISS --> REQ
    ART --> REQ
    ITEM --> ART
    ITEM --> ISS

    HOME -.->|"footer: Staff sign in"| SIGN --> CATP
    CATP --> T1 & T2 & T3 & T4 & T5 & T6 & T7 & T8
    CATP --> REQS
    CATP --> STF
    MAG -.->|"Edit this record (staff)"| T6
    ISS -.->|"Edit this record (staff)"| T6
    ART -.->|"Edit this record (staff)"| T6
```

The top menu shows Home, Magazines, Clippings, Browse, Indexes (with the six index pages), About and, for signed-in staff, Catalogue (`_data/config-nav.csv`). The search box in the menu opens `/search/`. CollectionBuilder's own data table, timeline, map and locations pages, and the data files only they used, were removed because nothing linked to them and they slowed every build. `sitemap.xml` lists every page for search engines (the site is set to `noindex` while it is a sandbox).

## What the site offers

- **Magazines**: a cover wall of every title, or a sortable list. Each magazine page lists its issues by year and lets you search all of its articles.
- **Issue and article pages**: the contents of each issue, with abstracts and headings. Every article has its own page with a citation in Chicago, MLA or APA style, its FIAF headings and any LC subject headings.
- **Clippings**: the UPFI Newsclippings by Vertical File folder and by newspaper, with a small thumbnail of each. The full scan is for the reading room only.
- **Browse**: filters for magazine, year, type of article, people, films, subjects and LC subject headings.
- **Search**: plain words or fielded queries such as `author:"Lumbera"`, `film:Himala`, `subject:censorship`, `year:1985`, with `OR` and `-` (NOT).
- **Indexes**: A–Z lists of subjects, LC subjects, film personalities, organisations and film titles, with *see* and *see also* references.
- **Request access**: readers add issues or articles to a request list and send it as one reading-room request. Staff manage requests on the Requests page.
- **Catalogue** (staff): forms to add or edit magazines, issues, articles and clippings, in batches if needed, and to upload covers and clipping scans.

## Collections

The UPFI Film Archives & Library holds three collections. The About page describes each one.

| Collection | In the index | How the data marks it |
| --- | --- | --- |
| **Teddy Co Film Periodical Collection** (donated December 2024) | All 792 issues catalogued so far | Issues tab `source` = `Teddy Co Collection`, `location` = `Teddy Co Periodical Collection Section`, identifiers `UPFI-TCC-PER-NNNNN` |
| **UPFI Film Periodical Collection** (the Institute's own magazines and journals) | Not yet catalogued. The forms are ready for it | `source` = `UPFI Periodicals Collection`, `location` = `UPFI Periodical Collection Section` (placeholder name), identifiers `UPFI-PER-NNNNN` |
| **UPFI Newsclippings** (Philippine press clippings since 1976) | Pilot: Vertical File VF0675 (10 clippings, 9 checked and on the site) | Its own tabs and records, `sheets/clippings/`; see [UPFI Newsclippings](#upfi-newsclippings) |

The collection is recorded on each **issue**, not on the magazine, because one magazine title can be held in more than one collection.

**One record per issue.** When both collections hold the same issue, it stays one record, so its articles are indexed once. The record keeps the number it was first catalogued under (a Teddy Co issue keeps `UPFI-TCC-PER-…` when UPFI's copy is added). The Issues tab then lists each collection in three matching `; ` lists, in the same order:

| Column | One collection | Two collections |
| --- | --- | --- |
| `source` | `Teddy Co Collection` | `Teddy Co Collection; UPFI Periodicals Collection` |
| `location` | `Teddy Co Periodical Collection Section` | `Teddy Co Periodical Collection Section; UPFI Periodical Collection Section` |
| `copies` | `2` | `1; 2` |

The forms write these lists and copy them onto the issue's articles. The publishing check stops the site update if a shared issue's lists do not match in length, or if `copies` is not a whole number from 1 up. On the site, an issue page shows a label for each collection and, for a shared issue, a **Held in** line with the copies and shelf of each. A magazine page shows how many issues each collection holds and, when there is more than one collection, a label on each issue and a **Collection** filter.

## How the data is organised

| Sheet tab | File | One row per |
| --- | --- | --- |
| Periodicals | `sheets/periodicals.csv` | magazine or journal title (`periodical_name`, type, publisher, FIAF country, language) |
| Issues | `sheets/issues.csv` | issue, linked to its periodical by name (`identifier` such as `UPFI-TCC-PER-00001`, volume, number, month, date, source heading, cover, holdings, `source` collection, indexing history) |
| Articles | `sheets/articles.csv` | article, linked to its issue by `issue_id` (pages, title, creator, Nature 1 and 2, abstract, language, biographical / corporate / film / TV / subject headings, `lcsh_subject`, `checked_by`, `date_checked`, indexing history) |
| Countries, Nature 1, Nature 2 | `sheets/authorities/` | FIAF code |
| Persons, corporate bodies, films, TV titles, subjects | `sheets/authorities/` | approved heading (`use_for` holds other forms) |
| Draft articles | (Sheet only) | an article drafted from Crossref or the web, waiting to be checked |
| Title case review | (Sheet only, filled from `drafts/title-case-review.csv`) | an article title in Title Case, with a suggested sentence-case form |

Year, periodical, publisher, volume, number and month are entered once on the issue and copied onto each of its articles when the site is built. The tab IDs are in `sheets/source.json`. FIAF subject and corporate-name lists are in `data/fiaf/`, and the list of indexers is in `data/indexers.csv`.

The words matter on the site: an article is **catalogued** when it has a record, and **indexed** when it also has subject headings.

## Cataloguing standards

- **FIAF P.I.P. Indexing Rules and FIAFCat Procedures v1.4 (2016).** Record layout (Source, Page, Author, Title, Nature 1 and 2, Abstract, headings), Nature codes, and the forms of headings.
- **FIAF country codes**, not ISO: `JA` is Japan, `SP` Spain, `CN` Canada, `PH` the Philippines. The list is the Countries tab.
- **Headings.** Persons and corporate bodies are stored as `HEADING (F Film)`; films as `TITLE (CC, Director, Year)`, e.g. `INSIANG (PH, Lino Brocka, 1976)`. Subjects come from the FIAF General Subjects list (1,770 headings) and corporate names from the FIAF Corporate Names list (997), plus local additions marked `source = UPFI local`.
- **Outside authorities.** The article form looks names up in the Library of Congress name authorities (id.loc.gov) and films in Wikidata, and converts results to FIAF form before they are added.
- **LCSH.** An optional `lcsh_subject` field holds Library of Congress Subject Headings as LC writes them, `Heading--Subdivision--Subdivision`, several separated by `; `.
- **Article titles.** RDA sentence case, no trailing full stop added; a section name and the article's own title are joined as `Section. Title`; film titles inside a title are italicised and keep their own capitalisation. Details are under [UPFI local rules](#upfi-local-rules).

## Staff sign-in and roles

Staff sign in at `/sign-in.html` with a Google account. The Apps Script checks the sign-in with Google, then looks the email up in its staff list, which is kept in the script's properties (not in the Sheet, which anyone with the link can view). A sign-in lasts 14 days in that browser.

| Role | Can |
| --- | --- |
| **indexer** | use the cataloguing forms: new and edited records, batch articles, covers, LoC and Wikidata lookups, checking |
| **admin** | everything an indexer can, plus **Access requests** and the **Staff** tab (add, change and remove staff; turn off older keys) |

Visitors do not see the Catalogue menu link, the *Edit this record* buttons, or the Access requests and Staff tabs; they get a small *Staff sign in* link in the footer. Hiding these is for tidiness only: the script checks the sign-in and role on every call. Older cataloguer keys still sign in as indexers until an admin turns keys off. `assets/js/staff-session.js` handles the session in the browser. Setup steps are in [apps-script/README.md](apps-script/README.md#staff-sign-in).

## Cataloguing tools

The same forms run in two places: on the website's Catalogue page, and inside the Sheet from the **UPFI Index** menu. Both write to the Sheet. `catalogue.html` is generated from `apps-script/Form.html` by `scripts/build_catalogue_page.py`.

The page's tabs come in two rows: first the kind of work (**Magazines**, **News clippings**, and **Administration** for those who can open it), then the tabs of that group. They are written once, in `_includes/staff-tabs.html`, for `catalogue.html`, `requests.html` and `staff.html`.

| Catalogue tab | What it does |
| --- | --- |
| **New magazine** | Adds a Periodicals row; warns when a similar title exists |
| **New issue** | Adds an Issues row under a magazine. First choose the **collection** (it sets the number series `UPFI-TCC-PER-` or `UPFI-PER-`, the source and the shelf location) and the **number of copies**. Then the source heading, such as *Asian Trash Cinema, Vol. 2, no. 3 (March 1995)*, double months (*July-Aug*) and an optional cover. If the issue is already in the index, a warning shows the existing record and offers **Add copies to …** instead of saving a second record (`addIssueCopies` in `Code.gs`); Save stays blocked while the warning is open |
| **New article** | The FIAF record layout, with a search box over each authority list (finds *use for* terms, shows broader and related terms and scope notes), LoC and Wikidata lookups, the LCSH builder, and a sentence-case hint under the title. A heading not on the list can be proposed and is added marked *to be checked* |
| **Add batch articles** | Pick an issue once, then fill or paste an editable table of rows (title, creator, pages, Nature 1, up to two Nature 2 headings, abstract, language). Choosing an issue also loads its existing articles for editing |
| **Issue covers** | Upload a cover photo or scan (stored in a Google Drive folder) or paste a web address |
| **Edit a record** | Find a magazine, issue or article and correct it. Renaming a magazine or editing an issue updates the source heading and holdings of everything under it. An issue's **Held in** rows (a tick and a number of copies for each collection) set its collections and copies. Magazine, issue and article pages show signed-in staff an *Edit this record* button |
| **New clipping**, **Edit a clipping** | Under *News clippings*: the UPFI Newsclippings form and its finder |
| **Access requests**, **Staff** | Under *Administration*. See below; admins only (access requests also open for named staff) |

The Sheet's menu also has **Import FIAF authority lists**, **Import draft articles (Crossref, web)** and **Add ticked drafts to Articles…**, plus the set-up items for checking, staff sign-in and access requests. The full menu is described in [apps-script/README.md](apps-script/README.md).

## Checking and edit history

- The forms write the record's `indexing_history`. A new record gets `(Created; name)`. Adding subject headings, in the same save or later, adds `(Indexed; name)`. Any other change adds `(Edited; name)`, and a save that changes nothing adds nothing. Typing in the Sheet adds `(Edited in the Sheet; name)` once per row per day, using the name each indexer sets under **My name for Sheet edits…**.
- **Checking.** Picking a name in the Articles tab's **Checked by** column fills **Date checked** and adds `(Checked; name)` to the history; clearing it adds `(Check removed)`. In the forms, an article's edit view has a Checking section, an issue's edit view shows how many of its articles are checked and offers **Mark unchecked articles as checked**, and the Edit finder ticks checked articles. An issue's status is worked out from its articles (`scripts/checking.py`). Past "Entry Checked" history notes count as checks.
- New headings proposed from the form carry a *to be checked* note and `source = UPFI local`, so a checker can filter for them in the authority tabs.

## Access requests

Visitors ask to consult periodicals in the reading room at `/request-access.html`. Issue and article pages have **Add to request list**; the list (kept in the browser) is sent as one request. No sign-in is needed. The script saves each request to a separate, private spreadsheet with a number such as `AR-20261215-001` and emails `upfi.research.upd@up.edu.ph` and `upfi.archives.upd@up.edu.ph` with Reply-to set to the requester. UPFI and other UP System users must give a UP student or employee number.

Admins (and staff named under *Access request staff…*) manage requests at `/requests.html`: status New, Approved, Scheduled, Done or Declined, visit date, time and note, and **Save and email requester**. Requests are refused for weekends and for dates less than two working days ahead. The About page promises that they are deleted after six months. Nothing in the script does this, so an admin has to delete the old rows by hand. Setup is in [apps-script/README.md](apps-script/README.md#access-requests).

## Publishing: the sync and its checks

The **Sync from Google Sheet** Action (`.github/workflows/sync-from-sheet.yml`) is scheduled hourly at :17, though GitHub usually runs it only a few times a day. To publish straight away, run it from the **Actions** tab. Each run:

1. downloads the Sheet's tabs into `sheets/` (`pull_sheet.py`); the Sheet must stay shared as *Anyone with the link: Viewer*;
2. checks them against FIAF and UPFI rules (`validate.py`). **Errors stop the run** and are listed in the run summary; warnings are a to-do list;
3. makes web copies of new covers and page scans (`make_web_images.py --pages`);
4. writes the title-case review list (`title_case.py`);
5. rebuilds the site data and pages (`build_site_data.py`), commits, and GitHub Pages publishes the site.

**Build time.** GitHub Pages stops a build at about 10 minutes, so the parts shared by every page (head, masthead, menu, footer) are built once and reused with `include_cached` in `_layouts/default.html`. If you add something to them that differs from page to page, pass it as a parameter there, or every page will show the first page's value.

Generated files (`_data/upfifilmperiodical-index.csv`, `_data/*-stats.json`, `magazines/`, `issues/`, `articles/`, `indexes/`, `clippings/`, `assets/data/`, `catalogue.html`) are rebuilt by scripts. **Edit the Sheet (or `Form.html`), not these files.**

## UPFI Newsclippings

Newspaper clippings are a separate collection beside the periodical index, in the same Sheet and on the same site (`/clippings/`). They share the authority lists, so one search or Browse covers magazines and clippings, but they have their own tabs, rules and figures.

**How the clippings are held.** Clippings are kept in Vertical File folders, one per film, numbered like `VF0675` ("1982 - Cain at Abel - Lino Brocka"). Each mount sheet in a folder is scanned to one file (`VF0675-01.pdf`, `VF0675-02.pdf`, …). A clipping's ID is the folder and sheet: `VF0675-07`. Add a letter only when one sheet holds two clippings (`VF0712-03a`, `VF0712-03b`).

| Sheet tab | File | One row per |
| --- | --- | --- |
| Vertical Files | `sheets/clippings/vertical_files.csv` | folder (`vf_number`, folder title, film heading, number of sheets, scanned or not) |
| Newspapers | `sheets/clippings/newspapers.csv` | newspaper title, with earlier and later titles (for example *Bulletin Today*, later *Manila Bulletin*). "Newspaper not identified" is always available |
| Clipping types | `sheets/clippings/clipping_types.csv` | type code and label (Article, News item, Column, Review, Photo with caption, Advertisement, …) |
| Clippings | `sheets/clippings/clippings.csv` | clipping (added with the *New clipping* form): newspaper, date, page(s), headline, creator, type, language, the same heading columns as Articles, abstract, scan file, condition, history, `checked_by`, `date_checked` |

**Cataloguing rules in short.** Take the newspaper, date and page from the dateline strip pasted above the clipping. If the page is cut off, enter `[n.p.]` and say so under Condition. If there is no date, leave `date` blank and say what is known in `date_note` (for example "[1982] from pencil note on mount"). Movie poster or ad cut-outs are type Advertisement, headline "Film title [film advertisement]", creator Unsigned, always with the film heading. Language is `eng`, `fil`, or `fil; eng` for Taglish.

**Checking and publishing.** A clipping appears on the site only once it is checked (the same `checked_by` / `date_checked` columns as Articles) and has no errors. `validate.py` lists clipping errors and warnings in its report, but they never stop the sync: a clipping with an error just stays off the site until it is fixed. To look at unchecked clippings on your own computer, build with `CLIPPINGS_PREVIEW=1 python3 scripts/build_clippings.py` and do not commit the result.

**Finding a folder.** Once more than 12 folders are published, the clippings home becomes a finder (`assets/js/clip-finder.js`). Readers choose All, Films, Personalities, Organisations, Subjects or Newspapers. The headings come from the clippings themselves (and from the folder's own row), so a person indexed in one clipping can be found even without a folder of their own; choosing a heading shows every folder that holds it. The search box suggests folders and headings, labelled by kind, and allows small misspellings. It also takes a Vertical File code, however it is typed (`VF0675`, `vf 675`, `0675`, `675`), or one sheet (`VF0675-07`). There are decade and A–Z buttons, sorting, and a cover or list view, 24 folders at a time (30 on a desktop screen). A–Z order skips a leading *Ang*, *Ang mga*, *Mga*, *The*, *A* or *An*. Newspaper pages are grouped by year, with filters once they hold more than 12 clippings.

**What a folder is about.** A film folder's title is written "1982 - Cain at Abel - Lino Brocka", and its card shows the film, director and year from it. For a folder about a person, organisation or subject, the scripts also read three optional columns on the Vertical Files tab, named as on the Clippings tab: `biographical_heading`, `corporate_name_heading` and `subject`. The first heading filled in decides the kind. These columns are not in the Sheet yet; without them such a folder still appears under All with its title as written.

**Scans and thumbnails.** The site shows only a small thumbnail of each clipping, with a faint UPFI logo in the lower-right corner. Full scans are for face-to-face viewing in the reading room only, are not sent to readers, and are **never committed** here, because this repository is public. The usual way in is the **Scan** field of the clipping form: choose the PDF or image of the mount sheet and the form makes the watermarked thumbnail in the browser, saves it to the Drive folder *UPFI Newsclippings - thumbnails* (shared by link, so the sync can copy it) and, if ticked, saves the full scan to *UPFI Newsclippings - full scans (private)* (not shared). The thumbnail's address goes in the Clippings tab's `thumbnail` column, and each sync copies new ones into `objects/web/clippings/` (`make_clipping_thumbs.py --from-sheet`). For a whole folder of scans at once, unzip them on your computer and run:

```
python3 scripts/make_clipping_thumbs.py "path/to/1982 - Cain at Abel - Lino Brocka - VF0675"
```

It reads PDF, JPG, PNG or TIFF scans (PDFs need `pdftoppm` from poppler) and writes `objects/web/clippings/VF0675-01.webp` and so on. Commit those files only. The watermark settings (`STYLE`, `LOGO_SIZE`, `OPACITY`) are at the top of the script.

**Cataloguing in the Sheet.** The four tabs are in the cataloguing Sheet (Clippings, Vertical Files, Newspapers, Clipping types) and the hourly sync pulls them like the others. Add clippings with **UPFI Index → New clipping…** in the Sheet, or the *New clipping* tab on the Catalogue page. The form works out the clipping ID from the folder and sheet, suggests the next sheet number, and offers the folder's film heading. A new folder or newspaper can be added from the form. **Edit a clipping…** (or the *Edit a clipping* tab) lists the clippings by folder, with a "Not yet checked" filter. Its edit view has the same **Checked by** / **Date checked** fields as articles, and picking a name in the Clippings tab's Checked by column does the same. **Set up clipping tabs (dropdowns)** remakes any missing tab and refreshes the dropdowns. The Sheet and this repository can be viewed by anyone with the link, so unchecked clipping records can be seen there even though the site hides them.

## Images

Covers and article page scans are served from small WebP copies in `objects/web/`: covers about 50 KB each (787 covers, about 41 MB instead of 328 MB), page scans about 160 KB each (1,245 scans, about 195 MB). `scripts/make_web_images.py` makes them from the scans in the live repository, and the sync makes copies of new scans automatically. `build_site_data.py` uses the web copy wherever one exists; the Sheet keeps the original links. Full-resolution master scans are kept outside GitHub. Covers are fitted inside 600 × 850 pixels and page scans inside 1400 × 1400 (`COVER_BOX` and `PAGE_BOX` at the top of the script).

## Scripts and GitHub Actions

| Script | What it does |
| --- | --- |
| `scripts/pull_sheet.py` | Downloads the Sheet's tabs into `sheets/` |
| `scripts/validate.py` | Checks the tabs against FIAF and UPFI rules. Errors block publishing; warnings are a to-do list |
| `scripts/build_site_data.py` | Builds the site data and all generated pages (calls `build_pages`, `build_articles`, `build_browse`, `build_heading_index`) |
| `scripts/title_case.py` | Finds Title Case article titles and suggests sentence case (`drafts/title-case-review.csv`) |
| `scripts/checking.py` | Works out which articles and issues have been checked |
| `scripts/make_web_images.py` | Makes web-size WebP copies of covers, and with `--pages` of article page scans |
| `scripts/build_clippings.py`, `scripts/clippings_rules.py` | Build the UPFI Newsclippings pages (checked clippings only) and check the clipping tabs |
| `scripts/make_clipping_thumbs.py` | Makes the watermarked clipping thumbnails from a Vertical File folder's scans |
| `scripts/build_catalogue_page.py` | Builds `catalogue.html` from `apps-script/Form.html` |
| `scripts/fetch_crossref_drafts.py`, `scripts/fetch_web_drafts.py` | Draft article lists for uncatalogued issues from Crossref and publishers' sites |
| `scripts/sync_other_sheet.py` | Copies the sandbox's records into the Other Sheet and ticks MONITORING (see below) |
| `scripts/migrate_legacy.py` | One-time conversion from the live site's single CSV (see `migration-report.md`) |

| Action | When | What it does |
| --- | --- | --- |
| **Sync from Google Sheet** | hourly, or by hand | the publishing run above |
| **Validate index** | every change to `sheets/` or `scripts/` | runs `validate.py` |
| **Draft articles from Crossref** | by hand | writes `drafts/crossref-articles.csv` |
| **Draft articles from the web** | by hand | writes `drafts/web-articles.csv` (HKFA Newsletter, BOMB, Internet Archive scans) |
| **Sync to the Other Sheet** | after each successful sync, or by hand | updates the Other Sheet and its MONITORING tab (`sync_other_sheet.py`) |

### Syncing to the Other Sheet

The *Other Sheet* is the updated copy of UPFI's working file, in the legacy one-tab layout. The **Sync to the Other Sheet** Action keeps it in step with the sandbox:

- Records are matched by `identifier` (issues) and `article_identifier` (articles). Changed cataloguing fields are written into the existing row and the changed cells turn **yellow**. The Other Sheet keeps its own `objectid`, `originalorder`, `filename`, `link` and `month`.
- New articles are inserted under their issue, coloured **green**, with the next free `objectid` and the contents formula in the unnamed column after `pages`. New issues go at the bottom with their articles.
- **MONITORING:** each issue that has articles gets *Cataloged?* ticked, *Date Cataloged* (first history entry), *Cataloged by* ("Mendizabal, A.") and *No* = 1, and A:O turns yellow. Rows already ticked, and *Checked?* / *Indexed?*, are never touched.
- Nothing is deleted. Every change is logged on the *Sandbox changes* tab, and the full list is attached to the run as `other-sheet-changes.csv`.
- A run that would change more than 300 cells or rows writes nothing and fails, so a bad pull can't rewrite the Sheet. Run it by hand with *Allow a large sync* ticked once you have checked the preview.

**Setup (once).** In the Google Cloud project used for staff sign-in: enable the *Google Sheets API*; under *IAM & Admin → Service accounts* create a service account (no roles needed), then *Keys → Add key → JSON*. In GitHub, *Settings → Secrets and variables → Actions → New repository secret*, name `OTHER_SHEET_SERVICE_ACCOUNT`, paste the whole JSON file. Share the Other Sheet with the service account's e-mail (`…@….iam.gserviceaccount.com`) as **Editor**. Then *Actions → Sync to the Other Sheet → Run workflow* (with *Preview only* ticked) to see what it would change.

## Setting up and deploying

**Build the site locally**

```sh
bundle install
python3 scripts/build_site_data.py   # after changing sheets/ or the scripts
bundle exec jekyll serve
```

A full build takes two to three minutes because the site has over 14,000 article pages. On a slower computer it can take longer.

**GitHub Pages.** Pages publishes from `main` (root). Under *Settings → Actions → General*, workflow permissions must be *Read and write* so the sync can commit.

**Apps Script (once).** In the workbook, *Extensions → Apps Script*: paste `apps-script/Code.gs` and an HTML file named `Form` from `apps-script/Form.html`, reload, and run **UPFI Index → Import FIAF authority lists**. Then *Deploy → New deployment → Web app* (Execute as: Me; Who has access: Anyone) and put the `/exec` URL in `_config.yml` as `cataloguer-api`. After any change to `Code.gs`, publish with *Manage deployments → Edit → New version* so the URL stays the same.

**Staff sign-in (once).** Create a Google Cloud OAuth client (Web application, origin `https://mrlessegers.github.io`), run **Set up staff sign-in (Google)…**, add yourself as admin, and publish a new version.

**Access requests (once).** Run **Set up access requests**, allow email and spreadsheet permissions, and publish a new version.

Step-by-step instructions for all three are in [apps-script/README.md](apps-script/README.md). To run a copy of the index somewhere else, see the next section.

## Looking after the site

**Accounts.** The Google account that owns the Sheet and its script, and the GitHub account that owns this repository, control everything. Use 2-step verification on both. Give a second trusted person access to each, so that the index does not depend on one person.

**What must stay private**

| Item | Where it is kept |
| --- | --- |
| Staff list, sign-in settings, old cataloguer keys | The script's properties |
| Access requests, with names, emails and ID numbers | A separate private spreadsheet. Share it only with reading-room staff |
| Full clipping scans | A private Google Drive folder. Never put them in this repository |
| The key used by the Other Sheet sync | The GitHub secret `OTHER_SHEET_SERVICE_ACCOUNT` |

This repository and the cataloguing Sheet can be read by anyone with the link, so never put personal details, passwords or keys in either. That includes unchecked clippings: the site hides them, but the Sheet and repository do not.

**Regular checks**

| How often | What to do |
| --- | --- |
| Weekly | Look at the [sync runs](https://github.com/mrlessegers/periodicals-sandbox/actions/workflows/sync-from-sheet.yml). A red cross means new records are not reaching the site |
| Monthly | Delete access requests older than six months, as the About page promises. Remove staff accounts that are no longer needed |
| Before adding many folders or scans | Check the size of the site. GitHub Pages allows 1 GB, and it was about 610 MB in December 2026 |
| Yearly | Make a dated copy of the Sheet (*File → Make a copy*) and keep it somewhere else |

**Backups.** The Sheet has its own version history, and every sync leaves a full CSV copy in this repository's history. The access requests, full clipping scans and uploaded covers exist only in Google Drive.

## Troubleshooting

| Problem | Likely cause and fix |
| --- | --- |
| New records do not appear | The sync has not run yet, or it found an error. Open the latest [sync run](https://github.com/mrlessegers/periodicals-sandbox/actions/workflows/sync-from-sheet.yml) and read its summary |
| The sync says Google did not return CSV | The Sheet is no longer shared as *Anyone with the link: Viewer* |
| The sync works but the site does not change | Open the **Actions** tab and look at *pages build and deployment*. A mistake in a template or in `_config.yml` stops the build. Revert the last change |
| A change shows on one page's head, menu or footer and then on all of them | Those parts are built once and reused. See *Build time* under [Publishing](#publishing-the-sync-and-its-checks) |
| The website's form has a field that the Sheet's form lacks | The Sheet has an older copy of `Form.html`. Paste in the new one |
| A form on the website refuses to save, or says "Unknown request" | The web app is running an older `Code.gs`. Publish a *New version* |
| Nobody can sign in with Google | The site's address is missing from the OAuth client's *Authorized JavaScript origins*, or the client ID was not saved in the script |
| A clipping is not on the site | It has no name under `checked_by`, or the sync report lists an error for it |
| The Other Sheet did not update | The change was larger than 300 cells. Run that Action by hand with *Allow a large sync* ticked, after reading the preview |
| Access request emails do not arrive | Check the spam folder first. The `log` column of the private requests spreadsheet says whether the email was sent |

## Replicating or copying this setup

Everything needed to run another copy of the index is in this repository and the Google Sheet. A copy can be the same index under a new owner (for example moving it to the UPFI GitHub organisation), or a fresh, empty index for another archive or collection. Nothing needs a paid service: GitHub Pages, GitHub Actions, Google Sheets and Apps Script are all free at this size.

```mermaid
flowchart LR
    S1["1. Copy the repository"] --> S2["2. Turn on Pages<br/>and Actions"]
    S2 --> S3["3. Copy the Google Sheet<br/>(the script comes with it)"]
    S3 --> S4["4. Point the repo at<br/>the new Sheet"]
    S4 --> S5["5. Change the hardcoded<br/>addresses"]
    S5 --> S6["6. Deploy the script<br/>as a web app"]
    S6 --> S7["7. Staff sign-in and<br/>access requests"]
    S7 --> S8["8. Run the sync<br/>and check the site"]
```

**1. Copy the repository.** Either transfer it (*Settings → General → Transfer ownership*, which keeps history, issues and pull requests, and GitHub redirects the old address), or make a new repository and push a copy:

```sh
git clone https://github.com/mrlessegers/periodicals-sandbox.git
cd periodicals-sandbox
git remote set-url origin https://github.com/NEW-OWNER/NEW-NAME.git
git push -u origin main
```

A GitHub *fork* also works, but forks of public repositories must stay public and do not run scheduled Actions until you turn them on. The repository is about 280 MB to download. The published site was about 610 MB in December 2026, and GitHub Pages sites must stay under 1 GB.

**2. Turn on GitHub Pages and Actions.** In the new repository:

- *Settings → Pages*: Source *Deploy from a branch*, branch `main`, folder `/ (root)`.
- *Settings → Actions → General*: allow Actions, and set *Workflow permissions* to **Read and write**, so the sync can commit the rebuilt pages.
- On the *Actions* tab, enable workflows if GitHub asks (it does for forks and copied repositories).

**3. Copy the Google Sheet.** Open the cataloguing workbook and use *File → Make a copy*. The copy includes the bound Apps Script (`Code.gs` and `Form`), but not the script's stored settings: staff list, Google client ID, cataloguer keys, the access-requests spreadsheet and the covers folder all start empty in the copy. Then:

- Share the copy as **Anyone with the link: Viewer** (the sync reads it without signing in).
- For a **fresh, empty index**, delete the data rows (keep the header row) in **Periodicals**, **Issues**, **Articles** and **Draft articles**, and keep the authority tabs (Countries, Nature 1, Nature 2, Subjects, Corporate bodies). Clear Persons, Films and TV titles too if the new index should build its own lists. If you start from a blank workbook instead, the tabs and column headings must match the CSV headers in `sheets/`, and **UPFI Index → Import FIAF authority lists** fills Subjects and Corporate bodies.

**4. Point the repository at the new Sheet.** In `sheets/source.json`, set `spreadsheet_id` (the long id in the Sheet's address) and the `gid` of each tab (the number after `#gid=` when the tab is open). For a fresh index, also empty `sheets/*.csv` down to their header rows, or just run the sync, which overwrites them.

**5. Change the hardcoded addresses.** These are the only places that name this repository, its site or UPFI's inboxes:

| File | Setting | Change to |
| --- | --- | --- |
| `apps-script/Code.gs` | `FIAF_BASE`, `DRAFT_BASE` | `https://raw.githubusercontent.com/NEW-OWNER/NEW-NAME/main/…` |
| `apps-script/Code.gs` | `SITE_URL` | the new site address (used in the staff email link) |
| `apps-script/Code.gs` | `REQUEST_INBOXES` | the email addresses that should receive access requests |
| `apps-script/Form.html` | `TC_URL` | `https://raw.githubusercontent.com/NEW-OWNER/NEW-NAME/main/assets/data/title-case.json`, then run `python3 scripts/build_catalogue_page.py` |
| `apps-script/Form.html` | `CLIP_LOGO`, `CLIP_WEB` | the same `raw.githubusercontent.com` address in the clipping form (logo for the watermark, current thumbnails). Do this together with `TC_URL` |
| `_config.yml` | `title`, `tagline`, `description`, `author`, `organization-name`, `organization-link`, `source-code` | the new collection's details |
| `_config.yml` | `noindex` | `false` once the site should appear in search engines |
| `scripts/fetch_crossref_drafts.py`, `scripts/fetch_web_drafts.py` | `User-Agent` | the new repository address |
| `pages/about.md`, `README.md`, `docs/` | text | the new collection, contacts and credits |
| `assets/img/` | logo and favicon | the new organisation's logo |

The generated pages, the cover links and `scripts/make_web_images.py` work out the site address from the repository name, so they update on the next sync. `make_web_images.py` copies covers and page scans from the live UPFI repository (`LIVE_PREFIX`); a new archive with its own scans should either put them in its own repository and change `LIVE_PREFIX`, or upload covers through the **Issue covers** tab, which stores them in Google Drive.

**6. Deploy the script as a web app.** In the copied Sheet, open *Extensions → Apps Script*, paste the edited `Code.gs` (and `Form.html` if you changed it), save, reload the Sheet and allow the permissions when asked. Then *Deploy → New deployment → Web app* (Execute as: **Me**, Who has access: **Anyone**), copy the `/exec` URL and set it as `cataloguer-api` in `_config.yml`. Emails and Drive files belong to whichever Google account deploys the script, so use an institutional account rather than a personal one.

**7. Staff sign-in and access requests.** Make a Google Cloud OAuth client (*Web application*) whose *Authorized JavaScript origins* list the new site's origin (for example `https://new-owner.github.io`), publish the consent screen as *External*, then run **UPFI Index → Set up staff sign-in (Google)…**, paste the client ID and add yourself as admin. Run **Set up access requests** to make the new private Requests spreadsheet. Publish a new version of the deployment after each change to the script (*Manage deployments → Edit → New version*). Staff sign in again at the new address: sign-ins and the browser request list are stored per site. Old cataloguer keys do not carry over; add staff accounts from the **Staff** tab instead. The full steps are in [apps-script/README.md](apps-script/README.md).

**8. Run the sync and check.** Run **Sync from Google Sheet** from the *Actions* tab. If `validate.py` reports errors, fix them in the Sheet and run it again. When it passes, open the site, sign in, save a test record from the Catalogue page, run the sync again and check the record appears. Then send a test access request and check both inboxes.

**Moving the existing UPFI index** (rather than starting a new one) needs only steps 1, 2, 5, 6 and 7: keep the same Sheet, update the addresses, paste the new `Code.gs`, publish a new version, add the new origin to the existing OAuth client, and tell indexers to sign in again at the new address.

## Repository layout

| Path | What is in it |
| --- | --- |
| `sheets/` | CSV copy of each Sheet tab (`authorities/` for the heading lists) |
| `scripts/` | build, check, image and draft scripts |
| `apps-script/` | `Code.gs` and `Form.html` for the Sheet and the Catalogue page |
| `_layouts/`, `_includes/`, `_sass/`, `assets/` | site templates, styles and JavaScript (`assets/js/`: `staff-session.js`, `request-list.js`, `clip-finder.js`, `heading-groups.js`) |
| `_data/` | site configuration CSVs and the generated data file |
| `pages/`, `index.md` | hand-written pages: About, Browse, Search, Request access, home |
| `magazines/`, `issues/`, `articles/`, `indexes/`, `clippings/` | generated pages |
| `catalogue.html`, `requests.html`, `staff.html`, `sign-in.html` | staff pages |
| `objects/web/` | web-size covers, page scans and clipping thumbnails |
| `data/` | FIAF authority lists and the indexers list |
| `drafts/` | draft article lists and the title-case review |
| `docs/` | the [Manual of Operations](docs/manual-of-operations.md), the [Handoff](docs/handoff.md) and CollectionBuilder's notes. Not published on the site |
| `SANDBOX.md` | short early description of the sandbox, now covered by this README |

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
