/* Spectrum: theme toggle, compare tray, Ctrl+K search palette. No framework needed; HTMX does the server calls. */
(function () {
  'use strict';
  var root = document.documentElement;
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var store = {
    get: function (k, d) { try { var v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  };

  /* ---- theme ---- */
  function currentTheme() {
    return root.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  }
  document.addEventListener('click', function (e) {
    if (!e.target.closest('[data-theme-toggle]')) return;
    var next = currentTheme() === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('theme', next); } catch (err) {}
  });

  /* ---- catalog brand chips keep the hidden filter field in sync ---- */
  document.addEventListener('click', function (e) {
    var c = e.target.closest('.chip[data-brand]');
    var f = $('#filters [name=brand]');
    if (c && f) f.value = c.dataset.brand;
  });

  /* ---- compare tray (selection lives in this browser) ---- */
  var MAX = 3;
  function picked() { return store.get('cmp', []); }
  function paintCards() {
    var sel = picked();
    document.querySelectorAll('.cmp[data-slug], .cmp-inline[data-slug]').forEach(function (b) {
      var on = sel.indexOf(b.dataset.slug) >= 0;
      b.classList.toggle('on', on);
      var inline = b.classList.contains('cmp-inline');
      b.textContent = (on ? '✓' : '+') + (inline ? ' ' + (b.dataset.label || 'Compare') : '');
      b.setAttribute('aria-pressed', on);
    });
    var tray = $('#tray'), tpl = $('#tray-tpl');
    if (!tray || !tpl) return;
    tray.replaceChildren(tpl.content.cloneNode(true));
    $('[data-n]', tray).textContent = sel.length;
    $('[data-go]', tray).href = tray.dataset.compareUrl + '?ids=' + encodeURIComponent(sel.join(','));
    var onComparePage = location.pathname === new URL(tray.dataset.compareUrl, location.href).pathname;
    tray.classList.toggle('show', sel.length > 0 && !onComparePage);
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.cmp[data-slug], .cmp-inline[data-slug]');
    if (b) {
      e.preventDefault(); e.stopPropagation();
      var sel = picked(), i = sel.indexOf(b.dataset.slug);
      if (i >= 0) sel.splice(i, 1); else if (sel.length < MAX) sel.push(b.dataset.slug);
      store.set('cmp', sel); paintCards(); return;
    }
    if (e.target.closest('[data-clear]')) { store.set('cmp', []); paintCards(); }
  });
  document.addEventListener('htmx:afterSwap', paintCards);
  document.addEventListener('DOMContentLoaded', paintCards);

  /* ---- confirmation dialog: any <form data-confirm="question" data-confirm-ok="Button label" [data-danger]> ---- */
  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (!form.matches || !form.matches('form[data-confirm]') || form.dataset.confirmed) return;
    e.preventDefault();
    var opener = document.activeElement;
    var dlg = document.createElement('dialog');
    dlg.className = 'card confirm';
    dlg.setAttribute('aria-labelledby', 'cf-q');
    var q = document.createElement('p'); q.id = 'cf-q'; q.textContent = form.dataset.confirm;
    var row = document.createElement('div'); row.className = 'row';
    var ok = document.createElement('button'); ok.type = 'button'; ok.textContent = form.dataset.confirmOk || 'Confirm';
    ok.className = 'btn' + (form.hasAttribute('data-danger') ? ' danger' : '');
    var no = document.createElement('button'); no.type = 'button'; no.className = 'btn ghost'; no.textContent = 'Cancel';
    row.append(ok, no); dlg.append(q, row); document.body.appendChild(dlg);
    function done() { dlg.close(); dlg.remove(); if (opener && opener.focus) opener.focus(); }
    no.addEventListener('click', done);
    dlg.addEventListener('cancel', function (ev) { ev.preventDefault(); done(); });
    dlg.addEventListener('click', function (ev) { if (ev.target === dlg) done(); });
    ok.addEventListener('click', function () { form.dataset.confirmed = '1'; dlg.close(); dlg.remove(); form.submit(); });
    dlg.showModal();
    no.focus();  // the safe choice is focused first, so a stray Enter never confirms
  }, true);

  /* ---- search palette ---- */
  var isMac = /Mac|iPhone|iPad/i.test(navigator.platform);
  document.querySelectorAll('[data-kbd]').forEach(function (k) { k.textContent = isMac ? '⌘K' : 'Ctrl K'; });
  var lastFocus = null;
  function open() {
    var modal = $('#modal'), tpl = $('#palette-tpl');
    if (!modal || !tpl || $('#sq')) return close();
    lastFocus = document.activeElement;
    modal.replaceChildren(tpl.content.cloneNode(true));
    if (window.htmx) htmx.process(modal);
    $('#sq').focus();
  }
  function close() {
    var modal = $('#modal');
    if (modal) modal.replaceChildren();
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  function items() { return Array.prototype.slice.call(document.querySelectorAll('#sres .pit')); }
  function activate(i) {
    var list = items(); if (!list.length) return;
    i = (i + list.length) % list.length;
    list.forEach(function (el, k) { el.classList.toggle('on', k === i); });
    list[i].scrollIntoView({ block: 'nearest' });
  }
  document.addEventListener('htmx:afterSwap', function (e) { if (e.target.id === 'sres') activate(0); });
  document.addEventListener('click', function (e) {
    if (e.target.closest('[data-search]')) { open(); return; }
    var scrim = e.target.closest('[data-close]');
    if (scrim && e.target === scrim) close();
  });
  document.addEventListener('mousemove', function (e) {
    var it = e.target.closest && e.target.closest('#sres .pit');
    if (it && !it.classList.contains('on')) activate(items().indexOf(it));
  });
  document.addEventListener('keydown', function (e) {
    var typing = /INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '');
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); open(); return; }
    if (e.key === '/' && !typing && !$('#sq')) { e.preventDefault(); open(); return; }
    if (!$('#sq')) return;
    var list = items(), cur = list.findIndex(function (el) { return el.classList.contains('on'); });
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowDown') { e.preventDefault(); activate(cur + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); activate(cur - 1); }
    else if (e.key === 'Enter' && list[cur]) { e.preventDefault(); list[cur].click(); }
  });
})();
