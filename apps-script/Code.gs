/**
 * UPFI Film Periodical Index — cataloguing forms for the Google Sheet.
 *
 * Adds an "UPFI Index" menu with:
 *   New magazine…  adds a row to Periodicals
 *   New issue…     adds a row to Issues, under a chosen magazine
 *   New article…   adds a row to Articles, under a chosen issue, with searchable heading pickers
 *   Import FIAF authority lists  merges the FIAF subject and corporate-name lists into the authority tabs
 *   Add a cataloguer key… / Cataloguer keys…  give indexers access to the forms on the website
 *
 * Deployed as a web app, the same functions also serve the Catalogue page on the website
 * (doGet/doPost below). Saving from the website needs a cataloguer key.
 *
 * Everything runs inside the spreadsheet (no server). Install: see apps-script/README.md.
 */

var TABS = {
  periodicals: 'Periodicals', issues: 'Issues', articles: 'Articles',
  countries: 'Countries', nature1: 'Nature 1', nature2: 'Nature 2',
  persons: 'Persons', corporate: 'Corporate bodies', films: 'Films', tv: 'TV titles', subjects: 'Subjects'
};
var AUTHORITY_TABS = ['persons', 'corporate', 'films', 'tv', 'subjects'];
var FIAF_BASE = 'https://raw.githubusercontent.com/mrlessegers/periodicals-sandbox/main/data/fiaf/';
var OBJECT_PREFIX = 'upfiperiod_';
var ISSUE_PREFIX = 'UPFI-TCC-PER-';
var MONTHS = { Jan: 'January', Feb: 'February', Mar: 'March', Apr: 'April', May: 'May', Jun: 'June', Jul: 'July',
  Aug: 'August', Sep: 'September', Sept: 'September', Oct: 'October', Nov: 'November', Dec: 'December' };

/* ---------------- menu and dialogs ---------------- */

function onOpen() {
  SpreadsheetApp.getUi().createMenu('UPFI Index')
    .addItem('New magazine…', 'openMagazineForm')
    .addItem('New issue…', 'openIssueForm')
    .addItem('New article…', 'openArticleForm')
    .addItem('Change an issue cover…', 'openCoverForm')
    .addSeparator()
    .addItem('Import FIAF authority lists', 'importFiafAuthorities')
    .addSeparator()
    .addItem('Add a cataloguer key…', 'addCataloguerKey')
    .addItem('Cataloguer keys (list or revoke)…', 'manageCataloguerKeys')
    .addToUi();
}
function openMagazineForm() { openForm_('magazine', 'New magazine record', 720, 560); }
function openIssueForm() { openForm_('issue', 'New issue record', 820, 720); }
function openArticleForm() { openForm_('article', 'New article record', 1100, 820); }
function openCoverForm() { openForm_('cover', 'Issue cover', 820, 720); }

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

function appendRow_(key, obj) {
  var sh = sheet_(key);
  var headers = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].map(String);
  var row = headers.map(function (h) { return obj[h] === undefined ? '' : obj[h]; });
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
  var out = { mode: mode, today: today_() };
  out.periodicals = readTab_('periodicals').rows.map(function (r) {
    return { name: r.periodical_name, publisher: r.publisher, country: r.country, language: r.language, type: r.periodical_type };
  }).sort(function (a, b) { return a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1; });
  out.countries = readTab_('countries').rows.map(function (r) { return [r.code, r.country]; });
  if (mode === 'issue' || mode === 'article' || mode === 'cover') {
    var issues = readTab_('issues').rows;
    var counts = {};
    if (mode === 'article') readTab_('articles').rows.forEach(function (a) { counts[a.issue_id] = (counts[a.issue_id] || 0) + 1; });
    out.issues = issues.map(function (r) {
      return { id: r.identifier, mag: r.periodical_name, vol: r.volume, no: r.issue_number, month: r.month, year: r.date,
        heading: r.source_heading, publisher: r.publisher, link_external: r.link_external, articles: counts[r.identifier] || 0,
        location: r.location, source: r.source, access_conditions: r.access_conditions, rightsstatement: r.rightsstatement, pages: r.pages, cover: r.filename };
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
  }
  return out;
}

/* ---------------- save: magazine ---------------- */

function saveMagazine(m) {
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
  var when = [MONTHS[month] || month, year].filter(String).join(' ');
  return parts.join(', ') + (when ? ' (' + when + ')' : '');
}

function saveIssue(x) {
  var lock = LockService.getDocumentLock(); lock.waitLock(20000);
  try {
    var mag = readTab_('periodicals').rows.filter(function (r) { return r.periodical_name === x.periodical_name; })[0];
    if (!mag) throw new Error('Choose a magazine from the list (add it first with New magazine).');
    if (!/^\d{4}$/.test(String(x.date || ''))) throw new Error('Enter the year as four digits.');
    if (!x.volume && !x.issue_number && !x.month) throw new Error('Enter at least a volume, an issue number or a month.');
    var issues = readTab_('issues').rows;
    var heading = issueHeading_(mag.periodical_name, x.volume, x.issue_number, x.month, x.date);
    if (issues.some(function (r) { return r.source_heading === heading; })) throw new Error('This issue is already catalogued: ' + heading);
    var max = 0;
    issues.forEach(function (r) { var m = String(r.identifier).match(/(\d+)$/); if (m) max = Math.max(max, parseInt(m[1], 10)); });
    var identifier = ISSUE_PREFIX + pad_(max + 1, 5);
    var oid = nextObjectId_();
    appendRow_('issues', {
      objectid: oid.id, identifier: identifier, periodical_name: mag.periodical_name,
      volume: x.volume || '', issue_number: x.issue_number || '', month: x.month || '', date: x.date,
      source_heading: heading, title: heading, publisher: x.publisher || mag.publisher || '',
      pages: x.pages || '', language: x.language || mag.language || 'eng', filename: x.filename || '',
      link_external: x.link_external || '', availability: x.link_external ? 'Yes' : (x.availability || ''),
      copies: x.copies || '1', location: x.location || '', source: x.source || '',
      type: 'Image;StillImage', format: 'image/jpg',
      access_conditions: x.access_conditions || '', rightsstatement: x.rightsstatement || '',
      indexing_history: today_() + ' (Created' + (x.indexer ? '; ' + x.indexer : '') + ')',
      originalorder: oid.order
    });
    return { identifier: identifier, heading: heading };
  } finally { lock.releaseLock(); }
}

/* ---------------- save: article ---------------- */

function saveArticle(a) {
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

    // headings that are new go onto their authority tab, flagged for checking
    var added = [];
    (a.newHeadings || []).forEach(function (h) {
      var tab = readTab_(h.tab);
      if (!tab.rows.some(function (r) { return r.heading === h.heading; })) {
        appendRow_(h.tab, { heading: h.heading, note: 'Added from the article form ' + today_() + (a.indexer ? ' by ' + a.indexer : '') + ' — to be checked', times_used: '1', source: 'UPFI local' });
        added.push(TABS[h.tab] + ': ' + h.heading);
      }
    });

    var authors = a.authors || [];
    var first = authors[0] || {};
    appendRow_('articles', {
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
      subject: (a.subjects || []).join('; '),
      filename: a.filename || '', link_external: issue.link_external || '',
      availability: issue.availability || '', copies: issue.copies || '', location: issue.location || '', source: issue.source || '',
      type: issue.type || 'Image;StillImage', format: issue.format || 'image/jpg',
      access_conditions: issue.access_conditions || '', rightsstatement: issue.rightsstatement || '',
      indexing_history: today_() + ' (Created & Indexed' + (a.indexer ? '; ' + a.indexer : '') + ')',
      originalorder: oid.order
    });
    return { article_identifier: articleId, objectid: oid.id, added: added };
  } finally { lock.releaseLock(); }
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
  var values = [headers].concat(tab.rows.map(function (r) { return headers.map(function (h) { return r[h] === undefined ? '' : r[h]; }); }));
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
    var saves = { saveMagazine: saveMagazine, saveIssue: saveIssue, saveArticle: saveArticle, uploadCover: uploadCover, setIssueCover: setIssueCover };
    if (p.fn === 'getFormData') {
      out = getFormData(['magazine', 'issue', 'article', 'cover'].indexOf(p.mode) > -1 ? p.mode : 'article');
    } else if (p.fn === 'whoami') {
      out = { name: checkKey_(p.key) };
    } else if (saves[p.fn]) {
      var who = checkKey_(p.key);
      var payload = p.payload || {};
      if (!String(payload.indexer || '').trim()) payload.indexer = who;
      out = saves[p.fn](payload);
    } else {
      throw new Error('Unknown request.');
    }
    out = { ok: true, result: out };
  } catch (err) {
    out = { ok: false, error: err && err.message ? err.message : String(err) };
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
  var r = ui.prompt('Cataloguer keys', list + '\n\nTo revoke a key, type its number. Leave blank to close.', ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  var n = parseInt(r.getResponseText(), 10);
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
