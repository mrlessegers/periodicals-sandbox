/**
 * UPFI Film Periodical Index — cataloguing forms for the Google Sheet.
 *
 * Adds an "UPFI Index" menu with:
 *   New magazine…  adds a row to Periodicals
 *   New issue…     adds a row to Issues, under a chosen magazine
 *   New article…   adds a row to Articles, under a chosen issue, with searchable heading pickers
 *   New clipping… / Edit a clipping…  UPFI Newsclippings: adds or corrects a row in Clippings (one per newspaper clipping,
 *                  kept in Vertical File folders; ID = folder + sheet, e.g. VF0675-07), with the same heading pickers
 *   Set up clipping tabs  makes the Clippings, Vertical Files, Newspapers and Clipping types tabs if missing, with dropdowns
 *   Import FIAF authority lists  merges the FIAF subject and corporate-name lists into the authority tabs
 *   Import draft articles / Add ticked drafts  article lists found in Crossref, BOMB's site and Internet Archive scans, checked in a Draft articles tab
 *   Set up staff sign-in… / Staff accounts…  Google sign-in for the website's Catalogue page, with admin and indexer roles
 *   Add a cataloguer key… / Cataloguer keys…  older pasted keys, still accepted until an admin turns them off
 *   Set up checking…  adds the Checked by / Date checked columns to Articles, with a dropdown of indexers
 *   Set up access requests / Access request staff…  reading-room requests from the website (private sheet + emails)
 *   My name for Sheet edits…  the name written in the indexing history when you type in the Sheet itself
 *
 * Indexing history: every record keeps "YYYY-MM-DD (Action; Name)" entries, joined with "; ".
 * A new record gets "(Created; name)". An article gets "(Indexed; name)" only when subject headings are added
 * (in the form that creates it, in a later edit, or typed into a heading column in the Sheet).
 * The forms add "(Edited; name)" when a save changes other fields and "(Checked; name)" when an article is
 * marked as checked. Typing in the Sheet does the same (onEdit below): picking a name in Checked by
 * fills Date checked and adds "(Checked; name)"; any other change adds "(Edited in the Sheet; name)".
 *
 * Deployed as a web app, the same functions also serve the Catalogue page on the website
 * (doGet/doPost below). Saving from the website needs a staff sign-in (Google account on the staff list)
 * or, until an admin turns them off, a cataloguer key.
 *
 * Everything runs inside the spreadsheet (no server). Install: see apps-script/README.md.
 */

var TABS = {
  periodicals: 'Periodicals', issues: 'Issues', articles: 'Articles',
  countries: 'Countries', nature1: 'Nature 1', nature2: 'Nature 2',
  persons: 'Persons', corporate: 'Corporate bodies', films: 'Films', tv: 'TV titles', subjects: 'Subjects',
  clippings: 'Clippings', vfiles: 'Vertical Files', newspapers: 'Newspapers', cliptypes: 'Clipping types'
};
var AUTHORITY_TABS = ['persons', 'corporate', 'films', 'tv', 'subjects'];
var FIAF_BASE = 'https://raw.githubusercontent.com/mrlessegers/periodicals-sandbox/main/data/fiaf/';
var OBJECT_PREFIX = 'upfiperiod_';
/* The periodical collections. An issue records which collections hold it in three parallel "; " lists:
 *   source    Teddy Co Collection; UPFI Periodicals Collection
 *   location  Teddy Co Periodical Collection Section; UPFI Periodical Collection Section
 *   copies    1; 2
 * One record per issue: when a second collection holds the same issue, its copies are added to the existing
 * record, which keeps its first number. To rename a shelf location, change it here (and in
 * scripts/periodical_collections.py, which the website and the publishing check use). */
var COLLECTIONS = [
  { key: 'tcc', label: 'Teddy Co Film Periodical Collection', short: 'Teddy Co', source: 'Teddy Co Collection',
    location: 'Teddy Co Periodical Collection Section', prefix: 'UPFI-TCC-PER-' },
  { key: 'upfi', label: 'UPFI Film Periodical Collection', short: 'UPFI', source: 'UPFI Periodicals Collection',
    location: 'UPFI Periodical Collection Section', prefix: 'UPFI-PER-' }
];
var ISSUE_PREFIX = COLLECTIONS[0].prefix;
/* Names offered in the Checked by and Indexer fields. Names of staff accounts and cataloguer keys are added to this list.
 * Keep in step with data/indexers.csv in the repo (validate.py warns about names not on it). */
var INDEXERS = ['A. Mendizabal', 'A. Aquino', 'K.C. Rodrin'];
var CHECK_COLS = ['checked_by', 'date_checked'];
/* Other spellings of indexers' names in older histories, standardised by "Set up checking" (confirmed by ADRIAN 2026-12-11). */
var NAME_VARIANTS = { 'K. Rodrin': 'K.C. Rodrin' };
var MONTHS = { Jan: 'January', Feb: 'February', Mar: 'March', Apr: 'April', May: 'May', Jun: 'June', June: 'June', Jul: 'July', July: 'July',
  Aug: 'August', Sep: 'September', Sept: 'September', Oct: 'October', Nov: 'November', Dec: 'December' };

/* ---------------- menu and dialogs ---------------- */

function onOpen() {
  SpreadsheetApp.getUi().createMenu('UPFI Index')
    .addItem('New magazine…', 'openMagazineForm')
    .addItem('New issue…', 'openIssueForm')
    .addItem('New article…', 'openArticleForm')
    .addItem('Add batch articles…', 'openBulkForm')
    .addItem('Change an issue cover…', 'openCoverForm')
    .addItem('Edit a record…', 'openEditForm')
    .addSeparator()
    .addItem('New clipping…', 'openClippingForm')
    .addItem('Edit a clipping…', 'openClipEditForm')
    .addItem('Set up clipping tabs (dropdowns)', 'setupClippings')
    .addSeparator()
    .addItem('Import FIAF authority lists', 'importFiafAuthorities')
    .addSeparator()
    .addItem('Import draft articles (Crossref, web)', 'importDraftArticles')
    .addItem('Add ticked drafts to Articles…', 'addTickedDrafts')
    .addSeparator()
    .addItem('Set up staff sign-in (Google)…', 'setupStaffSignIn')
    .addItem('Staff accounts (add, change, remove)…', 'manageStaffAccounts')
    .addItem('Add a cataloguer key…', 'addCataloguerKey')
    .addItem('Cataloguer keys (list, revoke, turn off)…', 'manageCataloguerKeys')
    .addSeparator()
    .addItem('Set up checking (columns, dropdown, past checks)', 'setupChecking')
    .addItem('My name for Sheet edits…', 'setMyIndexerName')
    .addSeparator()
    .addItem('Set up access requests (private sheet, emails)', 'setupAccessRequests')
    .addItem('Access request staff…', 'manageRequestStaff')
    .addToUi();
}
function openMagazineForm() { openForm_('magazine', 'New magazine record', 720, 560); }
function openIssueForm() { openForm_('issue', 'New issue record', 820, 720); }
function openArticleForm() { openForm_('article', 'New article record', 1100, 820); }
function openBulkForm() { openForm_('bulk', 'Add batch articles', 1200, 820); }
function openEditForm() { openForm_('edit', 'Edit a record', 1100, 820); }
function openCoverForm() { openForm_('cover', 'Issue cover', 820, 720); }
function openClippingForm() { openForm_('clipping', 'New clipping record', 1100, 820); }
function openClipEditForm() { openForm_('clipedit', 'Edit a clipping', 1100, 820); }

function openForm_(mode, title, w, h) {
  var t = HtmlService.createTemplateFromFile('Form');
  t.mode = mode;
  SpreadsheetApp.getUi().showModalDialog(t.evaluate().setWidth(w).setHeight(h), title);
}

/* ---------------- sheet helpers ---------------- */

function sheet_(key) {
  var sh = SpreadsheetApp.getActive().getSheetByName(TABS[key]);
  if (!sh) throw new Error('Tab "' + TABS[key] + '" not found.');
  return sh;
}

function readTab_(key) {
  var values = sheet_(key).getDataRange().getDisplayValues();
  var headers = values.shift().map(function (h) { return String(h).trim(); });
  var rows = values.filter(function (r) { return r.join('') !== ''; }).map(function (r) {
    var o = {};
    headers.forEach(function (h, i) { o[h] = r[i]; });
    return o;
  });
  return { headers: headers, rows: rows };
}

/* Adds a column to a tab if it is missing (e.g. lcsh_subject on an older Articles tab). */
function ensureColumn_(key, name) {
  var sh = sheet_(key), last = sh.getLastColumn();
  var headers = sh.getRange(1, 1, 1, last).getValues()[0].map(function (h) { return String(h).trim(); });
  if (headers.indexOf(name) > -1) return;
  if (sh.getMaxColumns() <= last) sh.insertColumnAfter(last);
  sh.getRange(1, last + 1).setValue(name);
}

function lcshList_(list) {
  return (list || []).map(function (h) {
    return String(h).split(/\s*--\s*/).map(function (p) { return p.trim(); }).filter(Boolean).join('--');
  }).filter(Boolean).join('; ');
}

/* Google Sheets treats an apostrophe at the start of a value as "keep as text" and drops it, also when a
 * script writes the value. Doubling it keeps it: a headline such as 'Cain at Abel' is stored as typed. */
function cellText_(v) { return typeof v === 'string' && v.charAt(0) === "'" ? "'" + v : v; }

function appendRow_(key, obj) {
  var sh = sheet_(key);
  var headers = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].map(String);
  var row = headers.map(function (h) { return obj[h] === undefined ? '' : cellText_(obj[h]); });
  var r = sh.getLastRow() + 1;
  var range = sh.getRange(r, 1, 1, row.length);
  range.setNumberFormat('@'); // keep "05", "1-2", "1994" exactly as typed
  range.setValues([row]);
  return r;
}

function pad_(n, width) { var s = String(n); while (s.length < width) s = '0' + s; return s; }
function today_() { return Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd'); }

function nextObjectId_() {
  var max = 0;
  ['issues', 'articles'].forEach(function (k) {
    readTab_(k).rows.forEach(function (r) {
      var m = String(r.objectid || '').match(/(\d+)$/);
      if (m) max = Math.max(max, parseInt(m[1], 10));
    });
  });
  return { id: OBJECT_PREFIX + pad_(max + 1, 6), order: pad_(max + 1, 7) };
}

/* ---------------- data for the forms ---------------- */

function getFormData(mode) {
  if (mode === 'clipping' || mode === 'clipedit') return getClippingData_(mode);
  var out = { mode: mode, today: today_(), indexers: indexerNames_() };
  out.periodicals = readTab_('periodicals').rows.map(function (r) {
    return { name: r.periodical_name, publisher: r.publisher, country: r.country, language: r.language, type: r.periodical_type };
  }).sort(function (a, b) { return a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1; });
  out.countries = readTab_('countries').rows.map(function (r) { return [r.code, r.country]; });
  out.collections = COLLECTIONS;
  if (mode === 'edit') mode = 'article';
  if (mode === 'issue' || mode === 'article' || mode === 'cover') {
    var issues = readTab_('issues').rows;
    var counts = {};
    if (mode === 'article') readTab_('articles').rows.forEach(function (a) { counts[a.issue_id] = (counts[a.issue_id] || 0) + 1; });
    out.issues = issues.map(function (r) {
      return { id: r.identifier, mag: r.periodical_name, vol: r.volume, no: r.issue_number, month: r.month, year: r.date,
        heading: r.source_heading, publisher: r.publisher, link_external: r.link_external, articles: counts[r.identifier] || 0,
        location: r.location, source: r.source, copies: r.copies, access_conditions: r.access_conditions, rightsstatement: r.rightsstatement, pages: r.pages, cover: r.filename };
    });
  }
  if (mode === 'article') {
    out.nature1 = readTab_('nature1').rows.map(function (r) { return [r.code, r.label]; });
    out.nature2 = readTab_('nature2').rows.map(function (r) { return [r.code, r.label]; });
    out.authorities = {};
    AUTHORITY_TABS.forEach(function (k) {
      out.authorities[k] = readTab_(k).rows.map(function (r) {
        return [r.heading, r.use_for || '', r.broader || '', r.related || '', r.note || ''];
      });
    });
    var creators = {};
    readTab_('articles').rows.forEach(function (a) {
      String(a.creator || '').split(/\s*;\s*/).forEach(function (c) { if (c) creators[c] = (creators[c] || 0) + 1; });
    });
    out.creators = Object.keys(creators).sort();
    var lc = {};
    readTab_('articles').rows.forEach(function (a) {
      String(a.lcsh_subject || '').split(/\s*;\s*/).forEach(function (h) { if (h) lc[h] = (lc[h] || 0) + 1; });
    });
    out.lcsh = Object.keys(lc).sort().map(function (h) { return [h, lc[h]]; });
  }
  return out;
}

/* ---------------- save: magazine ---------------- */

function saveMagazine(m) {
  if (m.edit_id) return updateMagazine_(m);
  var name = String(m.periodical_name || '').trim();
  if (!name) throw new Error('Enter the magazine title.');
  var exists = readTab_('periodicals').rows.some(function (r) { return r.periodical_name.toLowerCase() === name.toLowerCase(); });
  if (exists) throw new Error('"' + name + '" is already in Periodicals.');
  appendRow_('periodicals', {
    periodical_name: name, periodical_type: m.periodical_type || 'Magazine', publisher: m.publisher || '',
    country: m.country || '', language: m.language || 'eng', issues_indexed: '0'
  });
  return { name: name };
}

/* ---------------- save: issue ---------------- */

function issueHeading_(mag, vol, no, month, year) {
  var parts = [mag];
  if (vol) parts.push('Vol. ' + vol);
  if (no) parts.push('no. ' + no);
  var m = String(month || '').split('-').map(function (p) { return MONTHS[p] || p; }).join('-');
  var when = [m, year].filter(String).join(' ');
  return parts.join(', ') + (when ? ' (' + when + ')' : '');
}

/* ---------------- collections and copies ---------------- */

function collection_(keyOrSource) {
  var k = String(keyOrSource || '').trim();
  return COLLECTIONS.filter(function (c) { return c.key === k || c.source === k || c.label === k; })[0] || null;
}
/* Headings compared without commas, case or spacing (older records write "Fangoria no. 107", the form "Fangoria, no. 107"). */
function headingKey_(h) { return String(h || '').toLowerCase().replace(/[,.]/g, ' ').replace(/\s+/g, ' ').trim(); }
function splitList_(v) { return String(v || '').split(/\s*;\s*/).filter(function (x) { return x !== ''; }); }
function copiesOf_(n) {
  var c = parseInt(n, 10);
  if (!(c >= 1 && c <= 999)) throw new Error('Enter the number of copies as a whole number from 1 up.');
  return c;
}
/* The collections holding an issue, from its source / location / copies cells. */
function holdings_(r) {
  var src = splitList_(r.source), loc = splitList_(r.location), cop = splitList_(r.copies);
  return src.map(function (s, i) {
    var c = collection_(s);
    return { key: c ? c.key : '', source: s, location: loc[i] || (c ? c.location : ''), copies: parseInt(cop[i], 10) || 1 };
  });
}
function holdingCells_(list) {
  return { source: list.map(function (h) { return h.source; }).join('; '),
    location: list.map(function (h) { return h.location; }).join('; '),
    copies: list.map(function (h) { return String(h.copies); }).join('; ') };
}
function nextIssueNumber_(issues, prefix) {
  var max = 0;
  issues.forEach(function (r) {
    var id = String(r.identifier || '');
    if (id.indexOf(prefix) === 0) { var m = id.slice(prefix.length).match(/^(\d+)$/); if (m) max = Math.max(max, parseInt(m[1], 10)); }
  });
  return prefix + pad_(max + 1, 5);
}

/* Add copies from a collection to an issue that is already catalogued (the form's duplicate warning).
 * Adds to that collection's count, or adds the collection to the record. The issue keeps its number. */
function addIssueCopies(q) {
  var lock = LockService.getDocumentLock(); lock.waitLock(30000);
  try {
    var c = collection_(q.collection);
    if (!c) throw new Error('Choose a collection.');
    var add = copiesOf_(q.copies), cells = null, total = 0;
    var n = editRows_('issues', function (r) { return r.identifier === q.id; }, function (r) {
      var list = holdings_(r), h = list.filter(function (x) { return x.key === c.key; })[0];
      if (h) h.copies += add; else { h = { key: c.key, source: c.source, location: c.location, copies: add }; list.push(h); }
      total = h.copies; cells = holdingCells_(list);
      var upd = { source: cells.source, location: cells.location, copies: cells.copies };
      upd.indexing_history = addHistory_(r.indexing_history, 'Edited', q.indexer);
      return upd;
    });
    if (!n) throw new Error('Issue ' + q.id + ' not found.');
    var arts = editRows_('articles', function (r) { return r.issue_id === q.id; }, function () { return cells; });
    return { identifier: q.id, collection: c.label, copies: total, articles: arts };
  } finally { lock.releaseLock(); }
}

function saveIssue(x) {
  if (x.edit_id) return updateIssue_(x);
  var lock = LockService.getDocumentLock(); lock.waitLock(20000);
  try {
    var mag = readTab_('periodicals').rows.filter(function (r) { return r.periodical_name === x.periodical_name; })[0];
    if (!mag) throw new Error('Choose a magazine from the list (add it first with New magazine).');
    if (!/^\d{4}$/.test(String(x.date || ''))) throw new Error('Enter the year as four digits.');
    if (!x.volume && !x.issue_number && !x.month) throw new Error('Enter at least a volume, an issue number or a month.');
    var issues = readTab_('issues').rows;
    var heading = issueHeading_(mag.periodical_name, x.volume, x.issue_number, x.month, x.date);
    var dup = issues.filter(function (r) { return headingKey_(r.source_heading) === headingKey_(heading); })[0];
    if (dup) throw new Error('This issue is already catalogued as ' + dup.identifier + ': ' + heading + '. Add your copies to that record instead.');
    var coll = collection_(x.collection || x.source || COLLECTIONS[0].key);
    if (!coll) throw new Error('Choose the collection this copy belongs to.');
    var copies = copiesOf_(x.copies === undefined || x.copies === '' ? 1 : x.copies);
    var identifier = nextIssueNumber_(issues, coll.prefix);
    var oid = nextObjectId_();
    appendRow_('issues', {
      objectid: oid.id, identifier: identifier, periodical_name: mag.periodical_name,
      volume: x.volume || '', issue_number: x.issue_number || '', month: x.month || '', date: x.date,
      source_heading: heading, title: heading, publisher: x.publisher || mag.publisher || '',
      pages: x.pages || '', language: x.language || mag.language || 'eng', filename: x.filename || '',
      link_external: x.link_external || '', availability: x.link_external ? 'Yes' : (x.availability || ''),
      copies: String(copies), location: coll.location, source: coll.source,
      type: 'Image;StillImage', format: 'image/jpg',
      access_conditions: x.access_conditions || '', rightsstatement: x.rightsstatement || '',
      indexing_history: today_() + ' (Created' + (x.indexer ? '; ' + x.indexer : '') + ')',
      originalorder: oid.order
    });
    return { identifier: identifier, heading: heading, collection: coll.label, copies: copies };
  } finally { lock.releaseLock(); }
}

/* ---------------- save: article ---------------- */

function saveArticle(a) {
  if (a.edit_id) return updateArticle_(a);
  var lock = LockService.getDocumentLock(); lock.waitLock(20000);
  try {
    var issue = readTab_('issues').rows.filter(function (r) { return r.identifier === a.issue_id; })[0];
    if (!issue) throw new Error('Choose the issue this article appeared in.');
    if (!String(a.title || '').trim()) throw new Error('Enter the article title.');
    if (!a.nature1) throw new Error('Choose a Nature 1 heading (article type).');
    var n = 0;
    readTab_('articles').rows.forEach(function (r) {
      if (r.issue_id === a.issue_id) { var m = String(r.article_identifier).match(/\.(\d+)$/); if (m) n = Math.max(n, parseInt(m[1], 10)); }
    });
    var articleId = a.issue_id + '.' + pad_(n + 1, 3);
    var oid = nextObjectId_();

    var added = addNewHeadings_(a);
    ensureColumn_('articles', 'lcsh_subject');

    var authors = a.authors || [];
    var first = authors[0] || {};
    var row = {
      objectid: oid.id, issue_id: a.issue_id, article_identifier: articleId, source_heading: issue.source_heading,
      pages: a.pages || '', title: a.title.trim(),
      creator: authors.map(function (p) { return p.heading; }).join('; '),
      'creator_last name': first.last || '', 'creator_first name': first.first || '',
      creator_combined: first.first ? first.first + ' ' + first.last : (first.last || ''),
      '2nd name': authors[1] ? authors[1].heading : '',
      nature1_heading: a.nature1, nature2_heading: (a.nature2 || []).join('; '), abstract: a.abstract || '',
      language: a.language || issue.language || 'eng',
      biographical_heading: (a.persons || []).join('; '), corporate_name_heading: (a.corporate || []).join('; '),
      film_description_heading: (a.films || []).join('; '), TV_description_heading: (a.tv || []).join('; '),
      subject: (a.subjects || []).join('; '), lcsh_subject: lcshList_(a.lcsh),
      filename: a.filename || '', link_external: issue.link_external || '',
      availability: issue.availability || '', copies: issue.copies || '', location: issue.location || '', source: issue.source || '',
      type: issue.type || 'Image;StillImage', format: issue.format || 'image/jpg',
      access_conditions: issue.access_conditions || '', rightsstatement: issue.rightsstatement || '',
      originalorder: oid.order
    };
    row.indexing_history = createdHistory_(row, a.indexer);
    appendRow_('articles', row);
    return { article_identifier: articleId, objectid: oid.id, added: added };
  } finally { lock.releaseLock(); }
}

/* ---------------- UPFI Newsclippings ---------------- */
/* Newspaper clippings are a separate collection beside the periodical index, with their own tabs:
 *   Clippings       one row per clipping (columns below; same heading columns as Articles)
 *   Vertical Files  one row per folder (VF0675 "1982 - Cain at Abel - Lino Brocka"), one folder per film
 *   Newspapers      one row per newspaper title ("Newspaper not identified" is always there)
 *   Clipping types  code and label (A Article, NI News item, PC Photo with caption, AD Advertisement…)
 * A clipping's ID is folder + mount sheet: VF0675-07, with a letter (VF0712-03a) only when one sheet holds two clippings.
 * Same rules as scripts/clippings_rules.py, which checks the tabs on every sync. A clipping shows on the
 * website only once it is checked (Checked by / Date checked, as for articles). */
var CLIP_COLS = ['clipping_id', 'vf_number', 'sheet', 'newspaper', 'date', 'date_note', 'edition', 'section', 'pages',
  'headline', 'headline_english', 'creator', 'column_name', 'clipping_type', 'language', 'film_description_heading',
  'biographical_heading', 'corporate_name_heading', 'subject', 'lcsh_subject', 'abstract', 'scans', 'condition',
  'access_conditions', 'indexing_history', 'checked_by', 'date_checked', 'thumbnail'];
var CLIP_TAB_COLS = {
  vfiles: ['vf_number', 'folder_title', 'film_description_heading', 'sheets', 'scanned', 'note'],
  newspapers: ['code', 'title', 'use_for', 'language', 'kind', 'place', 'years', 'earlier_title', 'later_title', 'note'],
  cliptypes: ['code', 'label']
};
var CLIP_TYPES = [['A', 'Article'], ['NI', 'News item'], ['CL', 'Column'], ['R', 'Review'], ['S', 'Short review'], ['I', 'Interview'],
  ['ED', 'Editorial'], ['O', 'Obituary'], ['CO', 'Correspondence'], ['FR', 'Festival report'], ['PC', 'Photo with caption'], ['AD', 'Advertisement']];
var CLIP_LANGUAGES = [['eng', 'English'], ['fil', 'Filipino'], ['fil; eng', 'Taglish (Filipino and English)'], ['ceb', 'Cebuano'], ['ilo', 'Ilocano'], ['hil', 'Hiligaynon']];
var NOT_IDENTIFIED = 'Newspaper not identified';
var CLIP_ACCESS = 'Thumbnail on the public site; full scan viewed in person only, in the UPFI Film Archives & Library reading room.';

function hasTab_(key) { return !!SpreadsheetApp.getActive().getSheetByName(TABS[key]); }
function readTabIf_(key) { return hasTab_(key) ? readTab_(key).rows : []; }

function getClippingData_(mode) {
  if (!hasTab_('clippings')) throw new Error('The Clippings tab is missing. Run UPFI Index → Set up clipping tabs first.');
  var out = { mode: mode, today: today_(), indexers: indexerNames_(), languages: CLIP_LANGUAGES, notIdentified: NOT_IDENTIFIED };
  var clips = readTab_('clippings').rows;
  var counts = {};
  clips.forEach(function (c) { counts[c.vf_number] = (counts[c.vf_number] || 0) + 1; });
  out.folders = readTabIf_('vfiles').map(function (f) {
    return { vf: f.vf_number, title: f.folder_title, film: f.film_description_heading, sheets: f.sheets, count: counts[f.vf_number] || 0 };
  }).sort(function (a, b) { return a.vf < b.vf ? -1 : 1; });
  var papers = readTabIf_('newspapers').map(function (n) { return n.title; }).filter(String);
  if (papers.indexOf(NOT_IDENTIFIED) < 0) papers.push(NOT_IDENTIFIED);
  out.papers = papers.sort(function (a, b) { return a === NOT_IDENTIFIED ? 1 : b === NOT_IDENTIFIED ? -1 : a.toLowerCase() < b.toLowerCase() ? -1 : 1; });
  var types = readTabIf_('cliptypes').map(function (t) { return [t.code + ' ' + t.label, t.label]; });
  out.types = types.length ? types : CLIP_TYPES.map(function (t) { return [t[0] + ' ' + t[1], t[1]]; });
  out.clippings = clips.map(function (c) {
    var ck = checkOf_(c);
    return { id: c.clipping_id, vf: c.vf_number, sheet: c.sheet, headline: c.headline, paper: c.newspaper, date: c.date || c.date_note,
      checked_by: ck.by, date_checked: ck.date };
  });
  if (mode === 'clipedit') return out;
  out.countries = readTab_('countries').rows.map(function (r) { return [r.code, r.country]; });
  out.authorities = {};
  ['persons', 'corporate', 'films', 'subjects'].forEach(function (k) {
    out.authorities[k] = readTab_(k).rows.map(function (r) { return [r.heading, r.use_for || '', r.broader || '', r.related || '', r.note || ''];
    });
  });
  var creators = {}, lc = {};
  clips.forEach(function (c) { String(c.creator || '').split(/\s*;\s*/).forEach(function (x) { if (x) creators[x] = 1; }); });
  readTab_('articles').rows.concat(clips).forEach(function (a) {
    String(a.lcsh_subject || '').split(/\s*;\s*/).forEach(function (h) { if (h) lc[h] = (lc[h] || 0) + 1; });
  });
  out.creators = Object.keys(creators).sort();
  out.lcsh = Object.keys(lc).sort().map(function (h) { return [h, lc[h]]; });
  return out;
}

function clipFields_(c) {
  var headline = String(c.headline || '').trim();
  if (!headline) throw new Error('Enter the headline as printed.');
  var paper = String(c.newspaper || '').trim();
  if (!paper) throw new Error('Choose the newspaper (or "' + NOT_IDENTIFIED + '").');
  var date = String(c.date || '').trim(), note = String(c.date_note || '').trim();
  if (date && !/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Error('Enter the full date as YYYY-MM-DD. If only the month or year is known, leave the date blank and write it in the date note, e.g. "[Oct. 1982]".');
  if (!date && !note) throw new Error('No date: say in the date note what is known, e.g. "[1982] from pencil note on mount".');
  if (paper === NOT_IDENTIFIED && !note) throw new Error('Newspaper not identified: say in the date note how the date was worked out.');
  if (!c.clipping_type) throw new Error('Choose the clipping type.');
  return {
    newspaper: paper, date: date, date_note: note, edition: c.edition || '', section: c.section || '', pages: String(c.pages || '').trim(),
    headline: headline, headline_english: String(c.headline_english || '').trim(), creator: String(c.creator || '').trim() || 'Unsigned',
    column_name: c.column_name || '', clipping_type: c.clipping_type, language: c.language || 'eng',
    film_description_heading: (c.films || []).join('; '), biographical_heading: (c.persons || []).join('; '),
    corporate_name_heading: (c.corporate || []).join('; '), subject: (c.subjects || []).join('; '), lcsh_subject: lcshList_(c.lcsh),
    abstract: c.abstract || '', condition: c.condition || ''
  };
}

/* New folders and newspapers typed into the clipping form go onto their tabs. */
function addClipLists_(c) {
  var added = [];
  if (c.new_folder && c.new_folder.vf_number) {
    var f = c.new_folder, vf = String(f.vf_number).trim().toUpperCase();
    if (!/^VF\d{4}$/.test(vf)) throw new Error('A Vertical File number is VF and four digits, e.g. VF0675.');
    if (!readTabIf_('vfiles').some(function (r) { return r.vf_number === vf; })) {
      appendRow_('vfiles', { vf_number: vf, folder_title: String(f.folder_title || '').trim(), film_description_heading: f.film_description_heading || '',
        sheets: f.sheets || '', scanned: f.scanned || '', note: 'Added from the clipping form ' + today_() + (c.indexer ? ' by ' + c.indexer : '') });
      added.push('Vertical Files: ' + vf);
    }
    c.vf_number = vf;
  }
  if (c.new_paper && c.new_paper.title) {
    var t = String(c.new_paper.title).trim();
    if (!readTabIf_('newspapers').some(function (r) { return r.title.toLowerCase() === t.toLowerCase(); })) {
      appendRow_('newspapers', { code: String(c.new_paper.code || '').trim().toUpperCase(), title: t, language: c.new_paper.language || '',
        note: 'Added from the clipping form ' + today_() + (c.indexer ? ' by ' + c.indexer : '') + ' — to be checked' });
      added.push('Newspapers: ' + t);
    }
    c.newspaper = t;
  }
  return added;
}

function saveClipping(c) {
  var lock = LockService.getDocumentLock(); lock.waitLock(30000);
  try {
    c.formName = 'clipping';
    if (c.edit_id) return updateClipping_(c);
    var added = addClipLists_(c);
    var vf = String(c.vf_number || '').trim();
    if (!readTabIf_('vfiles').some(function (r) { return r.vf_number === vf; })) throw new Error('Choose the Vertical File folder (or add a new one).');
    var n = parseInt(c.sheet, 10);
    if (!(n >= 1 && n <= 999)) throw new Error('Enter the mount sheet number (1, 2, 3…).');
    var letter = String(c.letter || '').trim().toLowerCase();
    if (!/^[a-z]?$/.test(letter)) throw new Error('The letter is a single a, b, c… (only when one sheet holds two clippings).');
    var sheet = pad_(n, 2), id = vf + '-' + sheet + letter;
    var rows = readTab_('clippings').rows;
    if (rows.some(function (r) { return r.clipping_id === id; })) throw new Error(id + ' is already catalogued. If this sheet holds a second clipping, give each one a letter (a, b).');
    if (!letter && rows.some(function (r) { return r.clipping_id.indexOf(vf + '-' + sheet) === 0; })) throw new Error('Sheet ' + sheet + ' already has lettered clippings: give this one the next letter.');
    var row = clipFields_(c);
    added = added.concat(addNewHeadings_(c));
    row.clipping_id = id; row.vf_number = vf; row.sheet = sheet;
    row.scans = String(c.scans || '').trim() || (vf + '-' + sheet + '.pdf');
    row.thumbnail = clipThumbUrl_(c.thumbnail);
    if (row.thumbnail) ensureColumn_('clippings', 'thumbnail');
    row.access_conditions = CLIP_ACCESS;
    row.indexing_history = createdHistory_(row, c.indexer);
    appendRow_('clippings', row);
    return { clipping_id: id, added: added };
  } finally { lock.releaseLock(); }
}

function updateClipping_(c) {
  var id = c.edit_id, added = addClipLists_(c), checkedNow = null;
  var fields = clipFields_(c);
  added = added.concat(addNewHeadings_(c));
  if (c.thumbnail) ensureColumn_('clippings', 'thumbnail');
  var n = editRows_('clippings', function (r) { return r.clipping_id === id; }, function (r) {
    var upd = {};
    Object.keys(fields).forEach(function (k) { upd[k] = fields[k]; });
    if (c.scans !== undefined) upd.scans = String(c.scans || '').trim() || r.scans;
    if (c.thumbnail) upd.thumbnail = clipThumbUrl_(c.thumbnail);
    upd.indexing_history = articleHistory_(r, upd, c.indexer);
    if (upd.indexing_history === String(r.indexing_history || '')) delete upd.indexing_history;
    if (c.checked_by !== undefined) {
      var ck = checkUpdate_({ checked_by: r.checked_by, date_checked: r.date_checked, indexing_history: upd.indexing_history || r.indexing_history },
        c.checked_by, c.date_checked, c.indexer);
      if (ck) { Object.keys(ck).forEach(function (k) { upd[k] = ck[k]; }); checkedNow = ck; }
    }
    return upd;
  });
  if (!n && !readTab_('clippings').rows.some(function (r) { return r.clipping_id === id; })) throw new Error('Clipping ' + id + ' not found.');
  return { clipping_id: id, added: added, edited: true, checked: checkedNow };
}

/* Clipping scans from the form. The form makes the thumbnail in the browser (fitted in 480 px, faint UPFI logo
 * lower right, as scripts/make_clipping_thumbs.py does) and sends it here with the original scan.
 *   thumbnail  -> Drive folder "UPFI Newsclippings - thumbnails", shared "anyone with the link" so the sync can
 *                 copy it to objects/web/clippings/ (the only image the public sees)
 *   full scan  -> Drive folder "UPFI Newsclippings - full scans (private)", NOT shared: for requests in the reading room
 * The row's thumbnail column keeps the thumbnail's address; the scans column keeps the scan's file name. */
function clipFolder_(prop, name) {
  var props = PropertiesService.getScriptProperties(), id = props.getProperty(prop);
  if (id) { try { return DriveApp.getFolderById(id); } catch (e) { /* folder deleted: make a new one */ } }
  var folder = DriveApp.createFolder(name);
  props.setProperty(prop, folder.getId());
  return folder;
}

function clipThumbUrl_(u) {
  u = String(u || '').trim();
  if (u && !/^https:\/\//.test(u)) throw new Error('The thumbnail must be an https:// address (use the Scan upload in the form).');
  return u;
}

function uploadClippingImages(u) {
  var sid = String(u.sheet_id || '').trim();
  if (!/^VF\d{4}-\d{2,3}$/.test(sid)) throw new Error('Choose the folder and sheet first, so the scan can be named (e.g. VF0675-07).');
  var stamp = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyyMMdd-HHmmss');
  var t = String(u.thumb || '').match(/^data:(image\/(jpeg|png|webp));base64,(.+)$/);
  if (!t) throw new Error('The thumbnail could not be made from that file. Use a PDF, JPEG or PNG scan.');
  var tb = Utilities.base64Decode(t[3]);
  if (tb.length > 2 * 1024 * 1024) throw new Error('The thumbnail is too large.');
  var thumb = clipFolder_('clipThumbFolderId', 'UPFI Newsclippings - thumbnails')
    .createFile(Utilities.newBlob(tb, t[1], sid + '_' + stamp + '.' + (t[2] === 'jpeg' ? 'jpg' : t[2])));
  try {
    thumb.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
  } catch (e) {
    throw new Error('The thumbnail was saved to Drive, but Drive would not share it by link, so the website cannot copy it. Check your Google account\'s sharing settings.');
  }
  var out = { sheet_id: sid, thumbnail: 'https://lh3.googleusercontent.com/d/' + thumb.getId(), scan: '' };
  if (u.scan) {
    var m = String(u.scan).match(/^data:(application\/pdf|image\/(?:jpeg|png|webp|tiff));base64,(.+)$/);
    if (!m) throw new Error('The full scan must be a PDF, JPEG, PNG or TIFF file.');
    var bytes = Utilities.base64Decode(m[2]);
    if (bytes.length > 25 * 1024 * 1024) throw new Error('That scan is over 25 MB. Save it at a lower resolution and try again.');
    var ext = { 'application/pdf': 'pdf', 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/tiff': 'tif' }[m[1]];
    var folder = clipFolder_('clipScanFolderId', 'UPFI Newsclippings - full scans (private)');
    var name = sid + '.' + ext, old = folder.getFilesByName(name);
    while (old.hasNext()) old.next().setName(sid + '_replaced-' + stamp + '.' + ext); // keep earlier scans, renamed
    folder.createFile(Utilities.newBlob(bytes, m[1], name)); // private: not shared
    out.scan = name;
  }
  return out;
}

/* Menu: make the clipping tabs if they are missing, and (re)set their dropdowns. Safe to run again. */
function setupClippings() {
  var ss = SpreadsheetApp.getActive(), made = [];
  var cols = { clippings: CLIP_COLS, vfiles: CLIP_TAB_COLS.vfiles, newspapers: CLIP_TAB_COLS.newspapers, cliptypes: CLIP_TAB_COLS.cliptypes };
  Object.keys(cols).forEach(function (k) {
    var sh = ss.getSheetByName(TABS[k]);
    if (!sh) {
      sh = ss.insertSheet(TABS[k]);
      sh.getRange(1, 1, sh.getMaxRows(), Math.max(cols[k].length, 1)).setNumberFormat('@');
      sh.getRange(1, 1, 1, cols[k].length).setValues([cols[k]]).setFontWeight('bold');
      sh.setFrozenRows(1);
      made.push(TABS[k]);
    } else {
      cols[k].forEach(function (c) { ensureColumn_(k, c); });
    }
  });
  if (made.indexOf(TABS.cliptypes) > -1) sheet_('cliptypes').getRange(2, 1, CLIP_TYPES.length, 2).setValues(CLIP_TYPES);
  if (made.indexOf(TABS.newspapers) > -1) appendRow_('newspapers', { code: 'NI', title: NOT_IDENTIFIED, note: 'For clippings with no dateline strip or masthead' });
  var sh = sheet_('clippings'), headers = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].map(function (h) { return String(h).trim(); });
  var rows = Math.max(sh.getMaxRows() - 1, 1);
  function col(name) { return sh.getRange(2, headers.indexOf(name) + 1, rows, 1); }
  col('vf_number').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInRange(sheet_('vfiles').getRange('A2:A'), true).setAllowInvalid(true).build());
  col('newspaper').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInRange(sheet_('newspapers').getRange('B2:B'), true).setAllowInvalid(true).build());
  var types = readTab_('cliptypes').rows.map(function (t) { return t.code + ' ' + t.label; });
  col('clipping_type').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(types, true).setAllowInvalid(true).build());
  col('language').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(CLIP_LANGUAGES.map(function (l) { return l[0]; }), true).setAllowInvalid(true).build());
  col('checked_by').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(indexerNames_(), true).setAllowInvalid(true)
    .setHelpText('Pick who checked this clipping. Date checked and the indexing history are filled in for you. Only checked clippings appear on the website.').build());
  col('date_checked').setNumberFormat('@');
  SpreadsheetApp.getUi().alert('Clipping tabs are set up', (made.length ? 'Made: ' + made.join(', ') + '. ' : 'All four tabs were already there. ') +
    'The Clippings tab has dropdowns for folder, newspaper, type, language and Checked by.\n\n' +
    'Add clippings with UPFI Index → New clipping…', SpreadsheetApp.getUi().ButtonSet.OK);
}

/* ---------------- draft articles (from Crossref and the web) ---------------- */
/* drafts/crossref-articles.csv and drafts/web-articles.csv are written by the GitHub Actions
 * "Draft articles from Crossref" and "Draft articles from the web" (HKFA Newsletter pages, BOMB's website, Internet Archive scans).
 * Import loads new drafts into the Draft articles tab (ticks and edits already there are kept).
 * A cataloguer checks each row (check_url opens the page to compare with), chooses its Nature 1
 * heading, ticks "add", and then "Add ticked drafts to Articles" turns the ticked rows into article records. */
var DRAFT_TAB = 'Draft articles';
var DRAFT_BASE = 'https://raw.githubusercontent.com/mrlessegers/periodicals-sandbox/main/drafts/';
var DRAFT_FILES = ['crossref-articles.csv', 'web-articles.csv'];
var DRAFT_COLS = ['add', 'nature1_heading', 'issue_id', 'source_heading', 'pages', 'title', 'creator', 'note', 'check_url',
  'abstract', 'link_external', 'doi', 'source'];

function draftSheet_() {
  var ss = SpreadsheetApp.getActive(), sh = ss.getSheetByName(DRAFT_TAB);
  if (!sh) {
    sh = ss.insertSheet(DRAFT_TAB);
    sh.getRange(1, 1, 1, DRAFT_COLS.length).setValues([DRAFT_COLS]).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
  var head = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].map(String);
  var missing = DRAFT_COLS.filter(function (c) { return head.indexOf(c) < 0; });
  if (missing.length) { // a tab made by an earlier version of this script
    if (sh.getMaxColumns() < head.length + missing.length) sh.insertColumnsAfter(sh.getMaxColumns(), head.length + missing.length - sh.getMaxColumns());
    sh.getRange(1, head.length + 1, 1, missing.length).setValues([missing]).setFontWeight('bold');
  }
  return sh;
}

function draftKey_(o) {
  var doi = String(o.doi || '').toLowerCase();
  return doi ? 'doi:' + doi : String(o.issue_id || '') + '|' + String(o.check_url || '') + '|' + String(o.title || '').toLowerCase();
}

function importDraftArticles() {
  var ui = SpreadsheetApp.getUi();
  var csvRows = [];
  DRAFT_FILES.forEach(function (f) {
    var res = UrlFetchApp.fetch(DRAFT_BASE + f, { muteHttpExceptions: true });
    if (res.getResponseCode() !== 200) return;
    var csv = Utilities.parseCsv(res.getContentText('UTF-8')), head = csv.shift();
    csv.forEach(function (row) { var o = {}; head.forEach(function (h, i) { o[h] = row[i]; }); csvRows.push(o); });
  });
  if (!csvRows.length) {
    ui.alert('No drafts yet', 'Run the "Draft articles from Crossref" or "Draft articles from the web" action on GitHub first (Actions tab → Run workflow).', ui.ButtonSet.OK);
    return;
  }
  var inArticles = {}, issuesWithArticles = {};
  readTab_('articles').rows.forEach(function (r) {
    issuesWithArticles[r.issue_id] = 1;
    var m = String(r.link_external || '').match(/doi\.org\/(.+)$/); if (m) inArticles['doi:' + m[1].toLowerCase()] = 1;
  });
  var sh = draftSheet_();
  var values = sh.getDataRange().getValues(), headers = values.shift().map(String);
  var have = {};
  values.forEach(function (r) { var o = {}; headers.forEach(function (h, i) { o[h] = r[i]; }); have[draftKey_(o)] = 1; });
  var types = readTab_('nature1').rows.map(function (r) { return r.code + ' ' + r.label; });
  var add = [], skipped = 0;
  csvRows.forEach(function (o) {
    var key = draftKey_(o);
    if (have[key] || inArticles[key]) return;
    if (issuesWithArticles[o.issue_id]) { skipped++; return; }
    have[key] = 1;
    if (o.nature1_heading && types.indexOf(o.nature1_heading) < 0) o.nature1_heading = '';
    add.push(headers.map(function (h) { return h === 'add' ? false : (o[h] === undefined ? '' : cellText_(o[h])); }));
  });
  if (add.length) {
    var start = sh.getLastRow() + 1;
    sh.getRange(start, 2, add.length, headers.length - 1).setNumberFormat('@'); // keep "05", "1-2" as typed
    sh.getRange(start, 1, add.length, headers.length).setValues(add);
    sh.getRange(start, headers.indexOf('add') + 1, add.length, 1).insertCheckboxes();
    sh.getRange(start, headers.indexOf('nature1_heading') + 1, add.length, 1)
      .setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(types, true).setAllowInvalid(false).build());
  }
  ui.alert('Draft articles', add.length + ' new draft article' + (add.length === 1 ? '' : 's') + ' added to the "' + DRAFT_TAB + '" tab.' +
    (skipped ? '\n' + skipped + ' skipped because their issue now has articles.' : '') +
    '\n\nCheck each row against the magazine (check_url opens the page), fill in what is missing (pages, authors), choose its Nature 1 heading, tick "add", then use UPFI Index → Add ticked drafts to Articles.', ui.ButtonSet.OK);
}

function addTickedDrafts() {
  var ui = SpreadsheetApp.getUi();
  var sh = SpreadsheetApp.getActive().getSheetByName(DRAFT_TAB);
  if (!sh) { ui.alert('There is no "' + DRAFT_TAB + '" tab yet. Use Import draft articles first.'); return; }
  var values = sh.getDataRange().getDisplayValues(), headers = values.shift().map(String);
  var col = function (r, h) { return String(r[headers.indexOf(h)] || '').trim(); };
  var ticked = [], missing = 0;
  values.forEach(function (r, i) {
    if (col(r, 'add').toUpperCase() !== 'TRUE') return;
    if (!col(r, 'nature1_heading') || !col(r, 'title')) { missing++; return; }
    ticked.push({ row: i + 2, r: r });
  });
  if (!ticked.length) { ui.alert('No ticked drafts' + (missing ? ' with a Nature 1 heading and a title (' + missing + ' ticked rows need them)' : '') + '.'); return; }
  var who = ui.prompt('Add ' + ticked.length + ' article' + (ticked.length === 1 ? '' : 's'), 'Indexer name for the record history (e.g. A. Mendizabal):', ui.ButtonSet.OK_CANCEL);
  if (who.getSelectedButton() !== ui.Button.OK) return;
  var indexer = who.getResponseText().trim();

  var lock = LockService.getDocumentLock(); lock.waitLock(30000);
  try {
    var issues = {}; readTab_('issues').rows.forEach(function (r) { issues[r.identifier] = r; });
    var arts = readTab_('articles'), nextNo = {}, maxObj = 0;
    arts.rows.forEach(function (r) {
      var m = String(r.article_identifier).match(/\.(\d+)$/); if (m) nextNo[r.issue_id] = Math.max(nextNo[r.issue_id] || 0, parseInt(m[1], 10));
    });
    var first = nextObjectId_(); maxObj = parseInt(first.order, 10) - 1;
    ensureColumn_('articles', 'lcsh_subject');
    var ash = sheet_('articles'), aheaders = ash.getRange(1, 1, 1, ash.getLastColumn()).getValues()[0].map(String);
    var out = [], done = [], noIssue = 0;
    ticked.forEach(function (t) {
      var r = t.r, issue = issues[col(r, 'issue_id')];
      if (!issue) { noIssue++; return; }
      var n = (nextNo[issue.identifier] || 0) + 1; nextNo[issue.identifier] = n;
      maxObj++;
      var authors = col(r, 'creator') ? col(r, 'creator').split(/\s*;\s*/) : [];
      var fp = (authors[0] || '').split(/\s*,\s*/);
      var o = {
        objectid: OBJECT_PREFIX + pad_(maxObj, 6), issue_id: issue.identifier, article_identifier: issue.identifier + '.' + pad_(n, 3),
        source_heading: issue.source_heading, pages: col(r, 'pages'), title: col(r, 'title'), creator: authors.join('; '),
        'creator_last name': fp[0] || '', 'creator_first name': fp.slice(1).join(', '),
        creator_combined: fp[1] ? fp.slice(1).join(', ') + ' ' + fp[0] : (fp[0] || ''), '2nd name': authors[1] || '',
        nature1_heading: col(r, 'nature1_heading'), abstract: col(r, 'abstract'), language: issue.language || 'eng',
        link_external: col(r, 'link_external'), availability: issue.availability || '', copies: issue.copies || '', location: issue.location || '',
        source: issue.source || '', type: issue.type || 'Image;StillImage', format: issue.format || 'image/jpg',
        access_conditions: issue.access_conditions || '', rightsstatement: issue.rightsstatement || '',
        indexing_history: today_() + ' (Created from ' + (col(r, 'source') || 'draft') + (indexer ? '; ' + indexer : '') + ')', originalorder: pad_(maxObj, 7)
      };
      out.push(aheaders.map(function (h) { return o[h] === undefined ? '' : cellText_(o[h]); }));
      done.push(t.row);
    });
    if (out.length) {
      var range = ash.getRange(ash.getLastRow() + 1, 1, out.length, aheaders.length);
      range.setNumberFormat('@'); range.setValues(out);
      done.sort(function (a, b) { return b - a; }).forEach(function (row) { sh.deleteRow(row); });
    }
  } finally { lock.releaseLock(); }
  ui.alert('Added ' + out.length + ' article record' + (out.length === 1 ? '' : 's') + ' to Articles.' +
    (missing ? '\n' + missing + ' ticked rows were left: they need a Nature 1 heading and a title.' : '') +
    (noIssue ? '\n' + noIssue + ' rows were left: their issue is no longer on the Issues tab.' : '') +
    '\nThey appear on the website after the next hourly sync.');
}

/* ---------------- FIAF authority import ---------------- */

function importFiafAuthorities() {
  var ui = SpreadsheetApp.getUi();
  var ok = ui.alert('Import FIAF authority lists',
    'Merge the FIAF general subject headings and film corporate names into the Subjects and Corporate bodies tabs?\n\n' +
    'Existing headings are kept; FIAF entries add "use for" forms, broader and related terms and scope notes.', ui.ButtonSet.OK_CANCEL);
  if (ok !== ui.Button.OK) return;
  var report = [['subjects', 'subjects.csv'], ['corporate', 'corporate_bodies.csv']].map(function (p) {
    return TABS[p[0]] + ': ' + mergeAuthority_(p[0], FIAF_BASE + p[1]);
  });
  ui.alert('Import finished', report.join('\n'), ui.ButtonSet.OK);
}

function mergeAuthority_(key, url) {
  var csv = Utilities.parseCsv(UrlFetchApp.fetch(url).getContentText('UTF-8'));
  var fh = csv.shift();
  var sh = sheet_(key);
  var tab = readTab_(key);
  var headers = tab.headers.slice();
  ['broader', 'related', 'source'].forEach(function (c) { if (headers.indexOf(c) < 0) headers.push(c); });
  var byHeading = {};
  tab.rows.forEach(function (r) { byHeading[r.heading] = r; if (!r.source) r.source = 'UPFI local'; });
  var added = 0, updated = 0;
  csv.forEach(function (row) {
    var f = {}; fh.forEach(function (h, i) { f[h] = row[i]; });
    var r = byHeading[f.heading];
    if (!r) { r = { heading: f.heading, times_used: '0' }; byHeading[f.heading] = r; tab.rows.push(r); added++; } else updated++;
    var uf = {};
    String(r.use_for || '').split(/\s*;\s*/).concat(String(f.use_for || '').split(/\s*;\s*/)).forEach(function (u) { if (u) uf[u] = 1; });
    r.use_for = Object.keys(uf).sort().join('; ');
    r.broader = r.broader || f.broader; r.related = r.related || f.related; r.note = r.note || f.note;
    r.source = 'FIAF';
  });
  tab.rows.sort(function (a, b) { return a.heading.toLowerCase() < b.heading.toLowerCase() ? -1 : 1; });
  var values = [headers].concat(tab.rows.map(function (r) { return headers.map(function (h) { return r[h] === undefined ? '' : cellText_(r[h]); }); }));
  if (sh.getMaxRows() < values.length + 50) sh.insertRowsAfter(sh.getMaxRows(), values.length + 50 - sh.getMaxRows());
  if (sh.getMaxColumns() < headers.length) sh.insertColumnsAfter(sh.getMaxColumns(), headers.length - sh.getMaxColumns());
  sh.clearContents();
  var range = sh.getRange(1, 1, values.length, headers.length);
  range.setNumberFormat('@');
  range.setValues(values);
  return added + ' added, ' + updated + ' updated, ' + tab.rows.length + ' in total';
}

/* ---------------- web app: the Catalogue page on the website ---------------- */
/*
 * Deploy > New deployment > Web app, "Execute as: Me", "Who has access: Anyone".
 * The page posts JSON as text/plain (no CORS preflight):
 *   { fn: 'getFormData', mode: 'article' }
 *   { fn: 'whoami', key: '…' }
 *   { fn: 'saveMagazine' | 'saveIssue' | 'saveArticle', key: '…', payload: {…} }
 * and gets back { ok: true, result: … } or { ok: false, error: '…' }.
 * Reading is open (the index is public anyway); every save needs a valid cataloguer key.
 */

function doGet(e) { return api_(e && e.parameter ? e.parameter : {}); }
function doPost(e) {
  var p = {};
  try { p = JSON.parse(e.postData.contents); } catch (x) { p = {}; }
  return api_(p);
}

function api_(p) {
  var out;
  try {
    var saves = { saveClipping: saveClipping, uploadClippingImages: uploadClippingImages, saveMagazine: saveMagazine, saveIssue: saveIssue, saveArticle: saveArticle, updateArticleFields: updateArticleFields, uploadCover: uploadCover, setIssueCover: setIssueCover, checkIssue: checkIssue, addIssueCopies: addIssueCopies };
    if (p.fn === 'getFormData') {
      out = getFormData(['magazine', 'issue', 'article', 'cover', 'edit', 'clipping', 'clipedit'].indexOf(p.mode) > -1 ? p.mode : 'article');
    } else if (p.fn === 'getRecord') {
      out = getRecord(p.payload || {});
    } else if (p.fn === 'getIssueArticles') {
      out = getIssueArticles(p.payload || {});
    } else if (p.fn === 'getSignInConfig') {
      out = getSignInConfig_();
    } else if (p.fn === 'signIn') {
      out = signIn_(p.payload || {});
    } else if (p.fn === 'signOut') {
      out = signOut_(p.session);
    } else if (p.fn === 'lookupLoc' || p.fn === 'lookupFilms' || p.fn === 'lookupLcsh') {
      auth_(p);
      out = ({ lookupLoc: lookupLoc, lookupFilms: lookupFilms, lookupLcsh: lookupLcsh })[p.fn](p.payload || {});
    } else if (p.fn === 'submitAccessRequest') {
      out = submitAccessRequest(p.payload || {});
    } else if (p.fn === 'listAccessRequests' || p.fn === 'updateAccessRequest') {
      var staff = checkRequestStaff_(auth_(p));
      out = (p.fn === 'listAccessRequests' ? listAccessRequests : updateAccessRequest)(p.payload || {}, staff);
    } else if (p.fn === 'whoami') {
      out = auth_(p);
    } else if (p.fn === 'listStaff' || p.fn === 'saveStaff' || p.fn === 'removeStaff' || p.fn === 'setKeysAllowed') {
      var admin = checkAdmin_(auth_(p));
      out = ({ listStaff: listStaff_, saveStaff: saveStaff_, removeStaff: removeStaff_, setKeysAllowed: setKeysAllowed_ })[p.fn](p.payload || {}, admin);
    } else if (saves[p.fn]) {
      var who = auth_(p).name;
      var payload = p.payload || {};
      if (!String(payload.indexer || '').trim()) payload.indexer = who;
      out = saves[p.fn](payload);
    } else {
      throw new Error('Unknown request.');
    }
    out = { ok: true, result: out };
  } catch (err) {
    out = { ok: false, error: err && err.message ? err.message : String(err) };
    if (err && err.signIn) out.signIn = true; // the website sends the person back to the sign-in page
  }
  return ContentService.createTextOutput(JSON.stringify(out)).setMimeType(ContentService.MimeType.JSON);
}

/* Keys are kept in the script's properties, never in the Sheet (the Sheet is shared for viewing).
 * Only a SHA-256 hash of each key is stored, so a key is shown once, when it is made. */
function keyStore_() {
  var raw = PropertiesService.getScriptProperties().getProperty('cataloguerKeys');
  return raw ? JSON.parse(raw) : {};
}
function saveKeyStore_(store) { PropertiesService.getScriptProperties().setProperty('cataloguerKeys', JSON.stringify(store)); }
function hash_(s) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(s), Utilities.Charset.UTF_8)
    .map(function (b) { return ('0' + ((b + 256) % 256).toString(16)).slice(-2); }).join('');
}
function checkKey_(key) {
  key = String(key || '').trim();
  if (!key) throw new Error('Enter your cataloguer key to save records.');
  var entry = keyStore_()[hash_(key)];
  if (!entry) throw new Error('That cataloguer key is not valid. Ask the index administrator for a new one.');
  return entry.name;
}
function keysOff_() { return PropertiesService.getScriptProperties().getProperty('keysOff') === '1'; }

/* ---------------- staff sign-in (Google accounts, admin and indexer roles) ----------------
 * The website shows Google's "Sign in with Google" button. Google gives the browser a signed ID token,
 * which this script checks with Google (tokeninfo) before trusting the email in it. If that email is on
 * the staff list, the script makes its own session token, valid for SESSION_DAYS, and the website sends it
 * with every call. Only a hash of each session token is stored (script properties, "sess_<hash>").
 * The staff list (email, name, role) is kept in the script's properties, not in the Sheet, because the
 * Sheet is shared for viewing. Removing someone, or changing their role, takes effect on their next call.
 *   admin    everything an indexer can do, plus access requests and managing staff accounts
 *   indexer  the cataloguing forms (new and edited records, covers, batch articles, lookups)
 */
var SESSION_DAYS = 14;
var STAFF_ROLES = ['admin', 'indexer'];

function staffStore_() { return JSON.parse(PropertiesService.getScriptProperties().getProperty('staff') || '{}'); }
function saveStaffStore_(store) { PropertiesService.getScriptProperties().setProperty('staff', JSON.stringify(store)); }
function normEmail_(e) { return String(e || '').trim().toLowerCase(); }
function signInError_(msg) { var e = new Error(msg); e.signIn = true; return e; }

function getSignInConfig_() {
  return { clientId: PropertiesService.getScriptProperties().getProperty('googleClientId') || '', keys: !keysOff_() };
}

function verifyGoogleToken_(idToken) {
  var clientId = PropertiesService.getScriptProperties().getProperty('googleClientId');
  if (!clientId) throw new Error('Google sign-in is not set up yet. In the Sheet: UPFI Index > Set up staff sign-in (Google)…');
  var res = UrlFetchApp.fetch('https://oauth2.googleapis.com/tokeninfo?id_token=' + encodeURIComponent(String(idToken || '')), { muteHttpExceptions: true });
  var t = {};
  try { t = JSON.parse(res.getContentText()); } catch (e) { t = {}; }
  if (res.getResponseCode() !== 200 || !t.email) throw new Error('Google could not confirm this sign-in. Please try again.');
  if (t.aud !== clientId) throw new Error('This sign-in was made for a different website. Please try again from the Catalogue page.');
  if (t.iss !== 'accounts.google.com' && t.iss !== 'https://accounts.google.com') throw new Error('This sign-in did not come from Google.');
  if (String(t.email_verified) !== 'true') throw new Error('Google has not verified the email address on this account.');
  if (Number(t.exp) * 1000 < Date.now()) throw new Error('This sign-in has expired. Please sign in again.');
  return normEmail_(t.email);
}

/* who = { kind: 'google', id: email } or { kind: 'key', id: hash of the key }. Throws if no longer allowed. */
function sessionUser_(who) {
  if (who.kind === 'google') {
    var s = staffStore_()[who.id];
    if (!s) throw signInError_(who.id + ' is not on the staff list any more. Ask an admin to add you.');
    return { name: s.name, role: s.role, email: who.id, kind: 'google', requests: canOpenRequests_(s.name, s.role, 'google') };
  }
  if (keysOff_()) throw signInError_('Cataloguer keys are no longer accepted. Sign in with your Google account.');
  var k = keyStore_()[who.id];
  if (!k) throw signInError_('That cataloguer key has been revoked. Sign in with your Google account, or ask an admin for help.');
  return { name: k.name, role: 'indexer', email: '', kind: 'key', requests: canOpenRequests_(k.name, 'indexer', 'key') };
}

function signIn_(p) {
  var who;
  if (p.credential) {
    var email = verifyGoogleToken_(p.credential);
    if (!staffStore_()[email]) throw new Error(email + ' is not on the staff list. Ask an admin to add this address under Staff accounts.');
    who = { kind: 'google', id: email };
  } else if (p.key) {
    if (keysOff_()) throw new Error('Cataloguer keys are no longer accepted. Sign in with your Google account.');
    checkKey_(p.key);
    who = { kind: 'key', id: hash_(String(p.key).trim()) };
  } else {
    throw new Error('Sign in with your Google account to continue.');
  }
  var me = sessionUser_(who);
  var token = Utilities.getUuid().replace(/-/g, '') + Utilities.getUuid().replace(/-/g, '');
  var exp = Date.now() + SESSION_DAYS * 864e5;
  pruneSessions_();
  PropertiesService.getScriptProperties().setProperty('sess_' + hash_(token), JSON.stringify({ kind: who.kind, id: who.id, exp: exp }));
  me.session = token;
  me.expires = exp;
  return me;
}

function signOut_(token) {
  if (token) PropertiesService.getScriptProperties().deleteProperty('sess_' + hash_(String(token)));
  return { signedOut: true };
}

function pruneSessions_() {
  var props = PropertiesService.getScriptProperties(), all = props.getProperties(), now = Date.now();
  Object.keys(all).forEach(function (k) {
    if (k.indexOf('sess_') !== 0) return;
    var s = {};
    try { s = JSON.parse(all[k]); } catch (e) { s = {}; }
    if (!(s.exp > now)) props.deleteProperty(k);
  });
}

/* The signed-in person for a website call: { name, role, email, kind, requests }.
 * Accepts a session token (p.session) or, for pages opened before the switch, a cataloguer key (p.key). */
function auth_(p) {
  if (p.session) {
    var props = PropertiesService.getScriptProperties(), k = 'sess_' + hash_(String(p.session));
    var raw = props.getProperty(k), s = raw ? JSON.parse(raw) : null;
    if (!s || !(s.exp > Date.now())) { if (s) props.deleteProperty(k); throw signInError_('Your sign-in has expired. Please sign in again.'); }
    try { return sessionUser_(s); } catch (e) { props.deleteProperty(k); throw e; }
  }
  if (p.key) {
    if (keysOff_()) throw signInError_('Cataloguer keys are no longer accepted. Sign in with your Google account.');
    var name = checkKey_(p.key);
    return { name: name, role: 'indexer', email: '', kind: 'key', requests: canOpenRequests_(name, 'indexer', 'key') };
  }
  throw signInError_('Sign in to save records.');
}

function checkAdmin_(me) {
  if (me.role !== 'admin') throw new Error('Only admins can manage staff accounts.');
  return me;
}

function listStaff_() {
  var store = staffStore_();
  var staff = Object.keys(store).sort().map(function (e) { return { email: e, name: store[e].name, role: store[e].role, added: store[e].added || '' }; });
  var keys = keyStore_();
  return { staff: staff, roles: STAFF_ROLES, keys: Object.keys(keys).map(function (h) { return { name: keys[h].name, created: keys[h].created }; }), keysAllowed: !keysOff_(), signInReady: !!getSignInConfig_().clientId };
}

function saveStaff_(p, me) {
  var email = normEmail_(p.email), name = String(p.name || '').trim(), role = String(p.role || '').trim();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) throw new Error('Enter the Google account\'s email address.');
  if (!name) throw new Error('Enter the name as it should appear in the indexing history (e.g. A. Mendizabal).');
  if (STAFF_ROLES.indexOf(role) < 0) throw new Error('Choose a role: admin or indexer.');
  var store = staffStore_();
  if (store[email] && store[email].role === 'admin' && role !== 'admin' && adminCount_(store) <= 1) throw new Error('This is the only admin account. Make someone else an admin first.');
  store[email] = { name: name, role: role, added: (store[email] && store[email].added) || today_() };
  saveStaffStore_(store);
  return listStaff_();
}

function removeStaff_(p, me) {
  var email = normEmail_(p.email), store = staffStore_();
  if (!store[email]) throw new Error(email + ' is not on the staff list.');
  if (store[email].role === 'admin' && adminCount_(store) <= 1) throw new Error('This is the only admin account. Make someone else an admin first.');
  delete store[email];
  saveStaffStore_(store);
  return listStaff_();
}

function setKeysAllowed_(p) {
  var props = PropertiesService.getScriptProperties();
  if (p.allowed) props.deleteProperty('keysOff'); else props.setProperty('keysOff', '1');
  return listStaff_();
}

function adminCount_(store) { return Object.keys(store).filter(function (e) { return store[e].role === 'admin'; }).length; }

/* Sheet menu: the Google sign-in ID (from Google Cloud) and the first admin. */
function setupStaffSignIn() {
  var ui = SpreadsheetApp.getUi(), props = PropertiesService.getScriptProperties();
  var cur = props.getProperty('googleClientId') || '';
  var r = ui.prompt('Set up staff sign-in (Google)',
    'Paste the OAuth Client ID from Google Cloud (it ends in .apps.googleusercontent.com). See apps-script/README.md, "Staff sign-in".' +
    (cur ? '\n\nNow: ' + cur + '\nLeave blank to keep it.' : ''), ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  var id = r.getResponseText().trim();
  if (id) {
    if (!/\.apps\.googleusercontent\.com$/.test(id)) { ui.alert('That does not look like a Client ID. It should end in .apps.googleusercontent.com.'); return; }
    props.setProperty('googleClientId', id);
  } else if (!cur) return;
  if (!adminCount_(staffStore_())) {
    ui.alert('Now add the first admin: you.');
    if (!addStaffFromMenu_('admin')) return;
  }
  UrlFetchApp.fetch('https://oauth2.googleapis.com/tokeninfo', { muteHttpExceptions: true }); // asks for the "connect to an external service" permission now
  ui.alert('Staff sign-in is set up',
    'Staff now sign in on the website\'s Catalogue page with their Google account. Add more people under UPFI Index > Staff accounts…, ' +
    'or from the Staff tab on the Catalogue page when you are signed in as an admin.\n\n' +
    'If this is a new version of the script, publish it: Deploy > Manage deployments > Edit > Version: New version > Deploy.', ui.ButtonSet.OK);
}

function addStaffFromMenu_(role) {
  var ui = SpreadsheetApp.getUi();
  var a = ui.prompt('Staff account', 'Google account email (UPFI or personal Gmail):', ui.ButtonSet.OK_CANCEL);
  if (a.getSelectedButton() !== ui.Button.OK || !a.getResponseText().trim()) return false;
  var b = ui.prompt('Staff account', 'Name as it should appear in the indexing history (e.g. A. Mendizabal):', ui.ButtonSet.OK_CANCEL);
  if (b.getSelectedButton() !== ui.Button.OK || !b.getResponseText().trim()) return false;
  if (!role) {
    var c = ui.prompt('Staff account', 'Role: type admin or indexer.', ui.ButtonSet.OK_CANCEL);
    if (c.getSelectedButton() !== ui.Button.OK) return false;
    role = c.getResponseText().trim().toLowerCase();
  }
  try { saveStaff_({ email: a.getResponseText(), name: b.getResponseText(), role: role }, null); }
  catch (e) { ui.alert(e.message); return false; }
  return true;
}

function manageStaffAccounts() {
  var ui = SpreadsheetApp.getUi(), list = listStaff_().staff;
  var text = list.length ? list.map(function (s, i) { return (i + 1) + '. ' + s.name + ', ' + s.email + ' (' + s.role + ')'; }).join('\n') : 'No staff accounts yet.';
  var r = ui.prompt('Staff accounts', text + '\n\nType ADD to add or change an account (same email = change), or a number to remove that account. Leave blank to close.', ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  var t = r.getResponseText().trim();
  if (/^add$/i.test(t)) { if (addStaffFromMenu_()) ui.alert('Saved.'); return; }
  var n = parseInt(t, 10);
  if (!n || n < 1 || n > list.length) return;
  try { removeStaff_({ email: list[n - 1].email }, null); ui.alert('Removed ' + list[n - 1].name + '.'); }
  catch (e) { ui.alert(e.message); }
}

function addCataloguerKey() {
  var ui = SpreadsheetApp.getUi();
  var r = ui.prompt('Add a cataloguer key', 'Indexer\'s name as it should appear in the indexing history (e.g. A. Mendizabal):', ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  var name = r.getResponseText().trim();
  if (!name) return;
  var key = Utilities.getUuid().replace(/-/g, '').slice(0, 20);
  var store = keyStore_();
  store[hash_(key)] = { name: name, created: today_() };
  saveKeyStore_(store);
  ui.alert('Key for ' + name, 'Give this key to ' + name + '. It is shown only once:\n\n' + key +
    '\n\nThey paste it into the "Cataloguer key" box on the Catalogue page. Revoke it any time from UPFI Index > Cataloguer keys.', ui.ButtonSet.OK);
}

function manageCataloguerKeys() {
  var ui = SpreadsheetApp.getUi();
  var store = keyStore_(), hashes = Object.keys(store);
  if (!hashes.length) { ui.alert('No cataloguer keys yet. Use UPFI Index > Add a cataloguer key…'); return; }
  var list = hashes.map(function (h, i) { return (i + 1) + '. ' + store[h].name + ' (made ' + store[h].created + ')'; }).join('\n');
  var off = keysOff_();
  var r = ui.prompt('Cataloguer keys', list + '\n\nKeys are ' + (off ? 'TURNED OFF: only Google sign-in works on the website.' : 'accepted on the website.') +
    '\n\nTo revoke a key, type its number. Type ' + (off ? 'ON to accept keys again' : 'OFF to stop accepting all keys (staff then sign in with Google)') +
    '. Leave blank to close.', ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  var t = r.getResponseText().trim().toUpperCase();
  if (t === 'OFF' || t === 'ON') { setKeysAllowed_({ allowed: t === 'ON' }); ui.alert(t === 'ON' ? 'Cataloguer keys are accepted again.' : 'Cataloguer keys are turned off. Staff sign in with Google.'); return; }
  var n = parseInt(t, 10);
  if (!n || n < 1 || n > hashes.length) return;
  var who = store[hashes[n - 1]].name;
  delete store[hashes[n - 1]];
  saveKeyStore_(store);
  ui.alert('Revoked the key for ' + who + '.');
}

/* ---------------- issue covers ---------------- */
/* Uploaded covers go to a Drive folder of the script owner, shared "anyone with the link can view",
 * and the issue's filename column gets a direct image link to the file. */

function coverFolder_() {
  var props = PropertiesService.getScriptProperties(), id = props.getProperty('coverFolderId');
  if (id) { try { return DriveApp.getFolderById(id); } catch (e) { /* folder deleted: make a new one */ } }
  var folder = DriveApp.createFolder('UPFI Periodical Index - issue covers');
  props.setProperty('coverFolderId', folder.getId());
  return folder;
}

function uploadCover(u) {
  var m = String(u.data || '').match(/^data:(image\/(jpeg|png|webp));base64,(.+)$/);
  if (!m) throw new Error('Choose a JPEG, PNG or WebP image.');
  var bytes = Utilities.base64Decode(m[3]);
  if (bytes.length > 10 * 1024 * 1024) throw new Error('That image is over 10 MB. Use a smaller scan.');
  var base = String(u.issue_id || 'cover').replace(/[^A-Za-z0-9._-]/g, '');
  var name = base + '_' + Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyyMMdd-HHmmss') + '.' + (m[2] === 'jpeg' ? 'jpg' : m[2]);
  var file = coverFolder_().createFile(Utilities.newBlob(bytes, m[1], name));
  try {
    file.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
  } catch (e) {
    throw new Error('The image was saved to Drive, but Drive would not share it publicly, so the website could not show it. Check your Google account\'s sharing settings.');
  }
  return { url: 'https://lh3.googleusercontent.com/d/' + file.getId(), name: name };
}

function setIssueCover(c) {
  var id = String(c.issue_id || '').trim(), url = String(c.url || '').trim();
  if (!id) throw new Error('Choose the issue.');
  if (url && !/^https:\/\//.test(url)) throw new Error('The cover must be an https:// web address.');
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var sh = sheet_('issues'), values = sh.getDataRange().getDisplayValues(), headers = values[0];
    var idCol = headers.indexOf('identifier'), fileCol = headers.indexOf('filename');
    if (idCol < 0 || fileCol < 0) throw new Error('The Issues tab needs identifier and filename columns.');
    for (var r = 1; r < values.length; r++) {
      if (values[r][idCol] === id) {
        sh.getRange(r + 1, fileCol + 1).setNumberFormat('@').setValue(url);
        return { issue_id: id, url: url, heading: values[r][headers.indexOf('source_heading')] };
      }
    }
    throw new Error('Issue ' + id + ' is not in the Issues tab.');
  } finally {
    lock.releaseLock();
  }
}

/* ---------------- editing existing records ---------------- */
/* The forms load a record with getRecord, and save it back through saveMagazine / saveIssue /
 * saveArticle with edit_id set to the record's key (magazine name, issue identifier, article identifier).
 * Only the fields the form shows are changed; every edit is added to the record's indexing history. */

function getRecord(q) {
  var kind = q.kind, id = String(q.id || '');
  if (kind === 'magazine') {
    var m = readTab_('periodicals').rows.filter(function (r) { return r.periodical_name === id; })[0];
    if (!m) throw new Error('Magazine "' + id + '" not found.');
    return { kind: kind, id: id, record: m };
  }
  if (kind === 'issue') {
    var i = readTab_('issues').rows.filter(function (r) { return r.identifier === id; })[0];
    if (!i) throw new Error('Issue ' + id + ' not found.');
    return { kind: kind, id: id, record: i };
  }
  if (kind === 'article') {
    var a = readTab_('articles').rows.filter(function (r) { return r.article_identifier === id || r.objectid === id; })[0];
    if (!a) throw new Error('Article ' + id + ' not found.');
    return { kind: kind, id: a.article_identifier, record: a };
  }
  if (kind === 'clipping') {
    var c = readTab_('clippings').rows.filter(function (r) { return r.clipping_id === id; })[0];
    if (!c) throw new Error('Clipping ' + id + ' not found.');
    return { kind: kind, id: id, record: c };
  }
  throw new Error('Unknown record type.');
}

/* Add batch articles: update only the table's columns of an existing article
 * (title, creator, pages, Nature 1/2, abstract, language). Headings, LCSH, page image and checks are kept. */
function updateArticleFields(a) {
  var lock = LockService.getDocumentLock(); lock.waitLock(30000);
  try {
    var id = a.id;
    if (!String(a.title || '').trim()) throw new Error('Enter the article title.');
    if (!a.nature1) throw new Error('Choose a Nature 1 heading (article type).');
    var authors = a.authors || [], first = authors[0] || {}, found = false;
    editRows_('articles', function (r) { return r.article_identifier === id; }, function (r) {
      found = true;
      var upd = {
        title: String(a.title).trim(), pages: a.pages || '',
        creator: authors.map(function (p) { return p.heading; }).join('; '),
        nature1_heading: a.nature1, nature2_heading: a.nature2 || '', abstract: a.abstract || '', language: a.language || r.language || 'eng'
      };
      if (upd.creator !== r.creator) {
        upd['creator_last name'] = first.last || ''; upd['creator_first name'] = first.first || '';
        upd.creator_combined = first.first ? first.first + ' ' + first.last : (first.last || '');
        upd['2nd name'] = authors[1] ? authors[1].heading : '';
      }
      if (changes_(r, upd)) upd.indexing_history = history_(r.indexing_history, a.indexer);
      return upd;
    });
    if (!found) throw new Error('Article ' + id + ' not found.');
    return { article_identifier: id };
  } finally { lock.releaseLock(); }
}

function getIssueArticles(q) {
  return readTab_('articles').rows.filter(function (r) { return r.issue_id === q.issue_id; }).map(function (r) {
    var ck = checkOf_(r);
    return { id: r.article_identifier, pages: r.pages, title: r.title, creator: r.creator, checked_by: ck.by, date_checked: ck.date,
      nature1: r.nature1_heading, nature2: r.nature2_heading, abstract: r.abstract, language: r.language };
  });
}

function history_(old, who) { return addHistory_(old, 'Edited', who); }

/* "Indexed" means the article has subject headings (FIAF subjects, LCSH, films, TV, people, organisations).
 * A new article is logged "Created"; "Indexed" is added only when headings are added,
 * whether at creation or in a later edit. Other changes are logged "Edited". */
var HEADING_COLS = ['subject', 'lcsh_subject', 'biographical_heading', 'corporate_name_heading',
  'film_description_heading', 'TV_description_heading'];

function headingSet_(v) {
  return String(v == null ? '' : v).split(/\s*;\s*/).map(function (x) { return x.trim(); }).filter(String);
}

/* True when the new value holds a heading the old one did not. */
function headingsAdded_(oldVal, newVal) {
  var before = headingSet_(oldVal);
  return headingSet_(newVal).some(function (h) { return before.indexOf(h) < 0; });
}

function createdHistory_(row, who) {
  var h = addHistory_('', 'Created', who);
  var headed = HEADING_COLS.some(function (k) { return headingSet_(row[k]).length > 0; });
  return headed ? addHistory_(h, 'Indexed', who) : h;
}

/* History for an edit of an existing article: "Edited" for changes to other fields, "Indexed" when headings were added. */
function articleHistory_(row, upd, who) {
  var h = String(row.indexing_history || '');
  var other = Object.keys(upd).some(function (k) {
    return HEADING_COLS.indexOf(k) < 0 && k !== 'indexing_history' && row[k] !== undefined && String(row[k]) !== String(upd[k] == null ? '' : upd[k]);
  });
  var headingsChanged = HEADING_COLS.some(function (k) {
    return upd[k] !== undefined && row[k] !== undefined && String(row[k]) !== String(upd[k] == null ? '' : upd[k]);
  });
  var indexed = HEADING_COLS.some(function (k) { return upd[k] !== undefined && headingsAdded_(row[k], upd[k]); });
  if (other || (headingsChanged && !indexed)) h = addHistory_(h, 'Edited', who);
  if (indexed) h = addHistory_(h, 'Indexed', who);
  return h;
}

/* Adds "DATE (Action; who)" to a history. The same entry twice on the same day is written once. */
function addHistory_(old, action, who, date) {
  var entry = (date || today_()) + ' (' + action + (who ? '; ' + who : '') + ')';
  old = String(old || '').trim();
  if (old === entry || old.slice(-entry.length - 2) === '; ' + entry) return old;
  return old ? old + '; ' + entry : entry;
}

/* True when the update would change any field of the row (indexing_history aside). */
function changes_(row, upd) {
  return Object.keys(upd).some(function (k) {
    return k !== 'indexing_history' && row[k] !== undefined && String(row[k]) !== String(upd[k] == null ? '' : upd[k]);
  });
}

/* ---------------- checking ---------------- */

function indexerNames_() {
  var names = INDEXERS.slice();
  try {
    var store = keyStore_(), staff = staffStore_();
    Object.keys(store).forEach(function (h) { if (names.indexOf(store[h].name) < 0) names.push(store[h].name); });
    Object.keys(staff).forEach(function (e) { if (names.indexOf(staff[e].name) < 0) names.push(staff[e].name); });
  } catch (e) { /* key store unreadable in a simple trigger: use the fixed list */ }
  return names;
}

/* Checked by / Date checked, or the last "Checked" entry in the history for records checked before the columns existed. */
function checkOf_(r) {
  if (String(r.checked_by || '').trim()) return { by: String(r.checked_by).trim(), date: String(r.date_checked || '').trim() };
  var last = null, re = /(\d{4}-\d{2}-\d{2})\s*\(([^;()]*?)(?:;\s*([^()]*))?\)/g, m;
  while ((m = re.exec(String(r.indexing_history || '')))) {
    if (/check removed/i.test(m[2])) last = null;
    else if (/\bchecked\b/i.test(m[2])) last = { by: String(m[3] || '').trim(), date: m[1] };
  }
  return last || { by: '', date: '' };
}

/* Fields to write when an article's Checked by / Date checked change (from the forms). */
function checkUpdate_(r, by, date, who) {
  by = String(by || '').trim(); date = String(date || '').trim();
  if (date && !/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Error('Enter the date checked as YYYY-MM-DD.');
  if (by && !date) date = today_();
  if (!by) date = '';
  var cur = checkOf_(r);
  if (by === cur.by && date === cur.date) return null;
  var hist = by ? addHistory_(r.indexing_history, 'Checked', by, date)
                : addHistory_(r.indexing_history, 'Check removed', who);
  return { checked_by: by, date_checked: date, indexing_history: hist };
}

/* Marks every article of an issue that is not yet checked (the issue-level "Checked?" tick). */
function checkIssue(q) {
  var lock = LockService.getDocumentLock(); lock.waitLock(30000);
  try {
    var by = String(q.checked_by || '').trim();
    if (!by) throw new Error('Choose who checked the issue.');
    CHECK_COLS.forEach(function (c) { ensureColumn_('articles', c); });
    var date = String(q.date_checked || '').trim() || today_();
    var n = editRows_('articles', function (r) { return r.issue_id === q.issue_id && !checkOf_(r).by; }, function (r) {
      return checkUpdate_(r, by, date, q.indexer);
    });
    var all = readTab_('articles').rows.filter(function (r) { return r.issue_id === q.issue_id; });
    return { issue_id: q.issue_id, marked: n, checked: all.filter(function (r) { return checkOf_(r).by; }).length, total: all.length };
  } finally { lock.releaseLock(); }
}

/* Menu: add the two columns, a dropdown of indexers on Checked by, and fill both from past "Entry Checked" history entries. */
function setupChecking() {
  CHECK_COLS.forEach(function (c) { ensureColumn_('articles', c); });
  var sh = sheet_('articles');
  var headers = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].map(function (h) { return String(h).trim(); });
  var rows = Math.max(sh.getMaxRows() - 1, 1);
  var byCol = headers.indexOf('checked_by') + 1, dateCol = headers.indexOf('date_checked') + 1;
  sh.getRange(2, byCol, rows, 1).setDataValidation(SpreadsheetApp.newDataValidation()
    .requireValueInList(indexerNames_(), true).setAllowInvalid(true)
    .setHelpText('Pick who checked this article. Date checked and the indexing history are filled in for you.').build());
  sh.getRange(2, dateCol, rows, 1).setNumberFormat('@');
  var renamed = 0;
  ['articles', 'issues'].forEach(function (k) {
    renamed += editRows_(k, function (r) { return true; }, function (r) {
      var h = String(r.indexing_history || ''), out = h;
      Object.keys(NAME_VARIANTS).forEach(function (v) {
        out = out.replace(new RegExp(';\\s*' + v.replace(/\./g, '\\.') + '\\)', 'g'), '; ' + NAME_VARIANTS[v] + ')');
      });
      return out !== h ? { indexing_history: out } : null;
    });
  });
  var filled = editRows_('articles', function (r) { return !String(r.checked_by || '').trim(); }, function (r) {
    var ck = checkOf_(r);
    return ck.by ? { checked_by: ck.by, date_checked: ck.date } : null;
  });
  SpreadsheetApp.getUi().alert('Checking is set up', 'Articles now has Checked by (a dropdown of indexers) and Date checked. ' +
    filled + ' articles were filled in from "Checked" entries already in their indexing history, and ' +
    renamed + ' histories had an indexer\'s name standardised (e.g. K. Rodrin to K.C. Rodrin).\n\n' +
    'Pick a name in Checked by to mark an article as checked: Date checked and the indexing history are filled in for you.', SpreadsheetApp.getUi().ButtonSet.OK);
}

/* Menu: the name written into the history when this person types in the Sheet (stored for them only). */
function setMyIndexerName() {
  var ui = SpreadsheetApp.getUi(), props = PropertiesService.getUserProperties();
  var r = ui.prompt('My name for Sheet edits', 'Your name as it should appear in the indexing history (e.g. ' + INDEXERS[0] + ').\nNow: ' +
    (props.getProperty('indexerName') || 'not set'), ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  var name = r.getResponseText().trim();
  if (name) props.setProperty('indexerName', name); else props.deleteProperty('indexerName');
}

/* Simple trigger: runs whenever someone types or pastes in the Sheet (not for script or form saves).
 * Google only tells the script who is editing when everyone is in the same Google Workspace,
 * so the name comes from "My name for Sheet edits…" instead. */
function onEdit(e) {
  try {
    var sh = e.range.getSheet(), tab = sh.getName();
    if (tab !== TABS.articles && tab !== TABS.issues && tab !== TABS.clippings) return;
    var withHeadings = tab === TABS.articles || tab === TABS.clippings;
    var r0 = e.range.getRow(), nRows = e.range.getNumRows(), c0 = e.range.getColumn(), nCols = e.range.getNumColumns();
    if (r0 === 1 && nRows === 1) return; // header row
    if (r0 === 1) { r0 = 2; nRows--; }
    if (nRows > 2000) return;
    var last = sh.getLastColumn();
    var headers = sh.getRange(1, 1, 1, last).getValues()[0].map(function (h) { return String(h).trim(); });
    var hCol = headers.indexOf('indexing_history') + 1;
    if (!hCol) return;
    var byCol = headers.indexOf('checked_by') + 1, dateCol = headers.indexOf('date_checked') + 1;
    var touched = headers.slice(c0 - 1, c0 - 1 + nCols);
    var isHeading = function (h) { return withHeadings && HEADING_COLS.indexOf(h) >= 0; };
    var editedOther = touched.some(function (h) { return h && h !== 'indexing_history' && h !== 'checked_by' && h !== 'date_checked' && !isHeading(h); });
    var headCols = [];
    touched.forEach(function (h, j) { if (isHeading(h)) headCols.push(c0 + j); });
    var editedCheck = withHeadings && byCol && byCol >= c0 && byCol < c0 + nCols;
    if (!editedOther && !editedCheck && !headCols.length) return;
    var who = '';
    try { who = PropertiesService.getUserProperties().getProperty('indexerName') || ''; } catch (x) { who = ''; }
    var today = today_();
    var hist = sh.getRange(r0, hCol, nRows, 1).getDisplayValues();
    var by = editedCheck ? sh.getRange(r0, byCol, nRows, 1).getDisplayValues() : null;
    var dates = editedCheck && dateCol ? sh.getRange(r0, dateCol, nRows, 1).getDisplayValues() : null;
    var oldBy = (e.oldValue !== undefined && nRows === 1 && nCols === 1) ? String(e.oldValue) : null;
    // Headings typed or pasted: "Indexed" when a cell gained a heading, "Edited in the Sheet" when headings were only removed.
    // Google gives the old value only for a single cell; for a paste, any heading now in a cell counts as added.
    var single = nRows === 1 && nCols === 1;
    var heads = headCols.map(function (c) { return sh.getRange(r0, c, nRows, 1).getDisplayValues(); });
    for (var i = 0; i < nRows; i++) {
      var h = hist[i][0], name;
      var gained = heads.some(function (col) {
        return single ? headingsAdded_(e.oldValue === undefined ? '' : e.oldValue, col[i][0]) : headingSet_(col[i][0]).length > 0;
      });
      var removedOnly = !gained && headCols.length > 0;
      if (editedOther || removedOnly) h = addHistory_(h, 'Edited in the Sheet', who, today);
      if (gained) h = addHistory_(h, 'Indexed', who, today);
      if (editedCheck) {
        name = String(by[i][0] || '').trim();
        if (name) {
          if (dates && (!dates[i][0] || (oldBy && oldBy !== name))) dates[i][0] = today;
          h = addHistory_(h, 'Checked', name, today);
        } else if (oldBy || (dates && dates[i][0])) {
          if (dates) dates[i][0] = '';
          h = addHistory_(h, 'Check removed', who, today);
        }
      }
      hist[i][0] = h;
    }
    var hr = sh.getRange(r0, hCol, nRows, 1); hr.setNumberFormat('@'); hr.setValues(hist);
    if (dates) { var dr = sh.getRange(r0, dateCol, nRows, 1); dr.setNumberFormat('@'); dr.setValues(dates); }
  } catch (err) {
    console.error('onEdit history: ' + err);
  }
}

/* Rewrite only the rows that match, in contiguous blocks, keeping every other column as it is. */
function editRows_(key, match, change) {
  var sh = sheet_(key), values = sh.getDataRange().getDisplayValues(), headers = values[0].map(String), changed = [];
  for (var r = 1; r < values.length; r++) {
    var o = {};
    headers.forEach(function (h, i) { o[h] = values[r][i]; });
    if (!match(o)) continue;
    var upd = change(o) || {}, row = values[r].slice(), dirty = false;
    Object.keys(upd).forEach(function (k) {
      var i = headers.indexOf(k);
      if (i > -1 && String(row[i]) !== String(upd[k] == null ? '' : upd[k])) { row[i] = upd[k] == null ? '' : upd[k]; dirty = true; }
    });
    if (dirty) changed.push([r, row]);
  }
  for (var a = 0; a < changed.length;) {
    var b = a;
    while (b + 1 < changed.length && changed[b + 1][0] === changed[b][0] + 1) b++;
    var range = sh.getRange(changed[a][0] + 1, 1, b - a + 1, headers.length);
    range.setNumberFormat('@');
    range.setValues(changed.slice(a, b + 1).map(function (c) { return c[1].map(cellText_); })); // every cell is rewritten
    a = b + 1;
  }
  return changed.length;
}

function updateMagazine_(m) {
  var lock = LockService.getDocumentLock(); lock.waitLock(30000);
  try {
    var old = m.edit_id, name = String(m.periodical_name || '').trim();
    if (!name) throw new Error('Enter the magazine title.');
    var rows = readTab_('periodicals').rows;
    if (!rows.some(function (r) { return r.periodical_name === old; })) throw new Error('Magazine "' + old + '" not found.');
    if (name !== old && rows.some(function (r) { return r.periodical_name.toLowerCase() === name.toLowerCase(); })) throw new Error('"' + name + '" is already in Periodicals.');
    editRows_('periodicals', function (r) { return r.periodical_name === old; }, function () {
      return { periodical_name: name, periodical_type: m.periodical_type || 'Magazine', publisher: m.publisher || '', country: m.country || '', language: m.language || '' };
    });
    var moved = 0;
    if (name !== old) {
      var headings = {};
      editRows_('issues', function (r) { return r.periodical_name === old; }, function (r) {
        var h = issueHeading_(name, r.volume, r.issue_number, r.month, r.date);
        headings[r.identifier] = h;
        return { periodical_name: name, source_heading: h, title: h };
      });
      moved = editRows_('articles', function (r) { return !!headings[r.issue_id]; }, function (r) { return { source_heading: headings[r.issue_id] }; });
    }
    return { name: name, renamed: name !== old, articles: moved };
  } finally { lock.releaseLock(); }
}

function updateIssue_(x) {
  var lock = LockService.getDocumentLock(); lock.waitLock(30000);
  try {
    var id = x.edit_id;
    var issues = readTab_('issues').rows, cur = issues.filter(function (r) { return r.identifier === id; })[0];
    if (!cur) throw new Error('Issue ' + id + ' not found.');
    if (!/^\d{4}$/.test(String(x.date || ''))) throw new Error('Enter the year as four digits.');
    if (!x.volume && !x.issue_number && !x.month) throw new Error('Enter at least a volume, an issue number or a month.');
    var heading = issueHeading_(cur.periodical_name, x.volume, x.issue_number, x.month, x.date);
    if (issues.some(function (r) { return r.identifier !== id && r.source_heading === heading; })) throw new Error('Another issue already has this heading: ' + heading);
    var cells = { source: x.source || '', location: x.location || '', copies: cur.copies || '' };
    if (x.holdings) {  // the form's "Held in" rows: [{ collection: 'tcc', copies: 2 }, …]
      var old = holdings_(cur), list = [];
      x.holdings.forEach(function (h) {
        var c = collection_(h.collection);
        if (!c) throw new Error('Unknown collection: ' + h.collection);
        var was = old.filter(function (o) { return o.key === c.key; })[0];
        list.push({ key: c.key, source: c.source, location: was ? was.location : c.location, copies: copiesOf_(h.copies) });
      });
      if (!list.length) throw new Error('Tick at least one collection that holds this issue.');
      cells = holdingCells_(list);
    }
    editRows_('issues', function (r) { return r.identifier === id; }, function (r) {
      var upd = {
        volume: x.volume || '', issue_number: x.issue_number || '', month: x.month || '', date: x.date,
        source_heading: heading, title: heading, publisher: x.publisher || '', pages: x.pages || '',
        filename: x.filename || '', link_external: x.link_external || '', availability: x.availability || '',
        location: cells.location, source: cells.source, copies: cells.copies, access_conditions: x.access_conditions || '',
        rightsstatement: x.rightsstatement || ''
      };
      if (changes_(r, upd)) upd.indexing_history = history_(r.indexing_history, x.indexer);
      return upd;
    });
    var n = editRows_('articles', function (r) { return r.issue_id === id; }, function () {
      return { source_heading: heading, link_external: x.link_external || '', location: cells.location, source: cells.source, copies: cells.copies,
        access_conditions: x.access_conditions || '', rightsstatement: x.rightsstatement || '' };
    });
    return { identifier: id, heading: heading, articles: n };
  } finally { lock.releaseLock(); }
}

function updateArticle_(a) {
  var lock = LockService.getDocumentLock(); lock.waitLock(30000);
  try {
    var id = a.edit_id;
    if (!String(a.title || '').trim()) throw new Error('Enter the article title.');
    if (!a.nature1) throw new Error('Choose a Nature 1 heading (article type).');
    var added = addNewHeadings_(a);
    ensureColumn_('articles', 'lcsh_subject');
    if (a.checked_by !== undefined) CHECK_COLS.forEach(function (c) { ensureColumn_('articles', c); });
    var authors = a.authors || [], first = authors[0] || {}, checkedNow = null;
    var n = editRows_('articles', function (r) { return r.article_identifier === id; }, function (r) {
      var upd = {
        pages: a.pages || '', title: a.title.trim(),
        creator: authors.map(function (p) { return p.heading; }).join('; '),
        'creator_last name': first.last || '', 'creator_first name': first.first || '',
        creator_combined: first.first ? first.first + ' ' + first.last : (first.last || ''),
        '2nd name': authors[1] ? authors[1].heading : '',
        nature1_heading: a.nature1, nature2_heading: (a.nature2 || []).join('; '), abstract: a.abstract || '',
        biographical_heading: (a.persons || []).join('; '), corporate_name_heading: (a.corporate || []).join('; '),
        film_description_heading: (a.films || []).join('; '), TV_description_heading: (a.tv || []).join('; '),
        subject: (a.subjects || []).join('; '), lcsh_subject: lcshList_(a.lcsh), filename: a.filename || ''
      };
      upd.indexing_history = articleHistory_(r, upd, a.indexer);
      if (upd.indexing_history === String(r.indexing_history || '')) delete upd.indexing_history;
      if (a.checked_by !== undefined) {
        var ck = checkUpdate_({ checked_by: r.checked_by, date_checked: r.date_checked, indexing_history: upd.indexing_history || r.indexing_history },
          a.checked_by, a.date_checked, a.indexer);
        if (ck) { Object.keys(ck).forEach(function (k) { upd[k] = ck[k]; }); checkedNow = ck; }
      }
      return upd;
    });
    if (!n && !readTab_('articles').rows.some(function (r) { return r.article_identifier === id; })) throw new Error('Article ' + id + ' not found.');
    return { article_identifier: id, added: added, edited: true, checked: checkedNow };
  } finally { lock.releaseLock(); }
}

/* Headings that are new go onto their authority tab, flagged for checking. */
function addNewHeadings_(a) {
  var added = [];
  (a.newHeadings || []).forEach(function (h) {
    if (AUTHORITY_TABS.indexOf(h.tab) < 0) return;
    var tab = readTab_(h.tab);
    if (!tab.rows.some(function (r) { return r.heading === h.heading; })) {
      appendRow_(h.tab, { heading: h.heading, note: 'Added from the ' + (a.formName || 'article') + ' form ' + today_() + (a.indexer ? ' by ' + a.indexer : '') + ' — to be checked' + (h.note ? '. Source: ' + String(h.note).slice(0, 300) : ''), times_used: '1', source: 'UPFI local' });
      added.push(TABS[h.tab] + ': ' + h.heading);
    }
  });
  return added;
}

/* ---------------- outside lookups ---------------- */
/* Called from the article form. Results are only suggestions: the form converts them to FIAF form
 * and the cataloguer checks them before they are added (marked "to be checked"). */

function fetchJson_(url, what) {
  var res;
  try {
    res = UrlFetchApp.fetch(url, { muteHttpExceptions: true, headers: { Accept: 'application/json, application/sparql-results+json' } });
  } catch (e) {
    throw new Error(what + ' could not be reached. Try again in a moment.');
  }
  if (res.getResponseCode() !== 200) throw new Error(what + ' did not answer (HTTP ' + res.getResponseCode() + '). Try again in a moment.');
  return JSON.parse(res.getContentText('UTF-8'));
}

/* Library of Congress Name Authority File (id.loc.gov suggest2), personal or corporate names. */
function lookupLoc(q) {
  var text = String(q.q || '').trim();
  if (text.length < 2) throw new Error('Type at least two letters.');
  var url = 'https://id.loc.gov/authorities/names/suggest2?searchtype=keyword&count=12&q=' + encodeURIComponent(text) +
    '&rdftype=' + (q.type === 'corporate' ? 'CorporateName' : 'PersonalName');
  var j = fetchJson_(url, 'The Library of Congress');
  return (j.hits || []).map(function (h) {
    return { label: h.aLabel || h.suggestLabel || h.label || '', uri: h.uri || '' };
  }).filter(function (h) { return h.label; });
}

/* Library of Congress Subject Headings (id.loc.gov suggest2).
 * kind: subject  main headings and established strings (keyword search)
 *       begins   established LCSH strings that begin with the text, e.g. "Motion pictures--Philippines--"
 *       topic / form / period  free-floating subdivisions (topical, form, chronological)
 *       place    geographic names (LC name authorities), for a main heading or a geographic subdivision */
var LCSH_BASE = 'https://id.loc.gov/authorities/subjects/suggest2';
var LCSH_COLL = 'http://id.loc.gov/authorities/subjects/collection_';
function lookupLcsh(q) {
  var text = String(q.q || '').trim(), kind = q.kind || 'subject';
  if (text.length < 2) throw new Error('Type at least two letters.');
  function get(base, params) {
    var url = base + '?count=' + (kind === 'begins' ? 40 : 15) + '&q=' + encodeURIComponent(text) +
      Object.keys(params).map(function (k) { return '&' + k + '=' + encodeURIComponent(params[k]); }).join('');
    return (fetchJson_(url, 'The Library of Congress').hits || []).map(function (h) {
      return { label: String(h.aLabel || h.suggestLabel || h.label || '').replace(/^-+\s*/, ''), uri: h.uri || '' };
    }).filter(function (h) { return h.label; });
  }
  if (kind === 'begins') return get(LCSH_BASE, {});
  if (kind === 'place') return get('https://id.loc.gov/authorities/names/suggest2', { searchtype: 'keyword', rdftype: 'Geographic' })
    .concat(get(LCSH_BASE, { searchtype: 'keyword', rdftype: 'Geographic' }));
  if (kind === 'form') return get(LCSH_BASE, { searchtype: 'keyword', memberOf: LCSH_COLL + 'GenreFormSubdivisions' });
  if (kind === 'topic' || kind === 'period') {
    var hits = get(LCSH_BASE, { searchtype: 'keyword', memberOf: LCSH_COLL + 'Subdivisions', rdftype: kind === 'topic' ? 'Topic' : 'Temporal' });
    return hits.length ? hits : get(LCSH_BASE, { searchtype: 'keyword', memberOf: LCSH_COLL + 'Subdivisions' });
  }
  return get(LCSH_BASE, { searchtype: 'keyword' });
}

/* Wikidata: films (or TV titles) matching the words, with original title, year, directors and countries of origin. */
function lookupFilms(q) {
  var text = String(q.q || '').trim();
  if (text.length < 2) throw new Error('Type at least two letters.');
  var types = q.tv ? 'wd:Q5398426 wd:Q21191270 wd:Q506240 wd:Q1259759' : 'wd:Q11424 wd:Q24862 wd:Q506240 wd:Q202866 wd:Q93204 wd:Q24869 wd:Q229390';
  var sparql =
    'SELECT ?film (SAMPLE(?lab) AS ?label) (SAMPLE(?ot) AS ?orig) (MIN(YEAR(?d)) AS ?year) (MIN(?num) AS ?rank) ' +
    '(GROUP_CONCAT(DISTINCT ?dirLabel; separator="|") AS ?dirs) (GROUP_CONCAT(DISTINCT ?cname; separator="|") AS ?countries) WHERE { ' +
    'SERVICE wikibase:mwapi { bd:serviceParam wikibase:api "EntitySearch"; wikibase:endpoint "www.wikidata.org"; ' +
    'mwapi:search ' + JSON.stringify(text) + '; mwapi:language "en"; mwapi:limit "30". ?film wikibase:apiOutputItem mwapi:item. ?num wikibase:apiOrdinal true. } ' +
    '?film wdt:P31 ?type . VALUES ?type { ' + types + ' } ' +
    'OPTIONAL { ?film rdfs:label ?lab . FILTER(LANG(?lab) = "en") } ' +
    'OPTIONAL { ?film wdt:P1476 ?ot } OPTIONAL { ?film wdt:P577 ?d } ' +
    'OPTIONAL { ?film wdt:P57 ?dir . ?dir rdfs:label ?dirLabel . FILTER(LANG(?dirLabel) = "en") } ' +
    'OPTIONAL { ?film wdt:P495 ?c . ?c rdfs:label ?cname . FILTER(LANG(?cname) = "en") } ' +
    '} GROUP BY ?film ORDER BY ?rank LIMIT 12';
  var j = fetchJson_('https://query.wikidata.org/sparql?format=json&query=' + encodeURIComponent(sparql), 'Wikidata');
  return ((j.results || {}).bindings || []).map(function (b) {
    function v(k) { return b[k] ? b[k].value : ''; }
    return {
      qid: v('film').replace(/^.*\//, ''), label: v('label'), orig: v('orig'), year: v('year'),
      directors: v('dirs') ? v('dirs').split('|') : [], countries: v('countries') ? v('countries').split('|') : []
    };
  });
}

/* ---------------- reading-room access requests ----------------
 * The "Request access" page on the website sends a request here (no key needed). It is saved in a
 * SEPARATE, private spreadsheet (the cataloguing workbook is shared for viewing, and requests hold
 * personal details), and both UPFI inboxes get an email whose Reply-to is the requester.
 * Staff list and answer requests on the website's Access requests page (needs a cataloguer key;
 * limit which keys with UPFI Index > Access request staff…).
 * Emails are sent from the Google account that deploys this script (MailApp quota: about 100
 * recipients a day for a gmail.com account, 1,500 for Google Workspace).
 */
var REQUEST_INBOXES = ['upfi.research.upd@up.edu.ph', 'upfi.archives.upd@up.edu.ph'];
var SITE_URL = 'https://mrlessegers.github.io/periodicals-sandbox/';
var REQUEST_TZ = 'Asia/Manila';
var REQUEST_COLS = ['request_id', 'received', 'status', 'name', 'email', 'phone', 'affiliation', 'up_id_number',
  'organization', 'periodicals', 'issue_ids', 'purpose', 'preferred_date', 'second_date', 'copies',
  'visit_date', 'visit_time', 'note_to_requester', 'handled_by', 'log'];
var REQUEST_STATUSES = ['New', 'Approved', 'Scheduled', 'Done', 'Declined'];
var REQUEST_AFFILIATIONS = ['UPFI student, faculty or staff', 'Other UP System', 'UP alumni', 'Outside researcher', 'Member of the public'];
var UP_AFFILIATIONS = ['UPFI student, faculty or staff', 'Other UP System'];

function requestsSheet_() {
  var id = PropertiesService.getScriptProperties().getProperty('requestsSheetId');
  if (!id) throw new Error('Access requests are not set up yet. In the cataloguing workbook, run UPFI Index > Set up access requests.');
  var sh = SpreadsheetApp.openById(id).getSheetByName('Requests');
  if (!sh) throw new Error('The access requests spreadsheet has no "Requests" tab. Run UPFI Index > Set up access requests again.');
  return sh;
}

function setupAccessRequests() {
  var ui = SpreadsheetApp.getUi(), props = PropertiesService.getScriptProperties();
  var id = props.getProperty('requestsSheetId'), ss = null;
  if (id) { try { ss = SpreadsheetApp.openById(id); } catch (e) { ss = null; } }
  if (!ss) {
    ss = SpreadsheetApp.create('UPFI Periodical Index - access requests (private)');
    props.setProperty('requestsSheetId', ss.getId());
  }
  var sh = ss.getSheetByName('Requests') || ss.getSheets()[0].setName('Requests');
  sh.getRange(1, 1, 1, REQUEST_COLS.length).setValues([REQUEST_COLS]).setFontWeight('bold');
  sh.setFrozenRows(1);
  sh.getRange(2, 3, Math.max(sh.getMaxRows() - 1, 1), 1).setDataValidation(
    SpreadsheetApp.newDataValidation().requireValueInList(REQUEST_STATUSES, true).setAllowInvalid(false).build());
  sh.getRange('A:Z').setNumberFormat('@');
  MailApp.getRemainingDailyQuota(); // asks for the "send email as you" permission now, not on the first request
  ui.alert('Access requests are set up',
    'Requests are saved in this private spreadsheet:\n\n' + ss.getUrl() +
    '\n\nKeep it shared only with reading-room staff: it holds requesters\' names, emails and ID numbers.' +
    '\n\nEach new request is emailed to ' + REQUEST_INBOXES.join(' and ') + '.' +
    '\n\nIf this is a new version of the script, publish it: Deploy > Manage deployments > Edit > Version: New version > Deploy.',
    ui.ButtonSet.OK);
}

function manageRequestStaff() {
  var ui = SpreadsheetApp.getUi(), props = PropertiesService.getScriptProperties();
  var cur = JSON.parse(props.getProperty('requestStaff') || '[]');
  var r = ui.prompt('Access request staff',
    'Names (as on their staff accounts or cataloguer keys) who may open Access requests on the website, separated by commas. ' +
    'Admins can always open them.\nLeave blank to let admins and every cataloguer key open them.\n\nNow: ' + (cur.length ? cur.join(', ') : 'admins and every cataloguer key'),
    ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  var names = r.getResponseText().split(',').map(function (s) { return s.trim(); }).filter(String);
  props.setProperty('requestStaff', JSON.stringify(names));
  ui.alert(names.length ? 'Admins and these people can open access requests: ' + names.join(', ') : 'Admins and every cataloguer key can open access requests.');
}

/* Admins can always open access requests. Others need their name on the Access request staff list
 * (for cataloguer keys, a blank list still lets every key in, as before). Returns the person's name. */
function checkRequestStaff_(me) {
  if (!me.requests) throw new Error('Your account cannot open access requests. Ask an admin to make you an admin, or to add your name under UPFI Index > Access request staff.');
  return me.name;
}
function canOpenRequests_(name, role, kind) {
  if (role === 'admin') return true;
  var staff = JSON.parse(PropertiesService.getScriptProperties().getProperty('requestStaff') || '[]');
  return staff.indexOf(name) > -1 || (kind === 'key' && !staff.length);
}

function reqClean_(v, max) { return String(v == null ? '' : v).replace(/\s+$/g, '').replace(/^\s+/g, '').slice(0, max || 300); }
function reqEsc_(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
function reqDay_(iso) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(iso || '')) return '';
  var d = new Date(iso + 'T12:00:00Z');
  return Utilities.formatDate(d, 'UTC', 'EEE d MMM yyyy');
}

/* First date a visitor may pick: two working days after today (Manila time), weekends skipped. */
function earliestVisit_() {
  var d = new Date(Utilities.formatDate(new Date(), REQUEST_TZ, 'yyyy-MM-dd') + 'T12:00:00Z'), n = 0;
  while (n < 2) { d.setUTCDate(d.getUTCDate() + 1); if (d.getUTCDay() % 6) n++; }
  while (!(d.getUTCDay() % 6)) d.setUTCDate(d.getUTCDate() + 1);
  return Utilities.formatDate(d, 'UTC', 'yyyy-MM-dd');
}

function submitAccessRequest(p) {
  p = p || {};
  if (reqClean_(p.website)) return { request_id: 'AR-0' }; // honeypot field: only bots fill it
  var r = {
    name: reqClean_(p.name, 120), email: reqClean_(p.email, 160).toLowerCase(), phone: reqClean_(p.phone, 40),
    affiliation: reqClean_(p.affiliation, 60), up_id_number: reqClean_(p.up_id_number, 30), organization: reqClean_(p.organization, 160),
    periodicals: reqClean_(p.periodicals, 4000), issue_ids: reqClean_(p.issue_ids, 400), purpose: reqClean_(p.purpose, 2000),
    preferred_date: reqClean_(p.preferred_date, 10), second_date: reqClean_(p.second_date, 10), copies: reqClean_(p.copies, 10)
  };
  if (!r.name) throw new Error('Please enter your full name.');
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(r.email)) throw new Error('Please enter a valid email address.');
  if (REQUEST_AFFILIATIONS.indexOf(r.affiliation) < 0) throw new Error('Please choose who you are (UPFI, other UP System, alumni, researcher or public).');
  if (UP_AFFILIATIONS.indexOf(r.affiliation) > -1 && !r.up_id_number) throw new Error('Please enter your UP student number or employee number.');
  if (UP_AFFILIATIONS.indexOf(r.affiliation) < 0 && r.affiliation !== 'UP alumni') r.up_id_number = '';
  if (!r.periodicals) throw new Error('Please list the periodicals you want to consult.');
  if (!r.purpose) throw new Error('Please describe your research purpose.');
  if (p.consent !== true) throw new Error('Please tick the data privacy consent box.');
  var first = earliestVisit_();
  [['preferred_date', true], ['second_date', false]].forEach(function (f) {
    var v = r[f[0]];
    if (!v) { if (f[1]) throw new Error('Please choose a preferred visit date.'); return; }
    if (!reqDay_(v)) throw new Error('Visit dates must be real dates.');
    var wd = new Date(v + 'T12:00:00Z').getUTCDay();
    if (!(wd % 6)) throw new Error('The reading room is open Monday to Friday. Please pick a weekday.');
    if (v < first) throw new Error('Please pick a visit date from ' + reqDay_(first) + ' onward (two working days\' notice).');
  });
  if (['Yes', 'No', 'Not sure'].indexOf(r.copies) < 0) r.copies = '';

  // simple flood guard: one request a minute per email address, 40 an hour overall
  var cache = CacheService.getScriptCache(), ek = 'ar:' + hash_(r.email).slice(0, 24);
  if (cache.get(ek)) throw new Error('We just received a request from this email address. Please wait a minute before sending another.');
  var hour = Number(cache.get('ar:hour') || 0);
  if (hour >= 40) throw new Error('Too many requests right now. Please try again in an hour, or email ' + REQUEST_INBOXES[1] + '.');

  var sh = requestsSheet_();
  var lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    var now = new Date(), day = Utilities.formatDate(now, REQUEST_TZ, 'yyyyMMdd');
    var ids = sh.getLastRow() > 1 ? sh.getRange(2, 1, sh.getLastRow() - 1, 1).getValues() : [];
    var seq = ids.filter(function (x) { return String(x[0]).indexOf('AR-' + day + '-') === 0; }).length + 1;
    r.request_id = 'AR-' + day + '-' + ('00' + seq).slice(-3);
    r.received = Utilities.formatDate(now, REQUEST_TZ, 'yyyy-MM-dd HH:mm');
    r.status = 'New';
    r.log = r.received + ' Request received';
    sh.appendRow(REQUEST_COLS.map(function (c) { return r[c] || ''; }));
  } finally { lock.releaseLock(); }
  cache.put(ek, '1', 60); cache.put('ar:hour', String(hour + 1), 3600);

  var sent = true;
  try { notifyInboxes_(r); } catch (e) { sent = false; }
  appendRequestLog_(r.request_id, sent ? 'emailed ' + REQUEST_INBOXES.join(' and ') : 'EMAIL TO UPFI INBOXES FAILED');
  return { request_id: r.request_id };
}

function requestRows_(r) {
  return [['Request', r.request_id], ['Name', r.name + ' (' + r.affiliation + ')'],
    ['UP student or employee no.', r.up_id_number], ['School or organization', r.organization],
    ['Email', r.email], ['Phone', r.phone], ['Periodicals', r.periodicals], ['Purpose', r.purpose],
    ['Preferred visit', reqDay_(r.preferred_date) + (r.second_date ? ', or ' + reqDay_(r.second_date) : '')],
    ['Copies or scans', r.copies]].filter(function (x) { return x[1]; });
}

function notifyInboxes_(r) {
  var rows = requestRows_(r);
  var first = r.periodicals.split(/\n/)[0].slice(0, 70);
  var html = '<p>A new reading-room request came in through the UPFI Film Periodical Index.</p><table cellpadding="4" style="border-collapse:collapse;font-size:14px">' +
    rows.map(function (x) { return '<tr><td style="color:#666;vertical-align:top;white-space:nowrap">' + reqEsc_(x[0]) + '</td><td>' + reqEsc_(x[1]).replace(/\n/g, '<br>') + '</td></tr>'; }).join('') +
    '</table><p><a href="' + SITE_URL + 'requests.html#' + r.request_id + '" style="background:#8e1b1b;color:#fff;padding:8px 14px;text-decoration:none;font-weight:bold">Open in Access requests</a></p>' +
    '<p style="color:#666;font-size:13px">Reply to this email to write to the requester directly, or set the status on the Access requests page.</p>';
  MailApp.sendEmail({
    to: REQUEST_INBOXES.join(','), replyTo: r.email, name: 'UPFI Periodical Index',
    subject: 'Access request: ' + first + ', visit ' + reqDay_(r.preferred_date) + ' (' + r.name + ')',
    body: rows.map(function (x) { return x[0] + ': ' + x[1]; }).join('\n') + '\n\nOpen: ' + SITE_URL + 'requests.html#' + r.request_id,
    htmlBody: html
  });
}

function appendRequestLog_(id, text) {
  var sh = requestsSheet_(), row = findRequestRow_(sh, id), c = REQUEST_COLS.indexOf('log') + 1;
  if (!row) return;
  var cell = sh.getRange(row, c), old = String(cell.getValue() || '');
  cell.setValue((old ? old + '\n' : '') + Utilities.formatDate(new Date(), REQUEST_TZ, 'yyyy-MM-dd HH:mm') + ' ' + text);
}
function findRequestRow_(sh, id) {
  if (sh.getLastRow() < 2) return 0;
  var ids = sh.getRange(2, 1, sh.getLastRow() - 1, 1).getValues();
  for (var i = 0; i < ids.length; i++) if (String(ids[i][0]) === id) return i + 2;
  return 0;
}
function readRequest_(sh, row) {
  var v = sh.getRange(row, 1, 1, REQUEST_COLS.length).getDisplayValues()[0], o = {};
  REQUEST_COLS.forEach(function (c, i) { o[c] = v[i]; });
  return o;
}

function listAccessRequests(p, who) {
  var sh = requestsSheet_(), n = sh.getLastRow() - 1;
  var rows = n > 0 ? sh.getRange(2, 1, n, REQUEST_COLS.length).getDisplayValues() : [];
  var out = rows.map(function (v) { var o = {}; REQUEST_COLS.forEach(function (c, i) { o[c] = v[i]; }); return o; })
    .filter(function (o) { return o.request_id; });
  out.reverse();
  return { requests: out.slice(0, 500), statuses: REQUEST_STATUSES, you: who };
}

function updateAccessRequest(p, who) {
  p = p || {};
  var status = reqClean_(p.status, 20);
  if (REQUEST_STATUSES.indexOf(status) < 0) throw new Error('Choose a status.');
  var visit = reqClean_(p.visit_date, 10);
  if (visit && !reqDay_(visit)) throw new Error('The visit date is not a real date.');
  if (status === 'Scheduled' && !visit) throw new Error('Set the visit date before marking the request as scheduled.');
  if (p.email_requester === true && status === 'New') throw new Error('Set a status other than New before emailing the requester.');
  var sh = requestsSheet_();
  var lock = LockService.getScriptLock(); lock.waitLock(20000);
  var r, row, changes = [];
  try {
    row = findRequestRow_(sh, reqClean_(p.request_id, 30));
    if (!row) throw new Error('That request is no longer in the requests spreadsheet.');
    r = readRequest_(sh, row);
    var upd = { status: status, visit_date: visit, visit_time: reqClean_(p.visit_time, 20), note_to_requester: reqClean_(p.note_to_requester, 2000) };
    Object.keys(upd).forEach(function (k) {
      if (upd[k] !== r[k]) { sh.getRange(row, REQUEST_COLS.indexOf(k) + 1).setValue(upd[k]); changes.push(k); r[k] = upd[k]; }
    });
    sh.getRange(row, REQUEST_COLS.indexOf('handled_by') + 1).setValue(who); r.handled_by = who;
  } finally { lock.releaseLock(); }
  var logText = (changes.indexOf('status') > -1 ? 'Status set to ' + status : 'Updated') + ' by ' + who;
  if (p.email_requester === true) {
    try { emailRequester_(r); logText += '; emailed requester'; }
    catch (e) { appendRequestLog_(r.request_id, logText + '; EMAIL TO REQUESTER FAILED'); throw new Error('Saved, but the email to the requester could not be sent (' + e.message + ').'); }
  }
  appendRequestLog_(r.request_id, logText);
  return readRequest_(sh, row);
}

function emailRequester_(r) {
  var when = r.visit_date ? reqDay_(r.visit_date) + (r.visit_time ? ', ' + r.visit_time : '') : '';
  var lead = {
    Approved: 'Your request to consult periodicals at the UPFI Film Archives & Library has been approved.' + (when ? ' Please come on ' + when + '.' : ' We will confirm the date of your visit.'),
    Scheduled: 'Your visit to the UPFI Film Archives & Library reading room is scheduled for ' + when + '.',
    Done: 'Thank you for visiting the UPFI Film Archives & Library.',
    Declined: 'We are sorry, but we cannot accommodate your request to consult periodicals at this time.'
  }[r.status];
  var visitInfo = (r.status === 'Approved' || r.status === 'Scheduled')
    ? '\n\nPlease bring a UP ID or a government-issued ID and check in with the staff.\nUPFI Film Archives & Library, 2F Ishmael Bernal Gallery, UPFI Film Center, Osmeña Road, UP Diliman, Quezon City (Monday to Friday, 8 AM to 5 PM).'
    : '';
  var body = 'Dear ' + r.name + ',\n\n' + lead + (r.note_to_requester ? '\n\n' + r.note_to_requester : '') + visitInfo +
    '\n\nYour request (' + r.request_id + '):\n' + r.periodicals +
    '\n\nTo reply, just answer this email.\n\nUPFI Film Archives & Library';
  MailApp.sendEmail({
    to: r.email, replyTo: REQUEST_INBOXES.join(','), name: 'UPFI Film Archives & Library',
    subject: 'Your access request ' + r.request_id + ': ' + r.status.toLowerCase(), body: body
  });
}
