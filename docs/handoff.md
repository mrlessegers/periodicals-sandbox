# Handoff: what we planned, what is built and what comes next

For whoever continues the UPFI Film Periodical Index. It records the decisions behind the site, what has been finished, and everything still open.

Written on 1 January 2027 from the project's discussions, its pull requests (PRs) 1 to 54, and a fresh check of the repository and its data.

**Other documents:** the [README](../README.md) explains how the site works and how to change it. The [Manual of Operations](manual-of-operations.md) explains how to use it.

## Contents

1. [Where things stand](#1-where-things-stand)
2. [What to do next](#2-what-to-do-next)
3. [Decisions already made](#3-decisions-already-made)
4. [What has been built](#4-what-has-been-built)
5. [Planned but not built](#5-planned-but-not-built)
6. [Cataloguing work still to do](#6-cataloguing-work-still-to-do)
7. [Moving to the institution and launching](#7-moving-to-the-institution-and-launching)
8. [Questions waiting for an answer](#8-questions-waiting-for-an-answer)
9. [Things we stopped or set aside](#9-things-we-stopped-or-set-aside)
10. [Links](#10-links)

## 1. Where things stand

The redesigned index works from end to end in the **sandbox**. Staff can sign in, catalogue and check records, and the public can search, browse, cite and ask for a reading-room visit. The **live index** at `upfifilmarchives/periodicals` has not been replaced. It received one addition from this project, 780 article records.

| Figure on 1 January 2027 | Number |
| --- | --- |
| Magazine titles | 166 |
| Issues | 792, all with a cover |
| Issues with no articles yet | 451 |
| Article records | 14,585 |
| Articles with subject headings ("indexed") | 311 |
| Articles with LC subject headings | 0 |
| Articles with an abstract | 257 |
| Articles checked | 1,874 |
| Articles drafted by AI from page scans | 1,196, none of them checked |
| Newspaper clippings | 10 in one folder (VF0675), 9 checked and published |
| Years covered by the magazines | 1975 to 2023 |

**Tested today:** the site, the sync from the Sheet, the Other Sheet sync and the connection to the Google script all respond normally. The clipping forms can read the Sheet, and Google sign-in is set up.

**Not yet proven in real use**

- Uploading a clipping scan through the form. It was built and tested in a simulation only.
- An access request sent from the public form and received in both UPFI inboxes. Nobody has confirmed this test.

## 2. What to do next

A suggested order. The first group is short and finishes work already started.

**First: finish what is started**

1. Check that the Sheet's own copy of `Form.html` is the newest one: open **UPFI Index → New issue…** in the Sheet and look for the collection choice. The website's forms and the published `Code.gs` are already up to date (checked on 1 January 2027).
2. Upload one clipping scan as a test, and check the last clipping, VF0675-10.
3. Send one access request from the public form and check both inboxes.
4. Fill in the missing details on the About page: a contact email or phone, the UP Diliman Data Protection Officer's contact, the project lead or supervising archivist, and other contributors.
5. Fix the **Search** link in the About page's "Using the index" section. It goes to `/search.html`, which does not exist. The right address is `/search/`.

**Next: small builds that remove obstacles**

6. Confirm the real name of UPFI's shelf location, then start entering UPFI's own periodicals ([5.1](#51-upfis-own-periodicals-and-the-month-list)).
7. Make the security improvements from the December review ([5.3](#53-security-improvements)).
8. Choose how the collections appear on the home page ([5.2](#52-collections-on-the-home-page)).

**Then: before clippings are entered in bulk**

9. Move the images to a second site ([5.4](#54-room-for-1000-clipping-folders)).

**Then: move and launch**

10. Transfer to the institution's accounts, and go live ([section 7](#7-moving-to-the-institution-and-launching)).

Cataloguing ([section 6](#6-cataloguing-work-still-to-do)) can go on alongside all of this.

## 3. Decisions already made

These were settled in discussion. Please do not reopen them by accident.

### The system

- The **Google Sheet is the only source of the records**. The site is rebuilt from it.
- Work happens in the **sandbox**. Nothing changes the live index without a separate decision.
- **Google sign-in with two roles**, indexer and admin. Visitors never see the Catalogue menu.
- The "Other Sheet", a copy of UPFI's working file, is **updated automatically** from the sandbox, including its MONITORING tab. Checking happens only in the sandbox.
- Access requests are kept for **six months**.

### Words used on the site

- **Catalogued** means the article has a record. **Indexed** means it also has subject headings.
- In the history, a new record says **Created**. Adding headings says **Indexed**.

### Cataloguing rules

- FIAF P.I.P. Indexing Rules and FIAFCat Procedures v1.4, with FIAF country codes.
- **Each short review is its own record.** This differs from FIAF, which allows up to six together.
- Article titles are in **sentence case**, with no full stop added at the end.
- Film titles inside an article title are in *italics* and keep their own capitals.
- A section name and a title are joined as `Section. Title`, and the section name is used only when the title needs it.
- Group bylines such as *The editors*, or an organisation's name, are allowed as the creator.
- An article can have **two Nature 2** headings.
- Letters, advertisements and news briefs are not indexed.
- An article that mixes text with a question-and-answer interview is type *Interview*. An editor's note is *Editorial*.
- In a tribute with several contributors, each contribution gets its own record.
- Regular columns that review several films or books, such as "Video Eye" and "Nightmare Library", are split into one record for each.
- Records drafted by AI from scans say **"Created from UPFI scan"** in their history. The About page counts them by those words, so do not use them for anything else.

### Newspaper clippings

- The collection is called **UPFI Newsclippings**. It is separate from the magazine index but shares its Sheet, forms, heading lists and search.
- Clippings are kept in Vertical File folders. A clipping's number is the folder and the sheet: `VF0675-07`.
- **A clipping appears on the site only after it has been checked.**
- The public sees a **small thumbnail** with a faint UPFI logo at the lower right.
- **Full scans are for face-to-face viewing in the reading room only.** They are never sent or opened online.
- A missing page number is entered as `[n.p.]`.
- A film advertisement cut from a page is a clipping. A loose full poster is not.
- The usual case is about 1,000 folders with 10 to 15 sheets each.

### Collections

- There are three: the **Teddy Co Film Periodical Collection**, the **UPFI Film Periodical Collection** and **UPFI Newsclippings**.
- The collection is recorded on each issue, because one magazine can be in two collections.
- UPFI's own periodicals use the numbers `UPFI-PER-…` and the source "UPFI Periodicals Collection". How to change the number format is in the README under [Accession number format](../README.md#accession-number-format).
- **One record per issue** (ADRIAN, 1 January 2027). When both collections hold the same issue, the collection and copies of each are added to the one record, which keeps the number it was first given. The Issues tab's `source`, `location` and `copies` hold matching `; ` lists.
- Staff enter the **number of copies** when they add an issue, and can add copies to an existing issue (ADRIAN, 1 January 2027).

### AI

- The About page says openly where AI was used. All abstracts and headings on **article** records were supplied by people. The first clipping records, including their abstracts and suggested headings, were drafted by AI.

## 4. What has been built

| Area | What works now | PRs |
| --- | --- | --- |
| **Data** | One crowded table split into Periodicals, Issues and Articles tabs, with lists of people, films, organisations and subjects. Automatic check against the FIAF rules | 1, 3, 36 |
| **Publishing** | Automatic sync from the Sheet, rebuilding the site only when there are no errors. Site updates cut from 7 to 9 minutes to under 3 | 3, 54 |
| **Public pages** | New design; pages for every magazine, issue and article; Browse with filters; search by field; A–Z indexes; About page; UPFI logo | 4 to 9, 14, 18, 19, 31 |
| **Images** | Light copies of covers and page scans, so pages load quickly | 2, 30, 33 |
| **Citations** | Chicago, MLA and APA for articles and clippings | 51, 52 |
| **Forms** | New magazine, issue and article; batch entry; covers; edit any record. On the website and in the Sheet | 10 to 13, 15, 26, 27, 42 to 44 |
| **Headings** | Library of Congress and Wikidata lookups; LC subject headings | 16, 17 |
| **Draft lists** | Article lists gathered from Crossref, the Hong Kong Film Archive, BOMB and the Internet Archive | 20 to 22 |
| **Titles** | Sentence-case suggestions, and 8,935 titles converted to `Section. Title` | 34 to 36 |
| **Checking** | Checked by, date checked, and a history on every record | 24, 25, 41 |
| **Staff** | Google sign-in, roles, Staff tab, tabs grouped by kind of work | 37, 49 |
| **Access requests** | Request list, request form, emails to UPFI, staff page to answer them | 29 |
| **Privacy and AI** | Privacy section, and a statement on the use of AI | 38, 39, 46 |
| **Other Sheet** | Automatic updates with every change coloured and logged | 45 |
| **Newsclippings** | Own section of the site, forms, scan upload, and a finder ready for 1,000 folders | 47, 48, 50, 53 |
| **Collections and copies** | Collection choice and copies in the issue form, duplicate check with *Add copies*, one record per issue, collection labels and filter on the site | 56 |
| **Documentation** | README, and a data entry guide for the Sheet and forms | 32, 40 |

**Scans already drafted into records:** 35 issues of *Fangoria* (between nos. 107 and 228), a run of *American Cinematographer*, and issues of *CineAction*, *Cinefex*, *Rue Morgue*, *Femme Fatales*, *Starlog* and *Fantastic Films*.

The folder finder on the Clippings page is finished but hidden. It appears by itself once **more than 12 folders** are published.

## 5. Planned but not built

### 5.1 UPFI's own periodicals, and the month list

**Built** in January 2027 (PR 56), tested in the sandbox with sample records. What it does is in the README under *Collections*, and for staff in the Manual, 3.3.

- The **New issue** form has a collection choice, which sets the number series, source and shelf location, and a **copies** box.
- If the issue is already in the index, the form shows the existing record and offers **Add copies** instead of a second record. **Edit a record** has *Held in* rows for each collection's copies.
- The month list has June, July, Fall and double months.
- The publishing check accepts `UPFI-PER` numbers and checks the collection lists and copies. The Other Sheet sync needed no change: it matches records by number, whatever the series.
- Issue and magazine pages show the collections.

The new `Code.gs` was published on 1 January 2027, so the website's forms can be used for UPFI's own periodicals.

**Still to do:** confirm the UPFI shelf location name (the placeholder is *UPFI Periodical Collection Section*, set in `COLLECTIONS` in `Code.gs`); correct the copies of older issues where UPFI holds more than one (the old form always saved 1; 20 issues already record 2 or 3).

### 5.2 Collections on the home page

Three designs were drawn. None has been chosen.

| Option | What it looks like |
| --- | --- |
| **A. Band of cards (recommended)** | Three cards under the opening banner, one for each collection |
| B. Tabs | One area with a tab for each collection |
| C. Small labels | Three short links inside the banner |

With it, we planned a small collection label on magazine and issue pages, and a **Collection** filter in Browse.

### 5.3 Security improvements

A review on 13 December found no way for a stranger to change records or read requesters' details. It recommended four improvements, which were offered but not yet approved:

1. Clean up formatting code in titles and abstracts, so that only italics and bold are accepted.
2. Protect the access request form better against automated spam.
3. Always take the indexer's name from the signed-in account.
4. Replace `SECURITY.md`, which still carries the template's contact address, with UPFI's own.

Two things need the owner, not a developer: turn on 2-step verification for the Google and GitHub accounts, and turn off the old cataloguer keys on the **Staff** tab once everyone signs in with Google. Keys were still accepted on 1 January 2027.

### 5.4 Room for 1,000 clipping folders

GitHub Pages allows a site of 1 GB.

| | Estimated size |
| --- | --- |
| Now | 610 MB |
| With 1,000 folders of 10 sheets | 970 MB |
| With 1,000 folders of 15 sheets | 1,150 MB |

**Plan:** keep the covers, page scans and thumbnails on a second free GitHub site. The main site would then stay at about 585 to 700 MB. ADRIAN decided on 29 December to leave things as they are for now, because folders are not being added in bulk yet. **Do this before bulk entry begins.**

Full scans are stored in Google Drive, not on the site. At 1 MB each, 15,000 scans need about 15 GB, which is all the space in a free Google account.

### 5.5 Smaller improvements to clippings

- **Folders about a person, organisation or topic.** Add three heading columns to the Vertical Files tab (`biographical_heading`, `corporate_name_heading`, `subject`) and matching boxes in the form. The site's scripts already read them. We are waiting to learn whether such folders exist and how their labels are written.
- **A–Z indexes.** They count magazine articles only. Clippings are not listed in them yet.
- **Folders with more than 99 sheets.** Sheet 100 and above would be treated as an error and stay off the site.
- **Bulk entry.** There is no batch table for clippings. Each one is entered in its own form.

### 5.6 Smaller improvements elsewhere

- Delete access requests automatically after six months. At present an admin must do it by hand.
- Agree on a way to mark a new heading as **confirmed**. New ones are saved as "to be checked", and nothing ever clears that note.
- Maintain or remove the `times_used` and `issues_indexed` columns. They are out of date, and the site does not use them.
- Remove template leftovers: unused settings in `_data/theme.yml`, demonstration files in `objects/` and `_data/`, unused layouts, `SANDBOX.md`, and old branches on GitHub.

## 6. Cataloguing work still to do

### The main backlog

| Task | How many |
| --- | --- |
| Issues with no articles | 451 |
| Articles with no subject headings | 14,274 |
| Articles not yet checked | 12,711 |
| Of these, AI drafts to check against the scans | 1,196 |
| Titles to review for sentence case | 2,196, listed in the Sheet's *Title case review* tab |

**Magazines with the most issues still empty:** *Filmmaker* (38 of 38), *American Film* (31 of 32), *Movie Maker* (28 of 28), *Film Threat* (20), *Asia Image* (17), *Super 8 Filmaker* (16), *American Cinematographer* (15 of 32), *Television Asia* (15), *Res* (11), the *39th Internationale Filmfestspiele Berlin Journal* (10).

Checking the 1,196 AI drafts should come first, because the public can already see them.

### Corrections we found but have not made

| Record | Correction |
| --- | --- |
| *Fangoria* 210 (`UPFI-TCC-PER-00274`) | Dated March 2001. The scan says March 2002 |
| *Fangoria* 219 (`00280`) | Dated January 2002. Should be January 2003 |
| *Fangoria* 229 (`00286`) | Dated January 2003. May also be wrong: check the cover |
| *Filmfax* 67 (`00200`) | Dated June/July 1996. A published index says 1998 |
| *American Cinematographer*, May 1999 (`00320`) | Eight short entries have only a first page and no authors. "Shooting in Europe" is a section title page, not an article |
| "Angles on Insects" (`00317.008`) | Page 71 should be 77 |
| *American Cinematographer*, "In Memoriam" entries `00312.012`, `00314.015`, `00315.017` and `00315.018` | Typed as *Article*. Probably *Obituary*: check the page |
| *Fangoria* 130 | Pages 28, 37, 39, 41, 71, 80 and 83 of the scan are damaged. Compare with the printed issue |
| A few older titles | The opening quotation mark is missing, as in *The exorcist' and the BBFC* |

**Names in the history.** 670 histories still say "K. Rodrin", and 92 say "A. Mendizabal.UPD". To fix the first, run **UPFI Index → Set up checking**. For the second, correct the name on the **Staff** tab, and then the old entries.

**Scans still to draft:** *Fangoria* 153, 229 and 335. *American Cinematographer* for May 1990 needs a PDF, because its online copy could not be read.

**Older American Cinematographer records** made from the Internet Archive have few details. We offered to complete them from the PDFs, issue by issue. This was not decided.

## 7. Moving to the institution and launching

ADRIAN postponed this step. The full checklist is in [Moving the sandbox to the UPFI GitHub org](https://claude.ai/artifact/KtfN7ndM9U1sor6HLQmafM) (private link).

**What was agreed or wished for**

- The repository moves to the `upfifilmarchives` organisation under a new name. `periodicals-index` has been used as a placeholder.
- The Google Sheet and its script move to a **UP institutional account**, so that emails and files no longer depend on a personal one.
- The address `upfiperiodicals.vercel.app`, which now shows the live repository, should show the new site.

**Main steps**

1. Transfer the repository. Turn on Pages, and set Actions to *Read and write*. Add the secret for the Other Sheet again.
2. Change the addresses listed in the README under [Replicating or copying this setup](../README.md#replicating-or-copying-this-setup).
3. Publish the script from the institutional account, and put its new address in `_config.yml`.
4. Add the new site address to the Google sign-in settings. Everyone then signs in again.
5. Send a test record and a test access request.
6. At launch, remove `(SANDBOX)` from the title, remove the *Sandbox* badge, and set `noindex` to `false`. The README explains each one under [Changing the basic elements of the site](../README.md#changing-the-basic-elements-of-the-site).

**Keep in mind:** GitHub redirects the old repository address, but **not the old site address**. Links that people saved to `mrlessegers.github.io/periodicals-sandbox` will stop working.

## 8. Questions waiting for an answer

1. Had the newest script been published before the clipping edits on the morning of 29 December? If it had, the fix for opening quotation marks needs another look.
2. Are any Vertical File folders about a person, organisation or topic instead of a film? How are they labelled?
3. Which home page design should show the collections: A, B or C?
4. What is the real shelf location name for UPFI's own periodicals? The forms use the placeholder *UPFI Periodical Collection Section*.
5. Should the security improvements go ahead?
6. Who should be named as project lead, and what are the contact and DPO details?
7. Should these be indexed: video game and music pages, comics, laser disc and DVD columns, and lists? Some *Cinefex*, *Rue Morgue* and *Femme Fatales* drafts depend on this.
8. In the Other Sheet, should the `type` of new article rows be "Text" instead of "Image;StillImage"?

## 9. Things we stopped or set aside

- **MARC check** on the second indicator of field 100. Stopped on 16 December. Nothing was changed.
- **Converting Title Case automatically.** Rejected, because a script cannot recognise every name. Indexers get suggestions instead.
- **Second site for images.** Set aside until bulk entry of clippings.
- **Move to the UPFI organisation.** Postponed.
- **Introduction email** with screenshots of the site. Prepared, but not sent by Claude.

## 10. Links

| What | Where |
| --- | --- |
| Sandbox site | <https://mrlessegers.github.io/periodicals-sandbox/> |
| Code | <https://github.com/mrlessegers/periodicals-sandbox> |
| All pull requests, with the reasons for each change | <https://github.com/mrlessegers/periodicals-sandbox/pulls?q=is%3Apr> |
| Cataloguing Sheet | <https://docs.google.com/spreadsheets/d/1lh6cm1p5jBTre3AcBNxtWycF-Obe1z7JY3CG1HRpQUU/edit> |
| Other Sheet | <https://docs.google.com/spreadsheets/d/18_v2iCTBa6htbVyVbKdXGCMRMqdUvntxO2HWE68INs4/edit> |
| Redesign study (private link) | <https://claude.ai/artifact/HWb8ySVUdzdeAHReWreMkf> |
| Clippings plan (private link) | <https://claude.ai/artifact/D6tQyHzwdNbh8Z43hvwuhr> |
| Checklist for the move (private link) | <https://claude.ai/artifact/KtfN7ndM9U1sor6HLQmafM> |

The home page designs, clippings previews and the data entry guide are in the project's Library, in the folders `collections-mockups`, `clippings-1000-previews` and `handoff`.
