# Cataloguing forms

The same forms work in two places:

- **On the website**, at `/catalogue.html` (the *Catalogue* link in the menu). Cataloguers paste their key once and add magazines, issues and articles there.
- **Inside the Google Sheet**, from the **UPFI Index** menu.

In both places the records are written to the Google Sheet, and the hourly *Sync from Google Sheet* Action puts them on the public pages. There is no server: the website talks to the Sheet's own script, published as a Google web app.

`Code.gs` and `Form.html` add this **UPFI Index** menu to the cataloguing workbook:

| Menu item | What it does |
|---|---|
| New magazine… | Adds a row to **Periodicals**. Warns when a similar title is already there. |
| New issue… | Adds a row to **Issues** under a chosen magazine. Fills the next `UPFI-TCC-PER-NNNNN` identifier and `objectid`, builds the source heading (e.g. *Asian Trash Cinema, Vol. 2, no. 3 (March 1995)*), and copies holdings (collection, location, access, rights) from the magazine's latest issue. |
| New article… | Adds a row to **Articles** under a chosen issue, laid out like the FIAF/iScientia record: Source, Page, Author, Title, Nature 1 and 2, Abstract, Biographical, Corporate name, Film, TV and Subject headings. Each heading field is a search box over its authority tab. It also finds *use for* terms ("fifties" → 1950s IN FILMS) and shows broader terms, related terms and scope notes. A heading that is not on the list can be proposed in the correct form. It is added to the authority tab marked *to be checked*. |
| (in the article form) Outside lookups | The Biographical and Corporate name pickers offer **Search the Library of Congress name authorities** (id.loc.gov). The Film and TV pickers offer **Search Wikidata**. Results are converted to FIAF form: LoC "Brocka, Lino, 1939-1991" becomes BROCKA, LINO (F Film). Wikidata's countries of origin become FIAF codes (e.g. INSIANG (PH, Lino Brocka, 1976)), and a country without a FIAF match is flagged. Choosing a result opens the "add heading" form pre-filled, so it can be corrected before it is added. The heading is saved to the authority tab marked "to be checked", with the LoC or Wikidata source in its note. The Sheet's script makes these calls (UrlFetchApp), so they need a cataloguer key on the website. |
| (in the article form) LC subject heading | A separate field for Library of Congress Subject Headings, beside the FIAF subjects. Pick a main heading (LCSH topic, or an LC place name), then add topical, geographic, form or chronological subdivisions one at a time, each searched in id.loc.gov. "LoC headings that begin with…" lists established LCSH strings that start with what you have built (e.g. Motion pictures--Philippines--History), and the subdivisions already used after it in this index are offered as one-click buttons. A place such as "Manila (Philippines)" used as a subdivision is entered as --Philippines--Manila. Text not found at LoC can be used as typed (shown with a dashed border). Saved in the Articles tab column **lcsh_subject** as LC writes it, "Heading--Subdivision--Subdivision", several separated by "; ". The column is added automatically if it is missing. |
| Edit a record… | Find a magazine, issue or article and open it in the same form to correct it. Saving changes only the fields shown and adds "(Edited; name)" to the record's indexing history. Renaming a magazine also updates the source heading of its issues and articles. Editing an issue updates its articles' source heading and holdings. An article cannot be moved to another issue here. On the website the same finder is the *Edit a record* tab. Each magazine, issue and article page also shows an **Edit this record** button in browsers that hold a cataloguer key. |
| Change an issue cover… | Pick a magazine and issue, then upload a photo or scan of the cover (or paste a web address). The New issue form has the same upload button. Uploads go to a Google Drive folder, *UPFI Periodical Index - issue covers*, in the script owner's Drive. Each file is shared as *anyone with the link can view* so the website can show it. |
| Add a cataloguer key… / Cataloguer keys… | Make a key for an indexer, or list and revoke keys. Keys are stored hashed in the script's properties, not in the Sheet, because the Sheet is shared for viewing. |
| Set up checking (columns, dropdown, past checks) | Adds **checked_by** and **date_checked** to the **Articles** tab, puts a dropdown of indexers (A. Mendizabal, A. Aquino, K.C. Rodrin, plus anyone with a cataloguer key) on Checked by, and fills both columns from the 1,874 "Entry Checked" entries already in the indexing history. It also standardises older spellings of indexers' names in the history (K. Rodrin becomes K.C. Rodrin, 670 articles). Run it once after pasting this version. From then on, **picking a name in Checked by** fills Date checked with today and adds "(Checked; name)" to the history; clearing it adds "(Check removed)". In the forms, an article's edit view has a **Checking** section (Checked by, Date checked), an issue's edit view shows how many of its articles are checked and has **Mark unchecked articles as checked**, and the Edit finder shows a ✓ beside checked articles. |
| My name for Sheet edits… | Google only tells the script who is editing when everyone signs in with accounts from the same Google Workspace, so each indexer sets their own name here once (it is stored for them only). Typing or pasting in the Articles or Issues tab then adds "(Edited in the Sheet; name)" to that row's history, once per row per day. Saves from the forms add "(Edited; name)" only when something actually changed; on the website the name comes from the cataloguer key. |
| Import FIAF authority lists | Merges the FIAF General Subjects list (1,770 headings) and FIAF Corporate Names list (997 headings) from `data/fiaf/` into the **Subjects** and **Corporate bodies** tabs. Headings already in the tabs are kept. Run it once after this branch is merged. |
| Import draft articles (Crossref, web) / Add ticked drafts to Articles… | For issues with no article records yet. Two GitHub Actions (Actions tab → Run workflow) write the drafts: **Draft articles from Crossref** looks each issue up in Crossref and writes `drafts/crossref-articles.csv` (title, authors as "Surname, Forename", pages in FIAF form, DOI); **Draft articles from the web** writes `drafts/web-articles.csv` from the Hong Kong Film Archive's Newsletter pages (titles under their section, start page found in the issue PDF; add authors), BOMB's website (every piece with its author and kind, no pages) and from Internet Archive scans of American Cinematographer, American Film and a few others (title and start page from the contents page; `check_url` opens the article in the scan; add the last page and the author). **Import draft articles** loads new drafts into a **Draft articles** tab, keeping rows already there. Check each row against the magazine, choose its Nature 1 heading, tick **add**, then **Add ticked drafts to Articles…** creates the article records (next article numbers in each issue, history "Created from <source>; name", DOI link as the online copy) and removes them from the drafts tab. Crossref only has magazines whose publisher (or JSTOR) registers DOIs, mostly scholarly journals; the Action's summary lists what it found for each magazine. |


## Install (once, about 3 minutes)

1. Open the workbook, then **Extensions → Apps Script**.
2. Replace the contents of `Code.gs` with [`Code.gs`](Code.gs).
3. **+ → HTML**, name it `Form` (exactly), and paste [`Form.html`](Form.html).
4. Save, close the script tab and reload the workbook. The **UPFI Index** menu appears after a few seconds.
5. The first time you use a menu item, Google asks you to authorize the script (it only touches this spreadsheet, plus a read of the FIAF lists from GitHub for the import).
6. Run **UPFI Index → Import FIAF authority lists**.

## Connect the website (once, about 5 minutes)

1. In the Apps Script editor, click **Deploy → New deployment**. Click the gear icon, choose **Web app**, and set:
   - *Execute as:* **Me**
   - *Who has access:* **Anyone**
2. Click **Deploy**, authorize, and copy the **Web app URL** (it ends in `/exec`).
3. In the repo, set it in `_config.yml`: `cataloguer-api: "https://script.google.com/macros/s/…/exec"`.
4. In the Sheet, use **UPFI Index → Add a cataloguer key…** for each indexer, and send them their key.

*Who has access: Anyone* is needed so the website can reach the script. Anyone can read the form data, which is the same public index. Every save is refused without a valid key, and each record's indexing history shows whose key saved it.

After you change `Code.gs`, re-authorize when asked (the cover upload needs Google Drive access), then publish the change with **Deploy → Manage deployments → Edit (pencil) → Version: New version → Deploy**. This keeps the same URL.

After you change `Form.html`, run `python3 scripts/build_catalogue_page.py` to regenerate the website's copy.

The workbook must stay shared as *Anyone with the link: Viewer* so the sync Action can read it.

## Notes

- Saves take a script lock, so two indexers saving at the same moment do not get the same identifier.
- Persons and corporate bodies are stored as `HEADING (F Film)`, and films as `TITLE (CC, Director, Year)` with FIAF country codes. This matches the existing data.
- New headings carry the note "Added from the article form … to be checked" and `source = UPFI local`, so a checker can filter for them.
- `data/fiaf/*.csv` is generated from the FIAF .docx lists (preferred terms, UF/BT/RT, scope notes).
