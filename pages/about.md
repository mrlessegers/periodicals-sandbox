---
title: About
heading: About the Index
kicker: UP Film Institute Film Archives & Library
lede: A bibliographic index to the film periodicals held by the UPFI Film Archives & Library, compiled according to the indexing standards of the International Federation of Film Archives (FIAF).
layout: about
permalink: /about.html
credits: true
---
{% assign st = site.data['index-stats'] %}

## The index

The UPFI Film Periodical Index describes the contents of the film magazines, journals and newsletters in the collections of the UP Film Institute (UPFI) Film Archives & Library, University of the Philippines Diliman. Each issue is catalogued as a whole, and each article in it is described in its own record. An article record gives the source issue and pages, the author, the title as printed, the type of article, an abstract where one has been written, and index headings for the people, organisations, films and subjects it discusses.

The index is meant for students, researchers and anyone tracing what was written about a film, a filmmaker or a film culture, and where it was published. It points to the printed issues held at UPFI. The full text of the articles is not reproduced here.

## The collections

The UPFI Film Archives & Library holds three periodical collections.

**Teddy Co Film Periodical Collection.** Film periodicals from the estate of the late Teddy Co, film historian, curator and archivist, donated to UPFI in December 2024. They reflect his long engagement with Southeast Asian and world cinema and include many rare and hard-to-find titles. All issues catalogued in the index so far come from this collection.

**UPFI Film Periodical Collection.** The Institute's core collection of film magazines and academic journals, built up over many years, with titles such as *Sight & Sound*, *Film Comment* and *Cinema Scope*.

**UPFI Newsclippings.** Newspaper and magazine clippings on film, gathered since the UPFI Film Center was established in 1976. They chart Philippine cinema as reported in the mainstream and alternative press. The clippings are kept in Vertical File folders, one per film, and are indexed in their own [section of this site]({{ '/clippings/' | relative_url }}).

## Scope and coverage

The periodical holdings number around 1,200 volumes. Cataloguing began with the Teddy Co Collection. The index now covers {{ st.issues_fmt }} issues of {{ st.magazines_fmt }} titles, published between {{ st.year_from }} and {{ st.year_to }}, and {{ st.articles_fmt }} article records.

Indexing is done in two passes. First every article in an issue is catalogued with its source, pages, author, title and type. Index headings and abstracts are then added issue by issue, and an article counts as indexed once it has subject headings. So far {{ st.articles_fmt }} articles are catalogued, of which {{ st.articles_with_headings_fmt }} are indexed and {{ st.articles_with_abstracts_fmt }} have abstracts. Records are then checked, and each article page names who checked it and when. {{ st.articles_checked_fmt }} articles have been checked so far. Search and browse by heading will grow as this work continues.

{% assign cs = site.data['clippings-stats'] %}
### UPFI Newsclippings

Clippings are catalogued separately from the periodicals, with the newspaper, date and page taken from the dateline strip pasted above each clipping, and are indexed with the same headings, so one search finds both. {% if cs.clippings > 0 %}So far {{ cs.clippings_fmt }} clippings in {{ cs.folders_fmt }} Vertical File {% if cs.folders == 1 %}folder{% else %}folders{% endif %} are catalogued, from {{ cs.newspapers_fmt }} {% if cs.newspapers == 1 %}newspaper{% else %}newspapers{% endif %}{% if cs.year_from %}, dated {% if cs.year_from == cs.year_to %}{{ cs.year_from }}{% else %}{{ cs.year_from }} to {{ cs.year_to }}{% endif %}{% endif %}. {{ cs.clippings_checked_fmt }} have been checked. A clipping appears on the site only once it has been checked.{% endif %} The site shows a small, watermarked image of each clipping; the full scan can only be viewed in person in the reading room, and is not sent or put online.

## Indexing standards

Records follow the FIAF *P.I.P. Indexing Rules* of the International Index to Film Periodicals and the *FIAFCat Procedures*. Headings are taken from FIAF's controlled vocabularies:

<dl class="about-defs">
<dt>Subject headings</dt><dd>FIAF General Subject Headings (for example, <span class="sc">Censorship</span> or <span class="sc">1950s in films</span>). Terms not used are referred to the preferred heading, so a search for <em>Fifties in films</em> leads to <span class="sc">1950s in films</span>.</dd>
<dt>Film description</dt><dd>Film title with country, director and year, as in <span class="sc">Cape Fear</span> (US, Martin Scorsese, 1991). Countries use FIAF's two-letter codes, which are not the ISO codes (JA is Japan, SP Spain).</dd>
<dt>Biographical</dt><dd>Persons discussed in the article, in the form <span class="sc">Surname, Forename</span>.</dd>
<dt>Corporate name</dt><dd>Studios, festivals, archives and other organisations, from the FIAF list of corporate names.</dd>
<dt>LC subject headings</dt><dd>Alongside the FIAF subjects, articles can also carry Library of Congress Subject Headings, with their subdivisions, as in <em>Motion pictures -- Philippines -- History</em>. These help readers who search library catalogues the LC way.</dd>
<dt>Nature of the article</dt><dd>The FIAF article types, such as review, interview or filmography, and what the article contains, such as illustrations or a bibliography.</dd>
</dl>

**Local practice.** FIAF allows short reviews to be grouped, up to six in one entry. UPFI indexes each short review as a separate record, so that every film reviewed can be found on its own. New headings proposed by indexers are marked for checking before they are added to the authority lists.

## Using the index

- **[Search]({{ '/search.html' | relative_url }})** looks through titles, authors, abstracts and headings, including referred terms.
- **[Browse]({{ '/browse.html' | relative_url }})** filters articles by magazine, year, type of article and heading.
- **[Magazines]({{ '/magazines/' | relative_url }})** lists every title with its catalogued issues and covers. Each issue page shows its contents.
- The [**indexes**]({{ '/indexes.html' | relative_url }}) list every [subject]({{ '/subjects.html' | relative_url }}), [LC subject]({{ '/lc-subjects.html' | relative_url }}), [film personality]({{ '/biographical.html' | relative_url }}), [organisation]({{ '/corporate.html' | relative_url }}) and [film title]({{ '/titles.html' | relative_url }}) used so far, from A to Z, with the number of articles under each and references from terms not used.

## Citing

Each article and clipping page gives a citation in Chicago, MLA or APA style. In Chicago note style, for example:

<p class="about-cite">Lee Server, “<em>Naked Killer</em> (1992) and <em>Naked Killer 2</em> (1993) (Raped by an Angel),” <em>Asian Trash Cinema</em> 1, no. 5 (1994): 15–17.</p>

Replace the page placeholder on the article page with the pages you consulted. To cite the index itself:

<p class="about-cite">UP Film Institute Film Archives &amp; Library. <em>UPFI Film Periodical Index</em>. Quezon City: University of the Philippines Film Institute, {{ site.time | date: "%Y" }}. <a href="{{ '/' | absolute_url }}">{{ '/' | absolute_url }}</a>.</p>

## Access and visits

The periodicals are for reading-room use only and cannot be borrowed.

<div class="about-cols">
<div markdown="1">

### Who may use them

- Students, faculty and staff of UPFI and the UP System have full reading-room access.
- Alumni, outside researchers and members of the public may be admitted case by case.

### Handling

- Use pencils only: no pens, markers or sticky notes.
- Gloves may be required for fragile issues.
- No food, drink or smoking in the reading room.
- Rare or fragile issues may be consulted only under staff supervision.
- Photocopying and scanning need staff approval, and some issues cannot be copied.

</div>
<div markdown="1">

### Requesting a visit

1. **Find the issues.** Add each one to your request list from its issue or article page, or note the title, issue and collection shown in the index.
2. **[Send an access request]({{ '/request-access.html' | relative_url }})** at least two working days ahead, with your request list and research purpose.
3. **Visit the reading room.** Bring a UP ID or a government-issued ID and check in with the staff.

### Where and when

UPFI Film Archives & Library<br>
2F Ishmael Bernal Gallery, UPFI Film Center<br>
Osmeña Road, UP Diliman, Quezon City

Monday to Friday, 8 AM to 5 PM

<span class="todo">To add: contact email or phone</span>

</div>
</div>

## Privacy {#privacy}

The UPFI Film Archives & Library runs this site. We collect as little personal information as we can, use it only for the purpose stated below, and handle it in line with the Philippine Data Privacy Act of 2012 (Republic Act No. 10173).

**Browsing the index.** You can search and browse without an account. The site does not use analytics, advertising or tracking cookies. Your request list (the issues you pick to consult) is kept only in your own browser until you send it or clear it. The site is hosted on GitHub Pages, which may keep standard server logs, such as IP addresses, under [GitHub's privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). Some cover images are served from Google Drive.

**Access requests.** When you send a [reading-room access request]({{ '/request-access.html' | relative_url }}), we collect your name, email address, phone number, affiliation, UP student or employee number (if you have one), organisation, the periodicals you want to consult, your research purpose, your preferred visit dates and whether you need copies. Before you send it, you agree to this use. The request is emailed to the UPFI research and archives inboxes and saved in a private UPFI spreadsheet that only reading-room staff can open. We use these details only to handle your request: to reply to you, schedule your visit and keep a record of reading-room use. We do not share them with anyone outside UPFI or use them for mailing lists. Access requests are kept for six months and then deleted.

**Staff sign-in.** UPFI indexers and staff sign in to the cataloguing pages with their Google account. The site receives only the account's name and email address from Google. These are used to check the email against UPFI's staff list and to record who catalogued or edited each record. A sign-in lasts 14 days in that browser and ends when the person signs out. No other Google account data is accessed. Visitors who do not sign in are not affected.

**Your rights.** You may ask to see, correct or delete the personal information we hold about you, or withdraw your consent, by writing to [upfi.research.upd@up.edu.ph](mailto:upfi.research.upd@up.edu.ph) or [upfi.archives.upd@up.edu.ph](mailto:upfi.archives.upd@up.edu.ph). You may also contact the University of the Philippines Diliman Data Protection Officer. <span class="todo">To confirm: UP Diliman DPO contact to link here</span>

## Use of AI {#ai-use}

Some of the work on this index was done with the help of Claude, an AI model made by Anthropic. This section says where, so that readers can judge the records for themselves.

**Article records.** {{ st.articles_ai_drafted_fmt }} of the {{ st.articles_fmt }} article records began as drafts that Claude prepared by reading page scans of the magazines. It took down the title, author and pages of each article and suggested the type of article. UPFI indexers decide which drafts go into the index and set the rules the drafts follow. {% if st.articles_ai_drafted_checked == 0 %}None of these records has been marked as checked yet.{% else %}So far {{ st.articles_ai_drafted_checked_fmt }} of these records have been checked by a UPFI indexer.{% endif %}

**How to recognise them.** The indexing history on the article page reads "Created from UPFI scan". The name beside it is usually the indexer who added the draft to the index.

**Abstracts and headings.** The abstracts and index headings on article records were supplied by people, not AI. The article drafts made by Claude did not include any.

**Newspaper clippings.** {% assign cs = site.data['clippings-stats'] %}The first clipping records in UPFI Newsclippings were drafted by Claude from scans of the mount sheets in a Vertical File folder. For these, Claude took down the newspaper, date, page and headline from the dateline strip and the clipping, and also wrote the abstracts and suggested the index headings. Their indexing history reads "Created from UPFI scan". A clipping appears on the site only after a UPFI indexer has checked it{% if cs.clippings_checked > 0 %}; {{ cs.clippings_checked_fmt }} of {{ cs.clippings_fmt }} have been checked so far{% endif %}.

**The website and its tools.** The site, its cataloguing forms and the scripts behind them were built with Claude, and so was much of the explanatory text, including this page. Some of those scripts gathered article lists from publishers' and archives' websites, or made bulk corrections to existing records, such as country codes and the punctuation of titles.

**What visitors use.** Search and browse match your words against the catalogue records. They do not use AI, and nothing on the site is generated by AI while you use it.

**Mistakes.** AI can misread a scan, a name or a page number. Please check the printed issue before citing. If you find an error, write to [upfi.archives.upd@up.edu.ph](mailto:upfi.archives.upd@up.edu.ph).

## Credits

**Indexing.** A. Mendizabal (indexing and checking), A. Aquino and K. C. Rodrin. Each record's history shows who created and checked it. <span class="todo">To add: project lead or supervising archivist, and any other contributors</span>

**Collection.** The Teddy Co Collection was donated to UPFI by the estate of Teddy Co in December 2024.

**Standards.** Indexing follows the rules of the International Federation of Film Archives (FIAF) and uses its subject and corporate-name headings.
