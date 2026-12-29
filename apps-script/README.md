# Cataloguing forms

The same forms work in two places:

- **On the website**, at `/catalogue.html` (the *Catalogue* link in the menu). Staff sign in with their Google account and add magazines, issues and articles there. The *Catalogue* link only shows in the menu for signed-in staff; everyone else sees a small *Staff sign in* link in the footer.
- **Inside the Google Sheet**, from the **UPFI Index** menu.

In both places the records are written to the Google Sheet, and the hourly *Sync from Google Sheet* Action puts them on the public pages. There is no server: the website talks to the Sheet's own script, published as a Google web app.

`Code.gs` and `Form.html` add this **UPFI Index** menu to the cataloguing workbook:

| Menu item | What it does |
|---|---|
| New magazine… | Adds a row to **Periodicals**. Warns when a similar title is already there. |
| New issue… | Adds a row to **Issues** under a chosen magazine. Fills the next `UPFI-TCC-PER-NNNNN` identifier and `objectid`, builds the source heading (e.g. *Asian Trash Cinema, Vol. 2, no. 3 (March 1995)*), and copies holdings (collection, location, access, rights) from the magazine's latest issue. |
| New article… | Adds a row to **Articles** under a chosen issue, laid out like the FIAF/iScientia record: Source, Page, Author, Title, Nature 1 and 2, Abstract, Biographical, Corporate name, Film, TV and Subject headings. Each heading field is a search box over its authority tab. It also finds *use for* terms ("fifties" → 1950s IN FILMS) and shows broader terms, related terms and scope notes. A heading that is not on the list can be proposed in the correct form. It is added to the authority tab marked *to be checked*. |
| (in the article form) Outside lookups | The Biographical and Corporate name pickers offer **Search the Library of Congress name authorities** (id.loc.gov). The Film and TV pickers offer **Search Wikidata**. Results are converted to FIAF form: LoC "Brocka, Lino, 1939-1991" becomes BROCKA, LINO (F Film). Wikidata's countries of origin become FIAF codes (e.g. INSIANG (PH, Lino Brocka, 1976)), and a country without a FIAF match is flagged. Choosing a result opens the "add heading" form pre-filled, so it can be corrected before it is added. The heading is saved to the authority tab marked "to be checked", with the LoC or Wikidata source in its note. The Sheet's script makes these calls (UrlFetchApp), so they need a staff sign-in on the website. |
| (in the article form) LC subject heading | A separate field for Library of Congress Subject Headings, beside the FIAF subjects. Pick a main heading (LCSH topic, or an LC place name), then add topical, geographic, form or chronological subdivisions one at a time, each searched in id.loc.gov. "LoC headings that begin with…" lists established LCSH strings that start with what you have built (e.g. Motion pictures--Philippines--History), and the subdivisions already used after it in this index are offered as one-click buttons. A place such as "Manila (Philippines)" used as a subdivision is entered as --Philippines--Manila. Text not found at LoC can be used as typed (shown with a dashed border). Saved in the Articles tab column **lcsh_subject** as LC writes it, "Heading--Subdivision--Subdivision", several separated by "; ". The column is added automatically if it is missing. |
| Edit a record… | Find a magazine, issue or article and open it in the same form to correct it. Saving changes only the fields shown and adds "(Edited; name)" to the record's indexing history. Renaming a magazine also updates the source heading of its issues and articles. Editing an issue updates its articles' source heading and holdings. An article cannot be moved to another issue here. On the website the same finder is the *Edit a record* tab. Each magazine, issue and article page also shows an **Edit this record** button to signed-in staff. |
| New clipping… / Edit a clipping… | **UPFI Newsclippings.** Adds or corrects a row in **Clippings**: Vertical File folder and mount sheet (the clipping ID, e.g. VF0675-07, is made from them; add a letter only when one sheet holds two clippings), then newspaper, date, page and section from the dateline strip, headline, creator (Unsigned by default), column name, type, language, abstract, the same film, person, corporate, FIAF subject and LC pickers as articles, scan and condition. **Scan:** choose the PDF or image of the mount sheet; the form makes the public thumbnail in the browser (fitted in 480 px, faint UPFI logo lower right), uploads it to the Drive folder *UPFI Newsclippings - thumbnails* (shared by link) and, unless unticked, the full scan to *UPFI Newsclippings - full scans (private)* (not shared). The sync copies the thumbnail to the website once the clipping is checked. A new folder or newspaper can be added from the form; it goes onto **Vertical Files** or **Newspapers**. *Edit a clipping* lists clippings by folder, shows ✓ beside checked ones and can show only those not yet checked; the edit view has **Checked by** / **Date checked**. A clipping appears on the website only once it is checked. On the website these are the *New clipping* and *Edit a clipping* tabs. |
| Set up clipping tabs (dropdowns) | Makes the **Clippings**, **Vertical Files**, **Newspapers** and **Clipping types** tabs if they are missing, and sets the Clippings dropdowns (folder, newspaper, type, language, Checked by). Safe to run again, e.g. after adding an indexer. |
| Change an issue cover… | Pick a magazine and issue, then upload a photo or scan of the cover (or paste a web address). The New issue form has the same upload button. Uploads go to a Google Drive folder, *UPFI Periodical Index - issue covers*, in the script owner's Drive. Each file is shared as *anyone with the link can view* so the website can show it. |
| Set up staff sign-in (Google)… / Staff accounts… | Turn on Google sign-in for the website (paste the Client ID, add yourself as the first admin), then add, change or remove staff accounts: Google email, name for the indexing history, and role (admin or indexer). Admins can do the same from the **Staff** tab on the Catalogue page. See [Staff sign-in](#staff-sign-in) below. |
| Add a cataloguer key… / Cataloguer keys… | The older way in: make a key for an indexer, or list and revoke keys, or type OFF to stop accepting keys once everyone has a staff account. A key signs someone in as an indexer. Keys are stored hashed in the script's properties, not in the Sheet, because the Sheet is shared for viewing. |
| Set up checking (columns, dropdown, past checks) | Adds **checked_by** and **date_checked** to the **Articles** tab, puts a dropdown of indexers (A. Mendizabal, A. Aquino, K.C. Rodrin, plus anyone with a cataloguer key) on Checked by, and fills both columns from the 1,874 "Entry Checked" entries already in the indexing history. It also standardises older spellings of indexers' names in the history (K. Rodrin becomes K.C. Rodrin, 670 articles). Run it once after pasting this version. From then on, **picking a name in Checked by** fills Date checked with today and adds "(Checked; name)" to the history; clearing it adds "(Check removed)". In the forms, an article's edit view has a **Checking** section (Checked by, Date checked), an issue's edit view shows how many of its articles are checked and has **Mark unchecked articles as checked**, and the Edit finder shows a ✓ beside checked articles. |
| My name for Sheet edits… | Google only tells the script who is editing when everyone signs in with accounts from the same Google Workspace, so each indexer sets their own name here once (it is stored for them only). Typing or pasting in the Articles or Issues tab then adds "(Edited in the Sheet; name)" to that row's history, once per row per day. Saves from the forms add "(Edited; name)" only when something actually changed; on the website the name comes from the cataloguer key. |
| Import FIAF authority lists | Merges the FIAF General Subjects list (1,770 headings) and FIAF Corporate Names list (997 headings) from `data/fiaf/` into the **Subjects** and **Corporate bodies** tabs. Headings already in the tabs are kept. Run it once after this branch is merged. |
| Import draft articles (Crossref, web) / Add ticked drafts to Articles… | For issues with no article records yet. Two GitHub Actions (Actions tab → Run workflow) write the drafts: **Draft articles from Crossref** looks each issue up in Crossref and writes `drafts/crossref-articles.csv` (title, authors as "Surname, Forename", pages in FIAF form, DOI); **Draft articles from the web** writes `drafts/web-articles.csv` from the Hong Kong Film Archive's Newsletter pages (titles under their section, start page found in the issue PDF; add authors), BOMB's website (every piece with its author and kind, no pages) and from Internet Archive scans of American Cinematographer, American Film and a few others (title and start page from the contents page; `check_url` opens the article in the scan; add the last page and the author). **Import draft articles** loads new drafts into a **Draft articles** tab, keeping rows already there. Check each row against the magazine, choose its Nature 1 heading, tick **add**, then **Add ticked drafts to Articles…** creates the article records (next article numbers in each issue, history "Created from <source>; name", DOI link as the online copy) and removes them from the drafts tab. Crossref only has magazines whose publisher (or JSTOR) registers DOIs, mostly scholarly journals; the Action's summary lists what it found for each magazine. |

| Set up access requests (private sheet, emails) / Access request staff… | For reading-room requests sent from the website's **Request access** page. *Set up* makes a separate, private spreadsheet, *UPFI Periodical Index - access requests (private)*, in the script owner's Drive, and asks for permission to send email. Admins can always open the **Access requests** page; *Access request staff…* lets named indexers (or keys) open it too. See [Access requests](#access-requests) below. |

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
4. Set up [staff sign-in](#staff-sign-in) and add each indexer under **UPFI Index → Staff accounts…** (or the **Staff** tab on the Catalogue page).

*Who has access: Anyone* is needed so the website can reach the script. Anyone can read the form data, which is the same public index. Every save is refused without a valid staff sign-in, and each record's indexing history shows who saved it.

After you change `Code.gs`, re-authorize when asked (the cover upload needs Google Drive access), then publish the change with **Deploy → Manage deployments → Edit (pencil) → Version: New version → Deploy**. This keeps the same URL.

## Staff sign-in

Staff sign in on the website with a Google account (a UPFI Workspace account or a personal Gmail). The script checks the sign-in with Google, then looks the email up in its **staff list**, which is kept in the script's properties (not in the Sheet, because the Sheet is public to view).

| Role | Can |
|---|---|
| **indexer** | use the cataloguing forms: new and edited records, batch articles, covers, LoC/Wikidata lookups |
| **admin** | everything an indexer can, plus **Access requests** and the **Staff** tab (add, change and remove staff, turn off older keys) |

The *Catalogue* menu link, the *Edit this record* buttons and the *Access requests* and *Staff* tabs are only shown to people they apply to. Hiding them is for tidiness; the real check is in the script, on every call. A sign-in lasts 14 days on that browser. Removing someone or changing their role takes effect on their next save.

**One-time setup (about 10 minutes):**

1. Go to [console.cloud.google.com](https://console.cloud.google.com/) with the Google account that owns the script, and create a project (or pick one), e.g. *UPFI Periodical Index*.
2. Open **Google Auth Platform** (APIs & Services → OAuth consent screen). Fill in **Branding** (app name *UPFI Film Periodical Index*, your support email). Under **Audience** choose **External**, then click **Publish app** so any Google account on the staff list can sign in. Only the basic sign-in details (name, email) are asked for, so Google does not need to review the app.
3. Under **Clients**, click **Create client** → *Web application*. Under **Authorized JavaScript origins** add `https://mrlessegers.github.io` (and the address of the site if it moves). No redirect URIs are needed. Click **Create** and copy the **Client ID** (it ends in `.apps.googleusercontent.com`).
4. Paste the new `Code.gs`, save, then in the Sheet run **UPFI Index → Set up staff sign-in (Google)…**. Paste the Client ID, then add yourself (your Google email, your name, role admin). Allow the new permission when asked.
5. Publish a new version: **Deploy → Manage deployments → Edit → Version: New version → Deploy**.
6. Open the Catalogue page, sign in, and add the other staff from the **Staff** tab.

Older cataloguer keys keep working (as indexers) while people switch: the sign-in page has *Use a cataloguer key instead*, and a browser that still holds a key signs in with it once by itself. When everyone has a staff account, untick **Accept cataloguer keys on the website** on the Staff tab.

After you change `Form.html`, run `python3 scripts/build_catalogue_page.py` to regenerate the website's copy.

The workbook must stay shared as *Anyone with the link: Viewer* so the sync Action can read it.

## Notes

- Saves take a script lock, so two indexers saving at the same moment do not get the same identifier.
- Persons and corporate bodies are stored as `HEADING (F Film)`, and films as `TITLE (CC, Director, Year)` with FIAF country codes. This matches the existing data.
- New headings carry the note "Added from the article form … to be checked" and `source = UPFI local`, so a checker can filter for them.
- `data/fiaf/*.csv` is generated from the FIAF .docx lists (preferred terms, UF/BT/RT, scope notes).

## Access requests

Visitors ask to consult periodicals in the reading room from **Request access** (`/request-access.html`). The About page links to it, and each issue page has a *Request access to this issue* button that fills in the issue. No sign-in or key is needed to send a request.

When a request comes in, the script:

1. saves it as a row in the private **Requests** spreadsheet (not in the cataloguing workbook, which is shared for viewing), with a number such as `AR-20261215-001`;
2. emails **upfi.research.upd@up.edu.ph** and **upfi.archives.upd@up.edu.ph** (`REQUEST_INBOXES` in Code.gs). The email's Reply-to is the requester, so staff can answer by replying.

Admins open **Access requests** (`/requests.html`, also a tab on the Catalogue page) after signing in. It lists requests (New, Approved, Scheduled, Done, Declined), shows each one in full, and lets staff set a status, visit date, time and a note. **Save and email requester** sends the requester a short message for that status from *UPFI Film Archives & Library*, with Reply-to set to both UPFI inboxes. Each change is written to the request's log with the staff member's name.

Requesters choose who they are (UPFI student, faculty or staff; Other UP System; UP alumni; Outside researcher; Member of the public). UPFI and other UP System users must give a **UP student number or employee number**; alumni may.

To turn it on, after pasting this version of Code.gs:

1. Run **UPFI Index → Set up access requests** and allow the new permissions (send email, create a spreadsheet).
2. Publish a new version: **Deploy → Manage deployments → Edit → Version: New version → Deploy**.
3. Optional: **UPFI Index → Access request staff…** to let named indexers (or keys) see requests too. Admins always can.

Notes:

- Emails go out from the Google account that deployed the script. Google allows about 100 recipients a day from a gmail.com account and 1,500 from Google Workspace; each request uses 2 (the two inboxes) and each reply 1.
- Requests are refused for weekends and for dates less than two working days ahead (Manila time). The form has a hidden field that only bots fill, and the script accepts one request a minute per email address and 40 an hour in all.
- The Requests spreadsheet holds names, emails, phone and ID numbers: share it only with reading-room staff. The website reads it only through the script, and only for signed-in admins (or names on the Access request staff list).
- `SITE_URL` in Code.gs is the website address used in the staff email's *Open in Access requests* link. Change it if the site moves.
