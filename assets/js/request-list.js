/* Reading-room request list ("cart"), kept in this browser only (localStorage).
 * Buttons: <button data-reqlist-add data-id="ISSUE_ID" data-label="Magazine, Vol. 1, no. 2 (1994)" data-url="/issues/…" [data-article="Title, pp. 3-5"]>
 * The menu shows "Request list (n)" when the list has items; the Request access page reads and clears it. */
(function () {
  var KEY = 'upfiRequestList', MAX = 30;
  function read() { try { var v = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  function write(list) { try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, MAX))); } catch (e) {} refresh(); }
  function has(id) { return read().some(function (x) { return x.id === id; }); }
  function add(item) {
    var list = read(), cur = list.filter(function (x) { return x.id === item.id; })[0];
    if (cur) {
      if (item.article && (cur.articles || []).indexOf(item.article) < 0) cur.articles = (cur.articles || []).concat(item.article).slice(0, 20);
    } else {
      if (list.length >= MAX) { alertFull(); return false; }
      list.push({ id: item.id, label: item.label, url: item.url || '', articles: item.article ? [item.article] : [] });
    }
    write(list); return true;
  }
  function alertFull() { var n = document.querySelector('[data-reqlist-note]'); if (n) n.textContent = 'Your request list is full (' + MAX + ' issues). Send it, then start a new one.'; }
  function remove(id) { write(read().filter(function (x) { return x.id !== id; })); }
  function clear() { write([]); }
  function refresh() {
    var n = read().length;
    document.querySelectorAll('[data-reqlist-count]').forEach(function (el) { el.textContent = n; });
    document.querySelectorAll('[data-reqlist-nav]').forEach(function (el) { el.hidden = !n; });
    document.querySelectorAll('[data-reqlist-add]').forEach(function (b) {
      var item = read().filter(function (x) { return x.id === b.dataset.id; })[0];
      var inList = !!item && (!b.dataset.article || (item.articles || []).indexOf(b.dataset.article) > -1);
      b.classList.toggle('in-list', inList);
      b.textContent = inList ? '✓ In your request list' : (b.dataset.text || 'Add to request list');
      var after = b.parentNode.querySelector('[data-reqlist-after]'); if (after) after.hidden = !inList;
    });
    document.dispatchEvent(new CustomEvent('reqlist:change'));
  }
  window.UPFIRequestList = { read: read, add: add, remove: remove, clear: clear, has: has, refresh: refresh };
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-reqlist-add]');
    if (!b) return;
    e.preventDefault();
    if (b.classList.contains('in-list')) return;
    add({ id: b.dataset.id, label: b.dataset.label, url: b.dataset.url, article: b.dataset.article || '' });
  });
  window.addEventListener('storage', function (e) { if (e.key === KEY) refresh(); });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', refresh); else refresh();
})();
