/* Finder for the UPFI Newsclippings home (folders) and newspaper pages (clippings).
 * The full list is in the page, so without this script everything still shows.
 * Choices are kept in the address (?q=…&decade=…), so Back returns to the same results. */
(function () {
  'use strict';
  var STEP = window.matchMedia('(min-width: 992px)').matches ? 30 : 24; /* full rows of 5 cards on desktop, 2 on a phone */
  function $(id) { return document.getElementById(id); }
  function fold(s) { return String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/['’‘]/g, '').replace(/[^a-z0-9]+/g, ' ').trim(); }
  function words(s) { var f = fold(s); return f ? f.split(' ') : []; }
  function plural(n, one) { return n.toLocaleString('en') + ' ' + one + (n === 1 ? '' : 's'); }

  /* Fewest single-letter changes (add, drop, replace, swap neighbours) from a to b, or to the start of b. */
  function distance(a, b) {
    var before, prev = [], row, i, j, best;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    for (i = 1; i <= a.length; i++) {
      row = [i];
      for (j = 1; j <= b.length; j++) {
        row[j] = Math.min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) row[j] = Math.min(row[j], before[j - 2] + 1);
      }
      before = prev; prev = row;
    }
    best = prev[b.length];
    for (j = Math.max(1, a.length - 1); j < b.length; j++) best = Math.min(best, prev[j]);
    return best;
  }
  function near(q, list) {
    var allowed = q.length >= 7 ? 2 : q.length >= 4 ? 1 : 0;
    return list.some(function (w) { return w.indexOf(q) === 0 || (allowed && distance(q, w) <= allowed); });
  }
  /* Rows holding every word typed; if there are none, rows with close spellings. */
  function match(rows, q) {
    var qs = words(q);
    if (!qs.length) return { rows: rows, close: false };
    var hit = rows.filter(function (r) { return qs.every(function (w) { return r.text.indexOf(w) >= 0; }); });
    if (hit.length) return { rows: hit, close: false };
    hit = rows.filter(function (r) { return qs.every(function (w) { return near(w, r.words); }); });
    return { rows: hit, close: hit.length > 0 };
  }

  /* A Vertical File code as people type it: VF0675, vf 675, 0675, 675, or one sheet, VF0675-07. Else null. */
  function vfCode(q) {
    var m = /^\s*(vf)?[\s.-]*(\d{1,4})(?:\s*[-\/]\s*(\d{1,4})([a-z]?))?\s*$/i.exec(q || '');
    return m && { prefix: !!m[1] || !!m[3], digits: m[2], number: +m[2], sheet: m[3] ? +m[3] : 0, letter: (m[4] || '').toLowerCase() };
  }
  /* Folders for a code: the exact number, or, while a VF code is still being typed, those that begin with it. */
  function matchCode(rows, code) {
    var exact = rows.filter(function (r) { return +r.vf.slice(2) === code.number; });
    if (code.sheet || !code.prefix) return exact;
    return exact.concat(rows.filter(function (r) { return exact.indexOf(r) < 0 && r.vf.slice(2).indexOf(code.digits) === 0; }));
  }

  function readState(keys) {
    var p = new URLSearchParams(location.search), s = {};
    keys.forEach(function (k) { s[k] = p.get(k) || ''; });
    s.show = Math.max(STEP, parseInt(p.get('show'), 10) || STEP);
    return s;
  }
  function writeState(s) {
    var p = new URLSearchParams();
    Object.keys(s).forEach(function (k) { if (s[k] && !(k === 'show' && s[k] === STEP)) p.set(k, s[k]); });
    var q = p.toString();
    try { history.replaceState(history.state, '', location.pathname + (q ? '?' + q : '')); } catch (e) { /* Safari limits rapid calls */ }
  }

  function folders() {
    var grid = $('folderGrid'), box = $('ffQ'), sug = $('ffSuggest'), active = -1, shown = [];
    var KIND = {
      '': { find: 'Find a film, person, organisation or subject', one: 'folder' },
      film: { name: 'Film', find: 'Find a film', one: 'film folder' },
      person: { name: 'Personality', find: 'Find a personality', one: 'personality', many: 'personalities' },
      org: { name: 'Organisation', find: 'Find an organisation', one: 'organisation' },
      subject: { name: 'Subject', find: 'Find a subject', one: 'subject' }
    };
    function sortKey(s) { return fold(s).replace(/^(ang mga|ang|mga|the|an|a) (?=.)/, ''); }
    function letterOf(key) { return /^[a-z]/.test(key) ? key[0].toUpperCase() : '#'; }

    var rows = Array.prototype.map.call(grid.children, function (el) {
      var d = el.dataset, key = sortKey(d.film);
      var r = { el: el, label: d.film, director: d.director, year: d.year, vf: d.vf, kind: d.kind, count: +d.count, sheets: (d.sheets || '').split(' '), key: key,
        letter: letterOf(key), decade: d.year ? d.year.slice(0, 3) + '0s' : '', href: el.querySelector('a').href };
      r.text = fold([d.film, d.director, d.year, d.vf].join(' ')); r.words = r.text.split(' '); r.within = [];
      return r;
    });
    var heads = JSON.parse($('ffData').textContent).map(function (h) {
      var key = sortKey(h.label), text = fold(h.label);
      var x = { id: h.key + ':' + h.heading, kind: h.kind, label: h.label, browse: h.key + '=' + encodeURIComponent(h.heading), n: h.n,
        key: key, letter: letterOf(key), text: text, words: text.split(' '),
        folders: h.f.map(function (i) { return rows[i]; }), own: h.own.map(function (i) { return rows[i]; }) };
      x.folders.forEach(function (r) { r.within.push(text); });
      return x;
    });
    /* "All" also finds a folder by any heading inside it. */
    rows.forEach(function (r) { r.wide = { row: r, text: r.text + ' ' + r.within.join(' ') }; r.wide.words = r.wide.text.split(' '); });

    var KEYS = ['q', 'kind', 'heading', 'decade', 'letter', 'sort', 'view'], S = readState(KEYS);
    var byName = function (a, b) { return a.key.localeCompare(b.key) || (a.vf || a.id).localeCompare(b.vf || b.id); };
    var SORT = {
      name: byName,
      vf: function (a, b) { return a.vf.localeCompare(b.vf); },
      year: function (a, b) { return (a.year || '9999').localeCompare(b.year || '9999') || byName(a, b); },
      new: function (a, b) { return b.year.localeCompare(a.year) || byName(a, b); },
      count: function (a, b) { return b.count - a.count || byName(a, b); }
    };
    function chosen() { return S.heading ? heads.filter(function (h) { return h.id === S.heading; })[0] : null; }
    function listsHeadings() { return !chosen() && ['person', 'org', 'subject'].indexOf(S.kind) >= 0; }

    /* Folders for the present choices. Folders matched by their own title come before those matched by a heading inside. */
    function findFolders(q) {
      var h = chosen(), pool = h ? h.folders : S.kind === 'film' ? rows.filter(function (r) { return r.kind === 'film'; }) : rows;
      var code = vfCode(q), byCode = code ? matchCode(pool, code) : [];
      rows.forEach(function (r) { r.first = 1; });
      if (code && (code.prefix || byCode.length)) {
        byCode.forEach(function (r) { if (+r.vf.slice(2) === code.number) r.first = 0; });
        /* a bare number can also be a year or part of a title */
        var others = code.prefix ? [] : match(pool, q);
        if (others.rows && !others.close) others.rows.forEach(function (r) { if (byCode.indexOf(r) < 0) byCode.push(r); });
        return { rows: byCode, close: false, ranked: true };
      }
      if (h || S.kind === 'film') return match(pool, q);
      var qs = words(q), m = match(pool.map(function (r) { return r.wide; }), q);
      var list = m.rows.map(function (w) { return w.row; });
      rows.forEach(function (r) { r.first = qs.length && qs.every(function (w) { return r.text.indexOf(w) >= 0; }) ? 0 : 1; });
      return { rows: list, close: m.close, ranked: qs.length > 0 };
    }

    function chips(id, key, all, values) {
      var el = $(id);
      if (S[key] && values.indexOf(S[key]) < 0) S[key] = '';
      var sig = values.join();
      if (el.dataset.sig !== sig) {
        el.dataset.sig = sig; el.textContent = '';
        [''].concat(values).forEach(function (v) {
          var b = document.createElement('button');
          b.type = 'button'; b.textContent = v || all; b.dataset.v = v;
          b.addEventListener('click', function () { S[key] = v; S.show = STEP; render(); });
          el.appendChild(b);
        });
      }
      Array.prototype.forEach.call(el.children, function (b) { b.setAttribute('aria-pressed', String(b.dataset.v === S[key])); });
    }
    function distinct(list, key) { return list.map(function (r) { return r[key]; }).filter(function (v, i, a) { return v && a.indexOf(v) === i; }).sort(); }

    function headingRows(list, limit) {
      var ul = $('ffHeadings');
      ul.textContent = '';
      list.slice(0, limit).forEach(function (h) {
        var li = document.createElement('li'), b = document.createElement('button'), t = document.createElement('b'), s = document.createElement('span');
        b.type = 'button'; t.textContent = h.label;
        s.textContent = (h.own.length ? 'Own folder · ' : '') + plural(h.n, 'clipping') + ' in ' + plural(h.folders.length, 'folder');
        b.appendChild(t); b.appendChild(s); li.appendChild(b); ul.appendChild(li);
        b.addEventListener('click', function () { choose(h); });
      });
      ul.hidden = !list.length;
      $('ffMoreHeadings').hidden = list.length <= limit;
    }
    function count(n, k, close) {
      var one = KIND[k].one, many = KIND[k].many || one + 's';
      return (close ? 'Close spellings: ' : '') + n.toLocaleString('en') + ' ' + (n === 1 ? one : many) + (n > S.show ? ', showing ' + S.show : '');
    }

    function render() {
      var h = chosen(), papers = S.kind === 'papers', byHeading = listsHeadings();
      if (!h) S.heading = '';
      if (!papers && !KIND[S.kind]) S.kind = '';
      Array.prototype.forEach.call($('clipKinds').children, function (b) { b.setAttribute('aria-pressed', String(b.dataset.kind === S.kind)); });
      $('panelFolders').hidden = papers; $('panelPapers').hidden = !papers;
      if (papers) return writeState(S);

      $('ffLabel').textContent = h ? 'Search in these folders' : KIND[S.kind].find;
      $('ffChosen').hidden = !h;
      if (h) {
        $('ffChosenKind').textContent = KIND[h.kind].name; $('ffChosenLabel').textContent = h.label;
        $('ffChosenBrowse').href = $('ffChosenBrowse').href.split('#')[0] + '#' + h.browse;
      }
      grid.hidden = byHeading; $('ffSort').hidden = $('ffView').hidden = $('ffDecades').hidden = byHeading;
      $('ffAlso').hidden = true;
      rows.forEach(function (r) { r.el.hidden = true; });

      if (byHeading) {
        var pool = heads.filter(function (x) { return x.kind === S.kind; });
        chips('ffLetters', 'letter', 'A–Z', distinct(pool, 'letter'));
        var hm = match(pool, S.q);
        var found = hm.rows.filter(function (x) { return !S.letter || x.letter === S.letter; }).sort(byName);
        headingRows(found, S.show);
        $('ffMore').hidden = true;
        $('ffCount').textContent = found.length ? count(found.length, S.kind, hm.close) : 'Nothing found. Try fewer words, or look under All.';
      } else {
        var base = h ? h.folders : S.kind === 'film' ? rows.filter(function (r) { return r.kind === 'film'; }) : rows;
        chips('ffDecades', 'decade', 'All years', distinct(base, 'decade')); chips('ffLetters', 'letter', 'A–Z', distinct(base, 'letter'));
        $('ffDecades').hidden = $('ffDecades').children.length < 3; $('ffLetters').hidden = $('ffLetters').children.length < 3;
        var m = findFolders(S.q), order = SORT[S.sort] || SORT.name;
        var list = m.rows.filter(function (r) { return (!S.decade || r.decade === S.decade) && (!S.letter || r.letter === S.letter); });
        list.sort(function (a, b) {
          var own = h ? h.own.indexOf(b) - h.own.indexOf(a) : 0;
          return own || (m.ranked && !S.sort ? a.first - b.first : 0) || order(a, b);
        });
        list.forEach(function (r, i) { r.el.hidden = i >= S.show; grid.appendChild(r.el); });
        $('ffMore').hidden = list.length <= S.show;
        $('ffCount').textContent = list.length ? count(list.length, h ? '' : S.kind, m.close) : 'No folders found. Try fewer words or clear the filters.';
        $('ffSort').value = SORT[S.sort] ? S.sort : 'name';
        grid.classList.toggle('as-list', S.view === 'list');
        $('ffView').textContent = S.view === 'list' ? 'Covers' : 'List';
        $('ffView').setAttribute('aria-label', S.view === 'list' ? 'Show as covers' : 'Show as a list');
        /* films that are only mentioned in other folders have no card, so they are listed under the cards */
        var also = S.kind === 'film' && !h && !S.decade ? match(heads.filter(function (x) { return x.kind === 'film' && !x.own.length; }), S.q).rows
          .filter(function (x) { return !S.letter || x.letter === S.letter; }).sort(byName) : [];
        headingRows(also, S.show); $('ffAlso').hidden = !also.length;
        if (!list.length && also.length) $('ffCount').textContent = 'No film folder of that name, but it is in the clippings below.';
        if (!$('ffMore').hidden) $('ffMoreHeadings').hidden = true;
      }
      writeState(S);
    }

    /* Choosing a kind or a heading is a step that Back undoes. */
    function step(change) {
      try { history.pushState(null, '', location.href); } catch (e) { /* keep going without the extra step */ }
      Object.keys(change).forEach(function (k) { S[k] = change[k]; });
      S.show = STEP; box.value = S.q; closeSuggest(); render();
    }
    function choose(h) {
      step({ heading: h.id, kind: h.kind, q: '', decade: '', letter: '' });
      $('clipKinds').scrollIntoView({ block: 'start' });
      $('ffChosenClear').focus({ preventScroll: true });
    }
    window.addEventListener('popstate', function () { S = readState(KEYS); box.value = S.q; closeSuggest(); render(); });
    Array.prototype.forEach.call($('clipKinds').children, function (b) {
      b.addEventListener('click', function () { step({ kind: b.dataset.kind, heading: '', decade: '', letter: '' }); });
    });
    $('ffChosenClear').addEventListener('click', function () { step({ heading: '', q: '', decade: '', letter: '' }); });

    function closeSuggest() { sug.hidden = true; active = -1; box.setAttribute('aria-expanded', 'false'); box.removeAttribute('aria-activedescendant'); }
    function suggest() {
      sug.textContent = ''; active = -1; box.removeAttribute('aria-activedescendant');
      var q = fold(box.value), h = chosen();
      var code = vfCode(box.value), coded = code ? matchCode(rows, code) : [];
      if (q.length < 2 && !coded.length) return closeSuggest();
      var best = function (x) { return x.key.indexOf(q) === 0 || fold(x.label).indexOf(q) === 0 ? 0 : 1; };
      var rank = function (a, b) { return best(a) - best(b) || byName(a, b); };
      var pool = h ? h.folders : rows.filter(function (r) { return !S.kind || r.kind === S.kind; });
      var fm = match(pool, box.value);
      var hm = h ? { rows: [], close: false } : match(heads.filter(function (x) { return (!S.kind || x.kind === S.kind) && !(x.kind === 'film' && x.own.length); }), box.value);
      if (fm.close !== hm.close) { if (fm.close && hm.rows.length) fm.rows = []; if (hm.close && fm.rows.length) hm.rows = []; }
      var f = fm.rows.slice().sort(rank).map(function (r) {
        return { label: r.label, kind: r.kind ? KIND[r.kind].name + ' folder' : 'Folder', note: [r.director, r.year, r.vf].filter(Boolean).join(' · '), href: r.href, go: function () { location.href = r.href; } };
      });
      var g = hm.rows.slice().sort(rank).map(function (x) {
        return { label: x.label, kind: KIND[x.kind].name, note: plural(x.n, 'clipping') + ' in ' + plural(x.folders.length, 'folder'), go: function () { choose(x); } };
      });
      if (code && (code.prefix || coded.length)) {
        var c = [];
        coded.slice(0, 6).forEach(function (r) {
          if (code.sheet) {
            r.sheets.forEach(function (s) {
              if (parseInt(s, 10) === code.sheet && (!code.letter || s.slice(-1) === code.letter)) {
                c.push({ label: r.vf + '-' + s, kind: 'Clipping', note: 'Sheet ' + s + ' in ' + r.label, exact: true, go: function () { location.href = r.href.replace(/vf\/[^\/]*$/, 'c/' + r.vf + '-' + s + '.html'); } });
              }
            });
          }
          c.push({ label: r.label, kind: r.vf, note: code.sheet && !c.length ? 'Sheet ' + code.sheet + ' is not on the site. Open the folder.' : [r.director, r.year, plural(r.count, 'clipping')].filter(Boolean).join(' · '),
            exact: code.prefix && !c.length && +r.vf.slice(2) === code.number, go: function () { location.href = r.href; } });
        });
        var seen = coded.map(function (r) { return r.href; });
        f = c.concat(code.prefix ? [] : fm.close ? [] : f.filter(function (x) { return seen.indexOf(x.href) < 0; }));
        if (code.prefix || hm.close) g = [];
      }
      var room = 7, nf = Math.min(f.length, Math.max(4, room - g.length));
      shown = f.slice(0, nf).concat(g.slice(0, room - nf));
      shown.forEach(function (r, i) {
        var li = document.createElement('li'), k = document.createElement('i'), t = document.createElement('b'), s = document.createElement('span');
        li.id = 'ffS' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
        k.textContent = r.kind; t.textContent = r.label; s.textContent = r.note;
        li.appendChild(k); li.appendChild(t); li.appendChild(s);
        li.addEventListener('mousedown', function (e) { e.preventDefault(); });
        li.addEventListener('click', function () { closeSuggest(); r.go(); });
        sug.appendChild(li);
      });
      sug.hidden = !shown.length;
      box.setAttribute('aria-expanded', String(!!shown.length));
    }
    box.addEventListener('input', function () { S.q = box.value; S.show = STEP; render(); suggest(); });
    box.addEventListener('blur', closeSuggest);
    box.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') return closeSuggest();
      if (sug.hidden || (e.key !== 'ArrowDown' && e.key !== 'ArrowUp')) return;
      e.preventDefault();
      active = (active + (e.key === 'ArrowDown' ? 1 : active < 0 ? 0 : -1) + shown.length) % shown.length;
      Array.prototype.forEach.call(sug.children, function (li, i) { li.setAttribute('aria-selected', String(i === active)); });
      box.setAttribute('aria-activedescendant', 'ffS' + active);
    });
    $('folderFinder').addEventListener('submit', function (e) {
      e.preventDefault();
      if (!sug.hidden && (active >= 0 || (shown[0] && shown[0].exact))) { shown[Math.max(active, 0)].go(); return; } /* Enter on a full code opens it */
      closeSuggest(); box.blur();
    });
    $('ffSort').addEventListener('change', function () { S.sort = this.value === 'name' ? '' : this.value; S.show = STEP; render(); });
    $('ffView').addEventListener('click', function () { S.view = S.view === 'list' ? '' : 'list'; render(); });
    [$('ffMore'), $('ffMoreHeadings')].forEach(function (b) { b.addEventListener('click', function () { S.show += STEP; render(); }); });

    box.value = S.q;
    $('folderFinder').hidden = $('folderCount').hidden = false;
    render();
  }

  function clippings() {
    var list = $('clipList'), heads = {}, rows = [];
    Array.prototype.forEach.call(list.children, function (el) {
      if (el.classList.contains('clip-year')) { heads[el.dataset.year] = el; return; }
      var text = fold(el.querySelector('.clip-headline').textContent + ' ' + el.querySelector('.clip-meta').textContent);
      rows.push({ el: el, year: el.dataset.year, type: el.dataset.type, text: text, words: text.split(' ') });
    });
    var S = readState(['q', 'year', 'type']);
    function options(id, key) {
      var n = {};
      rows.forEach(function (r) { n[r[key]] = (n[r[key]] || 0) + 1; });
      Object.keys(n).filter(Boolean).sort().forEach(function (v) { $(id).add(new Option(v + ' (' + n[v] + ')', v)); });
      if (!n[S[key]]) S[key] = '';
      $(id).value = S[key];
      $(id).addEventListener('change', function () { S[key] = this.value; S.show = STEP; render(); });
    }
    function render() {
      var m = match(rows, S.q), per = {}, seen = {};
      var hit = m.rows.filter(function (r) { return (!S.year || r.year === S.year) && (!S.type || r.type === S.type); });
      rows.forEach(function (r) { r.el.hidden = true; });
      hit.forEach(function (r, i) { per[r.year] = (per[r.year] || 0) + 1; if (i < S.show) { r.el.hidden = false; seen[r.year] = true; } });
      Object.keys(heads).forEach(function (y) { heads[y].hidden = !seen[y]; heads[y].lastElementChild.textContent = per[y] ? plural(per[y], 'clipping') : ''; });
      $('pfCount').textContent = !hit.length ? 'No clippings found. Try fewer words or clear the filters.' :
        (m.close ? 'Close spellings: ' : '') + plural(hit.length, 'clipping') + (hit.length > S.show ? ', showing ' + S.show : '');
      $('pfMore').hidden = hit.length <= S.show;
      writeState(S);
    }
    options('pfYear', 'year'); options('pfType', 'type');
    $('pfQ').value = S.q;
    $('pfQ').addEventListener('input', function () { S.q = this.value; S.show = STEP; render(); });
    $('paperFinder').addEventListener('submit', function (e) { e.preventDefault(); $('pfQ').blur(); });
    $('pfMore').addEventListener('click', function () { S.show += STEP; render(); });
    $('paperFinder').hidden = $('paperCount').hidden = false;
    render();
  }

  if ($('folderFinder')) folders();
  if ($('paperFinder')) clippings();
})();
