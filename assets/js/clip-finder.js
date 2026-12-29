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
    var rows = Array.prototype.map.call(grid.children, function (el) {
      var d = el.dataset, key = fold(d.film).replace(/^(ang mga|ang|mga|the|an|a) (?=.)/, '');
      var r = { el: el, film: d.film, director: d.director, year: d.year, vf: d.vf, count: +d.count, key: key,
        letter: /^[a-z]/.test(key) ? key[0].toUpperCase() : '#', decade: d.year ? d.year.slice(0, 3) + '0s' : '',
        href: el.querySelector('a').href };
      r.text = fold([d.film, d.director, d.year, d.vf].join(' ')); r.words = r.text.split(' ');
      return r;
    });
    var S = readState(['q', 'decade', 'letter', 'sort', 'view', 'tab']);
    var byFilm = function (a, b) { return a.key.localeCompare(b.key) || a.vf.localeCompare(b.vf); };
    var SORT = {
      film: byFilm,
      vf: function (a, b) { return a.vf.localeCompare(b.vf); },
      year: function (a, b) { return (a.year || '9999').localeCompare(b.year || '9999') || byFilm(a, b); },
      new: function (a, b) { return b.year.localeCompare(a.year) || byFilm(a, b); },
      count: function (a, b) { return b.count - a.count || byFilm(a, b); }
    };

    function chips(id, key, all) {
      var values = rows.map(function (r) { return r[key]; }).filter(function (v, i, a) { return v && a.indexOf(v) === i; }).sort();
      if (S[key] && values.indexOf(S[key]) < 0) S[key] = '';
      [''].concat(values).forEach(function (v) {
        var b = document.createElement('button');
        b.type = 'button'; b.textContent = v || all; b.dataset.v = v;
        b.addEventListener('click', function () { S[key] = v; S.show = STEP; render(); });
        $(id).appendChild(b);
      });
    }
    function press(id, v) { Array.prototype.forEach.call($(id).children, function (b) { b.setAttribute('aria-pressed', b.dataset.v === v); }); }

    function render() {
      var m = match(rows, S.q);
      var list = m.rows.filter(function (r) { return (!S.decade || r.decade === S.decade) && (!S.letter || r.letter === S.letter); });
      list.sort(SORT[S.sort] || SORT.film);
      rows.forEach(function (r) { r.el.hidden = true; });
      list.forEach(function (r, i) { r.el.hidden = i >= S.show; grid.appendChild(r.el); });
      $('ffCount').textContent = !list.length ? 'No films found. Try fewer words or clear the filters.' :
        (m.close ? 'Close spellings: ' : '') + plural(list.length, 'film') + (list.length > S.show ? ', showing ' + S.show : '');
      $('ffMore').hidden = list.length <= S.show;
      press('ffDecades', S.decade); press('ffLetters', S.letter);
      $('ffSort').value = SORT[S.sort] ? S.sort : 'film';
      grid.classList.toggle('as-list', S.view === 'list');
      $('ffView').textContent = S.view === 'list' ? 'Covers' : 'List';
      $('ffView').setAttribute('aria-label', S.view === 'list' ? 'Show as covers' : 'Show as a list');
      tab();
      writeState(S);
    }

    function closeSuggest() { sug.hidden = true; active = -1; box.setAttribute('aria-expanded', 'false'); box.removeAttribute('aria-activedescendant'); }
    function suggest() {
      sug.textContent = ''; active = -1; box.removeAttribute('aria-activedescendant');
      var q = fold(box.value);
      if (q.length < 2) return closeSuggest();
      var starts = function (r) { return r.key.indexOf(q) === 0 || fold(r.film).indexOf(q) === 0 ? 0 : 1; };
      shown = match(rows, box.value).rows.slice().sort(function (a, b) { return starts(a) - starts(b) || byFilm(a, b); }).slice(0, 6);
      shown.forEach(function (r, i) {
        var li = document.createElement('li'), t = document.createElement('b'), s = document.createElement('span');
        li.id = 'ffS' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
        t.textContent = r.film; s.textContent = [r.director, r.year, r.vf].filter(Boolean).join(' · ');
        li.appendChild(t); li.appendChild(s);
        li.addEventListener('mousedown', function (e) { e.preventDefault(); });
        li.addEventListener('click', function () { closeSuggest(); location.href = r.href; });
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
      if (active >= 0 && !sug.hidden) { location.href = shown[active].href; return; }
      closeSuggest(); box.blur();
    });
    $('ffSort').addEventListener('change', function () { S.sort = this.value === 'film' ? '' : this.value; S.show = STEP; render(); });
    $('ffView').addEventListener('click', function () { S.view = S.view === 'list' ? '' : 'list'; render(); });
    $('ffMore').addEventListener('click', function () { S.show += STEP; render(); });

    var tabs = [$('tabFolders'), $('tabPapers')], panels = [$('panelFolders'), $('panelPapers')];
    function tab() {
      var on = S.tab === 'papers' ? 1 : 0;
      tabs.forEach(function (t, i) { t.setAttribute('aria-selected', String(i === on)); t.tabIndex = i === on ? 0 : -1; panels[i].hidden = i !== on; });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { S.tab = i ? 'papers' : ''; tab(); writeState(S); });
      t.addEventListener('keydown', function (e) { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { tabs[1 - i].click(); tabs[1 - i].focus(); } });
    });

    chips('ffDecades', 'decade', 'All years'); chips('ffLetters', 'letter', 'A–Z');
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
