/* "+N more" buttons on grouped index headings (_includes/heading-groups.html and the JS-built lists). */
document.addEventListener('click', function (e) {
  var b = e.target.closest('.hg-toggle');
  if (!b) return;
  var row = b.closest('.hg-row'), open = row.classList.toggle('hg-open');
  b.textContent = open ? 'Show fewer' : b.dataset.more;
  b.setAttribute('aria-expanded', open);
});
/* Same markup built in JavaScript, for the magazine search and Browse results. g = {f, p, t, s, l}. */
window.headingGroups = function (g, browseUrl) {
  if (!g) return '';
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function row(cls, label, list, limit, item) {
    if (!list || !list.length) return '';
    var html = '<div class="hg-row ' + cls + '"><span class="hg-label">' + label + '</span><div class="hg-items">';
    list.forEach(function (x, i) { html += item(x, i >= limit ? ' hg-extra' : ''); });
    if (list.length > limit) html += '<button type="button" class="hg-toggle" data-more="+' + (list.length - limit) + ' more">+' + (list.length - limit) + ' more</button>';
    return html + '</div></div>';
  }
  var b = browseUrl;
  var out = row('hg-subjects', 'Subjects', g.s, 8, function (x, c) { return '<a class="hg-subject' + c + '" href="' + b + '#sub=' + encodeURIComponent(x[1]) + '">' + esc(x[0]) + '</a>'; }) +
    row('hg-lcsh', 'LC subjects', g.l, 6, function (x, c) { return '<a class="hg-lc' + c + '" href="' + b + '#lcsh=' + encodeURIComponent(x[1]) + '">' + esc(x[0]) + '</a>'; }) +
    row('hg-films', 'Films', g.f, 4, function (x, c) { return '<a class="hg-film' + c + '" title="' + esc(x[2]) + '" href="' + b + '#film=' + encodeURIComponent(x[1]) + '">' + esc(x[0]) + '</a>'; }) +
    row('hg-people', 'People &amp; orgs', g.p, 6, function (x, c) { return '<a class="hg-person' + (x[2] === 'org' ? ' hg-org' : '') + c + '" href="' + b + '#' + x[2] + '=' + encodeURIComponent(x[1]) + '">' + esc(x[0]) + '</a>'; }) +
    row('hg-tv', 'Television', g.t, 99, function (x, c) { return '<a class="hg-film' + c + '" href="' + b + '#tv=' + encodeURIComponent(x[1]) + '">' + esc(x[0]) + '</a>'; });
  return out ? '<div class="hg">' + out + '</div>' : '';
};
