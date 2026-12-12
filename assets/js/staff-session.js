/* Staff sign-in on the website (see apps-script/README.md, "Staff sign-in").
 *
 * After someone signs in on /sign-in.html, the Sheet's script gives this browser a session token, kept in
 * localStorage with the person's name and role. This file:
 *   - shows elements marked data-staff-only (e.g. the Catalogue menu tab, "Edit this record") only to signed-in staff
 *   - shows elements marked data-admin-only only to admins, and data-staff-out only to people who are not signed in
 *   - fills data-staff-name with the signed-in name
 *   - gives the staff pages UPFI_STAFF (token, require, expired, …)
 * Hiding is only for tidiness: the Sheet's script checks the session on every save. */
(function () {
  var K = 'upfiStaffSession';
  var me = document.currentScript;
  var BASE = (me && me.getAttribute('data-base')) || '/';

  function get() {
    try {
      var s = JSON.parse(localStorage.getItem(K) || 'null');
      if (s && s.session && s.expires > Date.now()) return s;
    } catch (e) { /* storage blocked or bad JSON */ }
    return null;
  }
  function signInUrl(next) {
    return BASE + 'sign-in.html?next=' + encodeURIComponent(next || (location.pathname + location.search + location.hash));
  }
  function reveal() {
    var s = get();
    document.querySelectorAll('[data-staff-only]').forEach(function (el) { el.hidden = !s; });
    document.querySelectorAll('[data-admin-only]').forEach(function (el) { el.hidden = !(s && s.role === 'admin'); });
    document.querySelectorAll('[data-requests-only]').forEach(function (el) { el.hidden = !(s && s.requests); });
    document.querySelectorAll('[data-staff-out]').forEach(function (el) { el.hidden = !!s; });
    document.querySelectorAll('[data-staff-name]').forEach(function (el) { el.textContent = s ? s.name : ''; });
  }

  window.UPFI_STAFF = {
    get: get,
    token: function () { var s = get(); return s ? s.session : ''; },
    set: function (s) {
      localStorage.setItem(K, JSON.stringify(s));
      localStorage.removeItem('upfiCataloguerKey'); // older pasted key, replaced by the session
      reveal();
    },
    /* Keep the stored name and role in step with what the script says now (e.g. after an admin changes a role). */
    update: function (who) {
      var s = get(); if (!s || !who) return;
      ['name', 'role', 'email', 'requests'].forEach(function (k) { if (who[k] !== undefined) s[k] = who[k]; });
      localStorage.setItem(K, JSON.stringify(s)); reveal();
    },
    clear: function () { localStorage.removeItem(K); reveal(); },
    signInUrl: signInUrl,
    signOutUrl: BASE + 'sign-in.html?out=1',
    /* Staff pages call this first: no session → go to the sign-in page and come back here afterwards. */
    require: function () { if (get()) return true; location.replace(signInUrl()); return false; },
    /* The script refused the session (expired, removed from the staff list): sign in again. */
    expired: function () { localStorage.removeItem(K); location.replace(signInUrl()); },
    reveal: reveal
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', reveal); else reveal();
  window.addEventListener('storage', function (e) { if (e.key === K) reveal(); });
})();
