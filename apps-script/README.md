# Cataloguing forms (Google Sheet)

`Code.gs` and `Form.html` add an **UPFI Index** menu to the cataloguing workbook:

| Menu item | What it does |
|---|---|
| New magazine… | Adds a row to **Periodicals**. Warns when a similar title is already there. |
| New issue… | Adds a row to **Issues** under a chosen magazine. Fills the next `UPFI-TCC-PER-NNNNN` identifier and `objectid`, builds the source heading (e.g. *Asian Trash Cinema, Vol. 2, no. 3 (March 1995)*), and copies holdings (collection, location, access, rights) from the magazine's latest issue. |
| New article… | Adds a row to **Articles** under a chosen issue, laid out like the FIAF/iScientia record: Source, Page, Author, Title, Nature 1 and 2, Abstract, Biographical, Corporate name, Film, TV and Subject headings. Each heading field is a search box over its authority tab. It also finds *use for* terms ("fifties" → 1950s IN FILMS) and shows broader terms, related terms and scope notes. A heading that is not on the list can be proposed in the correct form. It is added to the authority tab marked *to be checked*. |
| Import FIAF authority lists | Merges the FIAF General Subjects list (1,770 headings) and FIAF Corporate Names list (997 headings) from `data/fiaf/` into the **Subjects** and **Corporate bodies** tabs. Headings already in the tabs are kept. Run it once after this branch is merged. |

All of this runs inside the spreadsheet. No server is involved. The daily *Sync from Google Sheet* Action then brings the new rows into the site.

## Install (once, about 3 minutes)

1. Open the workbook, then **Extensions → Apps Script**.
2. Replace the contents of `Code.gs` with [`Code.gs`](Code.gs).
3. **+ → HTML**, name it `Form` (exactly), and paste [`Form.html`](Form.html).
4. Save, close the script tab and reload the workbook. The **UPFI Index** menu appears after a few seconds.
5. The first time you use a menu item, Google asks you to authorize the script (it only touches this spreadsheet, plus a read of the FIAF lists from GitHub for the import).
6. Run **UPFI Index → Import FIAF authority lists**.

The workbook must stay shared as *Anyone with the link: Viewer* so the sync Action can read it.

## Notes

- Saves take a script lock, so two indexers saving at the same moment do not get the same identifier.
- Persons and corporate bodies are stored as `HEADING (F Film)`, and films as `TITLE (CC, Director, Year)` with FIAF country codes. This matches the existing data.
- New headings carry the note "Added from the article form … to be checked" and `source = UPFI local`, so a checker can filter for them.
- `data/fiaf/*.csv` is generated from the FIAF .docx lists (preferred terms, UF/BT/RT, scope notes).
