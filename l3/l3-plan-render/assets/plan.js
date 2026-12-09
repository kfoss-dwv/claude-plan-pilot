// claude-plan-pilot page runtime (l3-plan-render). Tabs + folds, then three stored parts:
//   answers/{qid}      Q/A boxes        page writes {choice, note, sent, source:"page", updatedAt}
//   challenges/{cid}   Challenge cards  page writes {status, note, sent, source:"page", updatedAt}
// `sent` is set by the respond button (or Enter in the note) and cleared by any later edit;
// a waiting agent wakes on a new `sent`.
//   comments/{id}      Comment layer    page writes {md, node, quote, text, status, createdAt}
// Agents write the same rows (review, applied, resolution, reply) into X.state.json.
// Baseline = the state baked in at build (#plan-state). Served by serve.py, reads poll
// /__plan/state and writes POST /__plan/<coll>/<id>; the page reloads when the .md is rebuilt.
// As a claude.ai artifact with the db capability, the same calls go to window.claude db.
// Opened as file://, edits stay in this browser and the copy buttons are the way out.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const has = (v) => typeof v === 'string' && v.trim() !== '';
  const meta = (n) => { const m = document.querySelector(`meta[name="${n}"]`); return m ? m.content : ''; };
  const MD = meta('plan-md') || 'plan.md';
  const BUILD = meta('plan-build');
  const PAGE = encodeURIComponent(location.pathname);
  const when = (iso) => {
    const d = new Date(iso);
    if (!has(iso) || isNaN(d)) return null;
    const m = Math.round((Date.now() - d) / 60000);
    const ago = m < 1 ? 'just now' : m < 60 ? `${m} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} d ago`;
    return { ago, full: d.toLocaleString() };
  };
  let baked = {};
  try { baked = JSON.parse(($('#plan-state') || {}).textContent || '{}') || {}; } catch (e) { baked = {}; }
  const draftKey = 'plan-pilot:' + location.pathname + ':' + MD;
  const loadDraft = () => { try { return JSON.parse(localStorage.getItem(draftKey) || '{}'); } catch (e) { return {}; } };
  const saveDraft = (d) => { try { localStorage.setItem(draftKey, JSON.stringify(d)); } catch (e) { /* storage blocked */ } };
  const copyText = (txt, msgEl, okText, fallbackPre) => {
    const fallback = () => {
      if (fallbackPre) { fallbackPre.hidden = false; fallbackPre.textContent = txt; const rg = document.createRange(); rg.selectNodeContents(fallbackPre); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(rg); }
      if (msgEl) msgEl.textContent = 'Copy was blocked.' + (fallbackPre ? ' The text is selected below.' : '');
    };
    try { navigator.clipboard.writeText(txt).then(() => { if (msgEl) msgEl.textContent = okText; }, fallback); } catch (e) { fallback(); }
  };

  // ---------- tabs + folds ----------
  const tabs = $$('.tabs [role="tab"]');
  const show = (id, focus) => {
    for (const t of tabs) {
      const on = t.getAttribute('aria-controls') === id;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      const p = document.getElementById(t.getAttribute('aria-controls'));
      if (p) p.hidden = !on;
      if (on && focus) t.focus();
    }
  };
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => {
      const id = t.getAttribute('aria-controls');
      show(id);
      try { history.replaceState(null, '', '#' + id); } catch (e) { /* sandbox may refuse */ }
    });
    t.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      const n = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
      show(n.getAttribute('aria-controls'), true);
    });
  });
  const reveal = (el) => {
    const panel = el.closest('.panel');
    if (panel && tabs.length) show(panel.id);
    const own = el.matches('details') ? el : el.querySelector(':scope > details');
    if (own) own.open = true;
    for (let d = el.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true;
    return panel;
  };
  const openHash = () => {
    const id = decodeURIComponent(location.hash.slice(1));
    const el = id && document.getElementById(id);
    if (!el) return;
    const panel = reveal(el);
    const go = () => { if (el === panel) window.scrollTo(0, 0); else el.scrollIntoView({ block: 'start' }); };
    requestAnimationFrame(go);
    if (document.readyState !== 'complete') window.addEventListener('load', () => setTimeout(go, 0), { once: true });
  };
  openHash();
  window.addEventListener('hashchange', openHash);
  for (const btn of $$('[data-fold-all]')) {
    btn.addEventListener('click', () => {
      const folds = $$('details.fold', btn.closest('.panel'));
      const open = folds.some((f) => !f.open);
      folds.forEach((f) => { f.open = open; });
      btn.textContent = open ? 'Collapse all' : 'Expand all';
    });
  }

  // ---------- store ----------
  // serve.py: GET /__plan/state?page=… -> {answers, challenges, comments, mtime, build, poll, file}
  function localStore(first) {
    const subs = {};
    let last = first, mtime = first.mtime, timer = null;
    const snap = (c) => ({ metadata: { fromCache: false }, docs: Object.entries(last[c] || {}).map(([id, v]) => ({ id, data: () => v })) });
    const fire = () => { for (const [c, list] of Object.entries(subs)) for (const s of list) s.cb(snap(c)); };
    const fail = (e) => { for (const list of Object.values(subs)) for (const s of list) if (s.err) s.err(e); };
    async function poll() {
      try {
        const r = await fetch('/__plan/state?page=' + PAGE, { cache: 'no-store' });
        if (!r.ok) throw { code: 'unavailable' };
        const d = await r.json();
        if (d.build && BUILD && d.build !== BUILD) { location.reload(); return; }
        if (d.mtime !== mtime) { mtime = d.mtime; last = d; fire(); }
        timer = setTimeout(poll, d.poll || 2500);
      } catch (e) { fail({ code: 'server_stopped' }); timer = setTimeout(poll, 5000); }
    }
    const coll = (c) => ({
      onSnapshot(cb, err) { (subs[c] = subs[c] || []).push({ cb, err }); setTimeout(() => cb(snap(c)), 0); if (!timer) timer = setTimeout(poll, 0); return () => {}; },
    });
    async function write(path, data) {
      const r = await fetch('/__plan/' + path + '?page=' + PAGE, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
      if (!r.ok) throw { code: r.status === 404 ? 'invalid_argument' : 'unavailable' };
    }
    return { local: true, file: first.file, collection: coll, doc: (path) => ({ set: (d) => write(path, d), update: (d) => write(path, d) }) };
  }
  const dbReady = (async () => {
    try {
      const db = window.claude && window.claude.use ? await window.claude.use('db') : null;
      if (db) return db;
    } catch (e) { /* fall through to serve.py */ }
    if (!/^https?:$/.test(location.protocol)) return null;
    try {
      const r = await fetch('/__plan/state?page=' + PAGE, { cache: 'no-store' });
      const d = r.ok ? await r.json() : null;
      return d && d.answers ? localStore(d) : null;
    } catch (e) { return null; }
  })();
  const setSync = (el, s, text) => { if (el) { el.dataset.s = s; el.textContent = text; } };

  function makeWriter(db, collection, exists, onMsg, stamp) {
    const timers = {}, inflight = {}, pending = {};
    async function flush(id) {
      if (inflight[id]) { timers[id] = setTimeout(() => flush(id), 400); return; }
      const data = pending[id]; delete pending[id];
      if (!data) return;
      inflight[id] = true; onMsg(id, 'Saving…');
      try {
        const ref = db.doc(`${collection}/${id}`);
        if (exists.has(id)) await ref.update(data); else { await ref.set(data); exists.add(id); }
        onMsg(id, 'Saved');
      } catch (e) {
        onMsg(id, e && e.code === 'invalid_argument' ? "You can't save on this page." : "Didn't save. Try again in a moment.");
      } finally { inflight[id] = false; }
    }
    return (id, data, delay) => {
      pending[id] = { ...(pending[id] || {}), ...data, ...(stamp ? { source: 'page', agent: '', updatedAt: new Date().toISOString() } : {}) };
      clearTimeout(timers[id]);
      timers[id] = setTimeout(() => flush(id), delay);
      return () => inflight[id] || (!!timers[id] && !!pending[id]);
    };
  }
  function byline(el, row) {
    if (!el) return;
    el.replaceChildren();
    if (!row || !has(row.updatedAt)) return;
    const who = document.createElement('span');
    who.className = 'who';
    who.dataset.src = row.source === 'agent' ? 'agent' : 'page';
    who.textContent = row.source === 'agent' ? (has(row.agent) ? `agent · ${row.agent}` : 'agent') : 'on the page';
    const t = when(row.updatedAt);
    const ts = document.createElement('span');
    ts.textContent = t ? t.ago : '';
    ts.title = t ? t.full : '';
    el.append(who, ts);
  }
  function agentNote(host, cls, label, text, stale) {
    let box = $(cls === 'decided' ? ':scope > .decided' : `:scope > .agent-note.${cls}`, host);
    if (!has(text)) { if (box) box.remove(); return; }
    if (!box) { box = document.createElement('div'); box.className = cls === 'decided' ? 'decided' : 'agent-note ' + cls; const row = $(':scope > .row', host); host.insertBefore(box, row || null); }
    box.replaceChildren();
    const k = document.createElement('span'); k.className = 'k'; k.textContent = label + (stale ? ' · answer changed since' : '');
    const p = document.createElement('span'); p.textContent = text;
    box.append(k, p);
  }
  const countFor = (card) => { const p = card.closest('.panel'); return p ? $(`.tabs [aria-controls="${p.id}"] .count`) : null; };

  // Respond button: red until sent, green once Enter (or a click) hands the card back to Claude.
  function sendButton(host, before, onSend) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'btn send';
    b.addEventListener('click', onSend);
    host.insertBefore(b, before);
    const note = $(':scope > textarea', host);
    if (note) note.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); onSend(); }
    });
    return b;
  }
  function paintSend(b, sent) {
    if (!b) return;
    b.dataset.s = has(sent) ? 'sent' : 'unsent';
    b.textContent = has(sent) ? 'Sent to Claude' : 'Press Enter to respond';
  }

  // ---------- Q/A boxes ----------
  const qCards = $$('.q[data-q]');
  const qState = {};
  const qProgress = $('#q-progress');
  const qSync = $('#q-sync');
  const qAnswered = (id) => { const s = qState[id] || {}; return has(s.choice) || has(s.note); };
  function qApply(id) {
    const s = qState[id] || {};
    const card = $(`.q[data-q="${id}"]`);
    const note = $('textarea', card);
    if (note && document.activeElement !== note) note.value = s.note || '';
    $$('input[type="radio"]', card).forEach((r) => { r.checked = r.value === s.choice; });
    byline($('.by', card), s);
    const stale = has(s.reviewedAt) && has(s.updatedAt) && s.updatedAt > s.reviewedAt && s.source !== 'agent';
    agentNote(card, 'review', 'Agent review', s.review, stale);
    agentNote(card, 'decided', 'Applied to plan', s.applied, false);
    paintSend($(':scope > .send', card), s.sent);
    card.classList.toggle('done', qAnswered(id));
    const st = $('.state', card);
    if (st) st.textContent = qAnswered(id) ? 'Answered' : 'Open';
    const n = qCards.filter((c) => qAnswered(c.dataset.q)).length;
    if (qProgress) qProgress.textContent = `${n} of ${qCards.length} answered`;
    const badge = countFor(card);
    if (badge) badge.textContent = qCards.length - n ? String(qCards.length - n) : '';
  }
  const qDraft = loadDraft().answers || {};
  let qWrite = null;
  const qMsg = (id, text) => { const el = $(`.q[data-q="${id}"] .saved`); if (el) el.textContent = text; };
  const qLocal = () => { const d = loadDraft(); d.answers = qState; saveDraft(d); };
  for (const card of qCards) {
    const id = card.dataset.q;
    qState[id] = { ...((baked.answers || {})[id] || {}) };
    if (qDraft[id] && (qDraft[id].updatedAt || '') > (qState[id].updatedAt || '')) Object.assign(qState[id], { choice: qDraft[id].choice, note: qDraft[id].note });
    sendButton(card, $(':scope > .row', card), () => {
      const sent = new Date().toISOString();
      Object.assign(qState[id], { sent, source: 'page', agent: '', updatedAt: sent });
      qApply(id); qLocal();
      if (qWrite) qWrite(id, { sent }, 0); else qMsg(id, 'Kept in this browser only.');
    });
    qApply(id);
    $$('input[type="radio"]', card).forEach((r) => r.addEventListener('change', () => {
      Object.assign(qState[id], { choice: r.value, sent: '', source: 'page', agent: '', updatedAt: new Date().toISOString() });
      qApply(id); qLocal();
      if (qWrite) qWrite(id, { choice: r.value, sent: '' }, 0); else qMsg(id, 'Kept in this browser only.');
    }));
    const note = $('textarea', card);
    if (note) note.addEventListener('input', () => {
      Object.assign(qState[id], { note: note.value, sent: '', source: 'page', agent: '', updatedAt: new Date().toISOString() });
      qApply(id); qLocal();
      if (qWrite) qWrite(id, { note: note.value, sent: '' }, 900); else qMsg(id, 'Kept in this browser only.');
    });
  }
  function answersText() {
    return qCards.map((card) => {
      const id = card.dataset.q;
      const s = qState[id] || {};
      const title = ($('.q-title', card) || {}).textContent || '';
      const r = s.choice && $(`input[value="${CSS.escape(s.choice)}"]`, card);
      const label = r ? ($('.opt-label', r.closest('.opt')) || {}).textContent : '';
      const parts = [label, (s.note || '').trim()].filter(Boolean);
      return `${id.toUpperCase()} ${title.trim()}\n  ${parts.length ? parts.join(' — ') : '(open)'}`;
    }).join('\n');
  }
  const qCopy = $('#q-copy');
  if (qCopy) qCopy.addEventListener('click', () => copyText(answersText(), $('#q-copy-msg'), 'Copied. Paste it into chat.', $('#q-copy-text')));

  // ---------- challenge cards ----------
  const STATUS = { open: 'Open', discussing: 'Discussing', accepted: 'Accepted', changed: 'Plan changed', rejected: 'Rejected' };
  const cCards = $$('.challenge[data-c]');
  const cState = {};
  const cSync = $('#c-sync');
  function cApply(id) {
    const s = cState[id] || {};
    const card = $(`.challenge[data-c="${id}"]`);
    const status = STATUS[s.status] ? s.status : 'open';
    card.dataset.status = status;
    const pill = $('.pill', card); if (pill) { pill.dataset.s = status; pill.textContent = STATUS[status]; }
    const sel = $('select', card); if (sel && document.activeElement !== sel) sel.value = status;
    const note = $('textarea', card); if (note && document.activeElement !== note) note.value = s.note || '';
    byline($('.by', card), s);
    paintSend($('.resp > .send', card), s.sent);
    agentNote($('.resp', card) || card, 'decided', 'Resolution', s.resolution, false);
    const open = cCards.filter((c) => ['open', 'discussing'].includes((cState[c.dataset.c] || {}).status || 'open')).length;
    const badge = countFor(card);
    if (badge && !qCards.some((q) => countFor(q) === badge)) badge.textContent = open ? String(open) : '';
  }
  const cDraft = loadDraft().challenges || {};
  let cWrite = null;
  const cMsg = (id, text) => { const el = $(`.challenge[data-c="${id}"] .saved`); if (el) el.textContent = text; };
  const cLocal = () => { const d = loadDraft(); d.challenges = cState; saveDraft(d); };
  for (const card of cCards) {
    const id = card.dataset.c;
    cState[id] = { status: 'open', ...((baked.challenges || {})[id] || {}) };
    if (cDraft[id] && (cDraft[id].updatedAt || '') > (cState[id].updatedAt || '')) Object.assign(cState[id], { status: cDraft[id].status, note: cDraft[id].note });
    const resp = $('.resp', card);
    if (resp) sendButton(resp, $(':scope > .row', resp), () => {
      const sent = new Date().toISOString();
      Object.assign(cState[id], { sent, source: 'page', agent: '', updatedAt: sent });
      cApply(id); cLocal();
      if (cWrite) cWrite(id, { sent }, 0); else cMsg(id, 'Kept in this browser only.');
    });
    cApply(id);
    const sel = $('select', card);
    if (sel) sel.addEventListener('change', () => {
      Object.assign(cState[id], { status: sel.value, sent: '', source: 'page', agent: '', updatedAt: new Date().toISOString() });
      cApply(id); cLocal();
      if (cWrite) cWrite(id, { status: sel.value, sent: '' }, 0); else cMsg(id, 'Kept in this browser only.');
    });
    const note = $('textarea', card);
    if (note) note.addEventListener('input', () => {
      Object.assign(cState[id], { note: note.value, sent: '', source: 'page', agent: '', updatedAt: new Date().toISOString() });
      cApply(id); cLocal();
      if (cWrite) cWrite(id, { note: note.value, sent: '' }, 900); else cMsg(id, 'Kept in this browser only.');
    });
  }

  // ---------- chart viewer + test flow ----------
  // Enlarge moves a chart's svg into a full-page canvas (drag pans, wheel zooms) and back on close.
  // A .testflow chart (render.py testflow) also gets coverage marks, a side panel per step, and
  // a path toggle on each test that ends at the selected stop node. A .flownotes chart (a flow
  // fence with ### node notes) gets the same side panel, with no tests; its notes show nowhere else.
  let pv = null, view = null, pvMoved = false;
  const KIND = { start: 'Entry', action: 'Action', decision: 'Decision', call: 'Service call', stop: 'Return', state: 'State', store: 'Store' };
  const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  const tfs = new WeakMap();

  function shapeBox(g) {
    const s = $('.nd-shape', g);
    if (s && s.tagName === 'rect') { const a = (k) => +s.getAttribute(k); return { x: a('x'), y: a('y'), w: a('width'), h: a('height') }; }
    const p = s && (s.getAttribute('points') || '').trim().split(/[\s,]+/).map(Number);
    if (p && p.length > 3) {
      const xs = p.filter((_, i) => i % 2 === 0), ys = p.filter((_, i) => i % 2 === 1);
      return { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) };
    }
    try { const b = g.getBBox(); return b.width ? { x: b.x, y: b.y, w: b.width, h: b.height } : null; } catch (e) { return null; }
  }
  function badge(g, text, unc) {
    const b = shapeBox(g);
    if (!b) return;
    const NS = 'http://www.w3.org/2000/svg';
    const w = text.length * 6.4 + 16;
    const t = document.createElementNS(NS, 'g'); t.setAttribute('class', 'tf-badge' + (unc ? ' unc' : ''));
    const r = document.createElementNS(NS, 'rect');
    Object.entries({ x: b.x + b.w - w + 8, y: b.y - 11, width: w, height: 20, rx: 10 }).forEach(([k, v]) => r.setAttribute(k, v));
    const tx = document.createElementNS(NS, 'text');
    Object.entries({ x: b.x + b.w - w / 2 + 8, y: b.y + 3, 'text-anchor': 'middle' }).forEach(([k, v]) => tx.setAttribute(k, v));
    tx.textContent = text;
    t.append(r, tx); g.append(t);
  }
  for (const host of $$('.testflow')) {
    let d;
    try { d = JSON.parse($('.tf-data', host).textContent); } catch (e) { continue; }
    const svg = $('svg', host);
    if (!svg) continue;
    const through = {}, ends = {}, covered = new Set();
    for (const t of d.tests) {
      (ends[t.end] = ends[t.end] || []).push(t);
      t.path.forEach((id, i) => { through[id] = (through[id] || 0) + 1; if (i) covered.add(t.path[i - 1] + '>' + id); });
    }
    for (const g of $$('[data-node]', svg)) {
      const id = g.dataset.node, n = d.nodes[id];
      if (!n) continue;
      if (!through[id]) { g.classList.add('tf-unc'); badge(g, 'Uncovered', true); } else if (n.shape === 'stop') badge(g, plural(ends[id].length, 'test'), false);
    }
    for (const p of $$('[data-edge]', svg)) if (d.edges.includes(p.dataset.edge) && !covered.has(p.dataset.edge)) p.classList.add('tf-unc');
    tfs.set(host, { ...d, host, through, ends });
  }
  for (const host of $$('.flownotes')) {
    let d;
    try { d = JSON.parse($('.fn-data', host).textContent); } catch (e) { continue; }
    for (const svg of $$('svg', host)) {
      for (const id of d.notes) {
        const g = $(`[data-node="${CSS.escape(id)}"]`, svg), b = g && shapeBox(g);
        if (!b) continue;
        g.classList.add('fn-has');
        let cx = b.x + b.w - 4, cy = b.y + 4;   // a box's top-right corner; a diamond or hexagon's upper-right edge
        const p = ($('.nd-shape', g).getAttribute('points') || '').trim().split(/[\s,]+/).map(Number);
        if (p.length > 5) {
          const xy = p.flatMap((v, i) => (i % 2 ? [] : [[v, p[i + 1]]]));
          const top = xy.reduce((m, q) => (q[1] < m[1] ? q : m)), right = xy.reduce((m, q) => (q[0] > m[0] ? q : m));
          cx = (top[0] + right[0]) / 2; cy = (top[1] + right[1]) / 2;
        }
        const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        Object.entries({ cx, cy, r: 6, class: 'fn-dot' }).forEach(([k, v]) => c.setAttribute(k, v));
        g.append(c);
      }
    }
    tfs.set(host, { ...d, host, plain: true, tests: [], edges: [], through: {}, ends: {} });
  }

  function viewer() {
    if (pv) return pv;
    pv = mk('div', 'pv'); pv.id = 'pv'; pv.hidden = true;
    pv.setAttribute('role', 'dialog'); pv.setAttribute('aria-modal', 'true'); pv.setAttribute('aria-label', 'Chart viewer');
    const X = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>';
    pv.innerHTML = `<header class="pv-top"><div class="pv-title"><span class="pv-eyebrow"></span><h2 class="pv-name"></h2></div>
      <span class="pv-stat"></span><span class="pv-grow"></span>
      <div class="pv-zoom" role="group" aria-label="Zoom"><button type="button" data-z="out" aria-label="Zoom out">−</button>
      <output class="pv-pct" aria-live="polite"></output><button type="button" data-z="in" aria-label="Zoom in">+</button>
      <button type="button" data-z="fit" class="pv-fit">Fit</button></div>
      <button type="button" class="pv-x pv-close" aria-label="Close viewer (Esc)">${X}</button></header>
      <div class="pv-body"><div class="pv-canvas"><div class="pv-world"></div>
      <div class="pv-pill" hidden><span class="pv-dot" aria-hidden="true"></span><span class="k">Path</span><b class="pv-pname"></b>
      <span class="pv-psteps"></span><button type="button" class="pv-x pv-pclear" aria-label="Clear highlighted path">${X}</button></div>
      <p class="pv-hint"></p></div>
      <div class="pv-grip" role="separator" aria-orientation="vertical" aria-label="Resize step details" tabindex="0" hidden></div>
      <aside class="pv-panel" aria-label="Step details" hidden></aside></div>`;
    document.body.append(pv);
    const canvas = $('.pv-canvas', pv);
    const grip = $('.pv-grip', pv), WKEY = 'plan-pilot:pv-panel-w';
    const panelW = (w) => {   // keep 240px of chart beside the panel; remembered per browser
      w = Math.round(Math.max(320, Math.min(Math.max(320, pv.clientWidth - 240), w)));
      pv.style.setProperty('--pv-panel-w', w + 'px'); grip.setAttribute('aria-valuenow', String(w));
      try { localStorage.setItem(WKEY, String(w)); } catch (e) { /* storage blocked */ }
      return w;
    };
    try { const w = +localStorage.getItem(WKEY); if (w) pv.style.setProperty('--pv-panel-w', w + 'px'); } catch (e) { /* storage blocked */ }
    grip.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      const right = pv.getBoundingClientRect().right;
      grip.classList.add('dragging');
      const move = (ev) => panelW(right - ev.clientX);
      const up = () => { grip.classList.remove('dragging'); removeEventListener('pointermove', move); removeEventListener('pointerup', up); };
      addEventListener('pointermove', move); addEventListener('pointerup', up);
    });
    grip.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      e.preventDefault();
      panelW($('.pv-panel', pv).offsetWidth + (e.key === 'ArrowLeft' ? 40 : -40));
    });
    $('.pv-close', pv).addEventListener('click', closeViewer);
    $('.pv-pclear', pv).addEventListener('click', () => setPath(null));
    $$('[data-z]', pv).forEach((b) => b.addEventListener('click', () => {
      if (b.dataset.z === 'fit') return fit();
      zoomAt(b.dataset.z === 'in' ? 1.2 : 1 / 1.2, canvas.clientWidth / 2, canvas.clientHeight / 2);
    }));
    canvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      const r = canvas.getBoundingClientRect();
      zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top);
    }, { passive: false });
    canvas.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 || e.target.closest('.pv-pill, button')) return;
      pvMoved = false;
      const d = { x: e.clientX, y: e.clientY, px: view.px, py: view.py };
      canvas.classList.add('dragging');
      const move = (ev) => {
        const dx = ev.clientX - d.x, dy = ev.clientY - d.y;
        if (!pvMoved && Math.abs(dx) + Math.abs(dy) < 4) return;
        pvMoved = true; view.px = d.px + dx; view.py = d.py + dy; paint();
      };
      const up = () => { canvas.classList.remove('dragging'); removeEventListener('pointermove', move); removeEventListener('pointerup', up); };
      addEventListener('pointermove', move); addEventListener('pointerup', up);
    });
    canvas.addEventListener('click', (e) => {
      if (pvMoved || !view || !view.tf || e.target.closest('.pv-pill')) return;
      const g = e.target.closest('[data-node]');
      select(g && view.tf.nodes[g.dataset.node] ? g.dataset.node : null);
    });
    canvas.addEventListener('keydown', (e) => {
      const g = e.target.closest && e.target.closest('[data-node]');
      if (g && view && view.tf && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); select(g.dataset.node); }
    });
    document.addEventListener('keydown', (e) => {   // capture: runs before the comment layer clears its popover
      if (e.key === 'Escape' && view && !pop && !drawer) closeViewer();
    }, true);
    return pv;
  }
  const clampZ = (z) => Math.max(0.1, Math.min(3, z));
  function paint() {
    $('.pv-world', pv).style.transform = `translate(${view.px}px, ${view.py}px) scale(${view.z})`;
    const c = $('.pv-canvas', pv);
    c.style.backgroundSize = `${Math.max(6, 24 * view.z)}px ${Math.max(6, 24 * view.z)}px`;
    c.style.backgroundPosition = `${view.px}px ${view.py}px`;
    $('.pv-pct', pv).textContent = Math.round(view.z * 100) + '%';
  }
  function zoomAt(f, mx, my) {
    const z = clampZ(view.z * f), r = z / view.z;
    Object.assign(view, { z, px: mx - (mx - view.px) * r, py: my - (my - view.py) * r });
    paint();
  }
  function fit() {
    const c = $('.pv-canvas', pv), pill = view.tf && !view.tf.plain;
    const z = clampZ(Math.min((c.clientWidth - 64) / view.w, (c.clientHeight - (pill ? 112 : 64)) / view.h));   // a test flow leaves room for the path pill
    Object.assign(view, { z, px: (c.clientWidth - view.w * z) / 2, py: Math.max(pill ? 72 : 24, (c.clientHeight - view.h * z) / 2) });
    paint();
  }
  function openViewer(fig, opener) {
    const svg = $('svg', fig);
    if (!svg) return;
    if (view) closeViewer();
    viewer();
    const vb = svg.viewBox && svg.viewBox.baseVal;
    const w = (vb && vb.width) || svg.getBoundingClientRect().width, h = (vb && vb.height) || svg.getBoundingClientRect().height;
    const home = document.createComment('pv'); svg.before(home);
    const tf = tfs.get(fig.closest('.testflow, .flownotes')) || null;
    view = { svg, home, opener, style: svg.getAttribute('style'), w, h, tf, z: 1, px: 0, py: 0, sel: null, path: null, cell: [], testCode: null };
    svg.setAttribute('style', `width:${w}px;height:${h}px;max-width:none;min-width:0;display:block`);
    const world = $('.pv-world', pv);
    world.style.width = w + 'px'; world.style.height = h + 'px';
    world.append(svg);
    const title = $('title', svg);
    $('.pv-eyebrow', pv).textContent = tf ? (tf.plain ? 'Flow' : 'Test flow') : 'Chart';
    $('.pv-name', pv).textContent = (title && title.textContent) || (tf ? tf.flow : 'Chart');
    const stat = tf && (tf.plain ? plural(tf.notes.length, 'step note') : ($('.tf-stat', tf.host) || {}).textContent);
    $('.pv-stat', pv).textContent = stat || '';
    $('.pv-stat', pv).hidden = !stat;
    $('.pv-hint', pv).textContent = !tf ? 'Drag to pan · scroll to zoom · click a node to comment'
      : tf.plain ? 'Drag to pan · scroll to zoom · click a step for details · a dot marks a step with notes'
        : 'Drag to pan · scroll to zoom · click a step for details · dashed amber = no test reaches it';
    pv.classList.toggle('pv-tf', !!tf);
    if (tf) $$('[data-node]', svg).forEach((g) => { if (tf.nodes[g.dataset.node]) { g.setAttribute('tabindex', '0'); g.setAttribute('role', 'button'); } });
    pv.hidden = false;
    document.documentElement.classList.add('pv-open');
    requestAnimationFrame(fit);
    $('.pv-close', pv).focus();
  }
  function closeViewer() {
    if (!view) return;
    select(null); setPath(null);
    const { svg, home, style, opener } = view;
    $$('[data-node][tabindex]', svg).forEach((g) => { g.removeAttribute('tabindex'); g.removeAttribute('role'); });
    if (style == null) svg.removeAttribute('style'); else svg.setAttribute('style', style);
    home.replaceWith(svg);
    view = null;
    pv.hidden = true;
    document.documentElement.classList.remove('pv-open');
    if (opener) opener.focus();
  }
  const nodeEl = (id) => $(`[data-node="${CSS.escape(id)}"]`, view.svg);
  function returnTestCode() {
    if (view && view.testCode) { view.testCode.home.replaceWith(view.testCode.el); view.testCode = null; }
  }
  function putCellBack() {
    returnTestCode();
    if (view) { view.cell.forEach((c) => c.home.replaceWith(c.el)); view.cell = []; }
  }
  function borrow(el, cls) {   // move a step note into the panel; putCellBack returns it to the page
    const home = document.createComment('cell'); el.before(home);
    view.cell.push({ el, home });
    const sec = mk('section', 'pv-sec pv-notes ' + cls); sec.append(el);
    return sec;
  }
  function select(id) {
    if (!view || !view.tf) return;
    view.sel = id;
    $$('.tf-sel', view.svg).forEach((x) => x.classList.remove('tf-sel'));
    putCellBack();
    const panel = $('.pv-panel', pv);
    $('.pv-grip', pv).hidden = !id;
    if (!id) { panel.hidden = true; panel.replaceChildren(); return; }
    const g = nodeEl(id);
    if (g) g.classList.add('tf-sel');
    renderPanel(id);
    panel.hidden = false; panel.scrollTop = 0;
  }
  function testCard(t) {
    // The button toggles the path; the test's own code (a fence tagged with its id in a step
    // note) opens below it, outside the button so it can be selected and commented on.
    const card = mk('div', 'pv-test'); card.dataset.test = t.id;
    card.code = $(`.code-block[data-test="${CSS.escape(t.id)}"]`, view.tf.host) || $(`.code-block[data-test="${CSS.escape(t.id)}"]`, pv);
    const b = mk('button', 'pv-test-btn'); b.type = 'button';
    const top = mk('span', 'pv-test-top');
    top.append(mk('b', 'pv-test-id', t.id));
    const [first, ...rest] = t.fields;
    if (first) { const s = mk('span', 'pv-test-name'); s.innerHTML = first[1]; top.append(s); }   // render.py's inline markdown
    b.append(top);
    if (rest.length) {
      const grid = mk('span', 'pv-test-grid');
      for (const [k, v] of rest) { const s = mk('span'); s.innerHTML = v; grid.append(mk('span', 'k', k), s); }
      b.append(grid);
    }
    b.append(mk('span', 'pv-cta'));
    b.addEventListener('click', () => setPath(view.path === t.id ? null : t.id));
    card.append(b);
    if (card.code) { const wrap = mk('div', 'pv-test-code'); wrap.hidden = true; card.append(wrap); }
    return card;
  }
  function paintCards() {
    returnTestCode();
    for (const card of $$('.pv-test', pv)) {
      const on = view.path === card.dataset.test;
      const t = view.tf.tests.find((x) => x.id === card.dataset.test);
      card.classList.toggle('on', on); $('.pv-test-btn', card).setAttribute('aria-pressed', String(on));
      $('.pv-cta', card).textContent = `${on ? 'Showing path' : card.code ? 'Show path and code' : 'Show path'} · ${plural(t.path.length, 'step')}`;
      const wrap = $('.pv-test-code', card);
      if (!wrap) continue;
      wrap.hidden = !on;
      if (on) {
        const home = document.createComment('test-code'); card.code.before(home);
        view.testCode = { el: card.code, home };
        wrap.append(card.code);
      }
    }
  }
  function renderPanel(id) {
    const tf = view.tf, n = tf.nodes[id], panel = $('.pv-panel', pv);
    panel.replaceChildren();
    const head = mk('div', 'pv-head');
    const row = mk('div', 'pv-row');
    const x = mk('button', 'pv-x'); x.type = 'button'; x.setAttribute('aria-label', 'Close step details');
    x.innerHTML = $('.pv-close', pv).innerHTML;
    x.addEventListener('click', () => select(null));
    row.append(mk('span', 'pv-kind', KIND[n.shape] || n.shape), mk('span', 'pv-muted', `Step ${tf.order.indexOf(id) + 1} of ${tf.order.length}`), mk('span', 'pv-grow'), x);
    head.append(row, mk('h2', 'pv-h', n.name));
    if (n.sub.length) head.append(mk('p', 'pv-sub', n.sub.join(' · ')));
    const thru = tf.through[id] || 0;
    if (tf.plain) {
      if (!tf.notes.includes(id)) head.append(mk('p', 'pv-sub', 'No notes on this step.'));
    } else if (!thru) {
      const gap = mk('div', 'pv-gap');
      gap.append(mk('b', null, 'Uncovered'), mk('span', null, 'No test in this flow reaches this step.'));
      head.append(gap);
    } else if (n.shape !== 'stop') head.append(mk('p', 'pv-sub', `${plural(thru, 'test')} pass through here. Click a stop node to pick one.`));
    panel.append(head);
    const cell = $(`.tf-cell[data-cell="${CSS.escape(id)}"]`, tf.host);
    const before = cell && $(':scope > .tf-before', cell), after = cell && $(':scope > .tf-after', cell);
    if (before && before.childElementCount) panel.append(borrow(before, 'pv-before'));
    const ending = tf.ends[id] || [];
    if (ending.length) {
      const sec = mk('section', 'pv-sec');
      sec.append(mk('h3', null, `Tests ending here · ${ending.length}`));
      ending.forEach((t) => sec.append(testCard(t)));
      panel.append(sec);
      paintCards();
    }
    if (after && after.childElementCount) panel.append(borrow(after, 'pv-after'));
    const foot = mk('div', 'pv-foot');
    const cb = mk('button', 'pv-comment', 'Comment on this step'); cb.type = 'button';
    cb.addEventListener('click', () => {
      const g = nodeEl(id), r = cb.getBoundingClientRect();
      if (g && g.dataset.md) openPop({ el: g, md: g.dataset.md, node: id }, '', Math.max(8, r.right - 360), Math.max(8, r.top - 190));
    });
    foot.append(cb);
    panel.append(foot);
  }
  function setPath(id) {
    if (!view || !view.tf) return;
    view.path = id;
    $$('.tf-on', view.svg).forEach((x) => x.classList.remove('tf-on'));
    view.svg.classList.toggle('tf-pathing', !!id);
    const pill = $('.pv-pill', pv);
    pill.hidden = !id;
    if (id) {
      const t = view.tf.tests.find((x) => x.id === id);
      t.path.forEach((n, i) => {
        const g = nodeEl(n); if (g) g.classList.add('tf-on');
        const e = i && $(`[data-edge="${CSS.escape(t.path[i - 1] + '>' + n)}"]`, view.svg); if (e) e.classList.add('tf-on');
      });
      const name = t.fields[0] ? t.fields[0][1].replace(/<[^>]+>/g, '') : '';
      $('.pv-pname', pv).textContent = `${t.id}${name ? ' ' + name : ''}`;
      $('.pv-psteps', pv).textContent = `${plural(t.path.length, 'step')} → ${view.tf.nodes[t.end].name}`;
    }
    paintCards();
  }
  for (const fig of $$('.fig')) {
    if (!$('svg', fig)) continue;
    const b = mk('button', 'btn fig-zoom', 'Enlarge'); b.type = 'button';
    b.setAttribute('aria-label', 'Enlarge chart');
    b.addEventListener('click', () => openViewer(fig, b));
    const fn = fig.closest('.flownotes'), notes = fn && tfs.get(fn);
    if (notes) b.textContent = `Enlarge · ${plural(notes.notes.length, 'step note')}`;
    fig.prepend(b);
  }

  // ---------- table relations ----------
  // render.py stamps data-key (a `#` column) and data-links (a `>` column, JSON) on table rows. Clicking one lights the
  // rows it links to and the rows linking to it, within its tab; clicking it again or Esc clears. A drag that selects
  // text is left to the comment layer.
  const REL = 'tr[data-key], tr[data-links]';
  const linksOf = (r) => { try { return JSON.parse(r.dataset.links || '[]'); } catch (e) { return []; } };
  const relClear = (scope) => $$('.rel-sel, .rel-lit, .rel-dim', scope).forEach((r) => r.classList.remove('rel-sel', 'rel-lit', 'rel-dim'));
  document.addEventListener('click', (e) => {
    const row = e.target.closest && e.target.closest(REL);
    if (!row || e.target.closest('a, button') || !getSelection().isCollapsed) return;
    const scope = row.closest('.panel') || document;
    const was = row.classList.contains('rel-sel');
    relClear(scope);
    if (was) return;
    const out = new Set(linksOf(row)), key = row.dataset.key;
    row.classList.add('rel-sel');
    for (const r of $$(REL, scope)) {
      if (r !== row) r.classList.add(out.has(r.dataset.key) || (key && linksOf(r).includes(key)) ? 'rel-lit' : 'rel-dim');
    }
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') relClear(document); });

  // ---------- comments ----------
  // Row: {md: "42-47", node?, quote, text, status: "open"|"resolved", createdAt, reply?, agent?}
  const comments = { ...(baked.comments || {}) };
  for (const [id, c] of Object.entries(loadDraft().comments || {})) if (!comments[id]) comments[id] = c;
  let cmWrite = null;
  const page = $('.page');
  const ref = (c) => `${MD}:${c.md}${has(c.node) ? ` (node ${c.node})` : ''}`;
  const asText = (c) => `${ref(c)}\n${has(c.quote) ? c.quote.trim().split('\n').map((l) => '> ' + l).join('\n') + '\n' : ''}${(c.text || '').trim()}`;
  const blockFor = (c) => (has(c.node) ? $(`[data-node="${CSS.escape(c.node)}"]`) : null) || $(`[data-md="${CSS.escape(c.md)}"]`);
  const fab = document.createElement('button');
  fab.type = 'button'; fab.className = 'btn c-fab'; fab.innerHTML = 'Comments<span class="count"></span>';
  document.body.append(fab);
  let drawer = null;
  const openList = () => Object.entries(comments).filter(([, c]) => c.status !== 'resolved');
  function paintComments() {
    $$('.c-pin').forEach((p) => p.remove());
    $$('.has-comment').forEach((el) => el.classList.remove('has-comment'));
    const per = new Map();
    for (const [id, c] of openList()) {
      const el = blockFor(c);
      if (!el) continue;
      if (!per.has(el)) per.set(el, []);
      per.get(el).push(id);
    }
    for (const [el, ids] of per) {
      el.classList.add('has-comment');
      if (el.closest('svg')) continue;
      const pin = document.createElement('button');
      pin.type = 'button'; pin.className = 'c-pin'; pin.textContent = String(ids.length);
      pin.title = ids.length + ' open comment' + (ids.length > 1 ? 's' : '');
      pin.addEventListener('click', (e) => { e.stopPropagation(); showDrawer(ids[0]); });
      el.append(pin);
    }
    $('.count', fab).textContent = openList().length ? String(openList().length) : '';
    if (drawer) renderDrawer();
  }
  function commentItem(id, c) {
    const box = document.createElement('div');
    box.className = 'c-item'; box.dataset.status = c.status || 'open'; box.dataset.id = id;
    const r = document.createElement('a'); r.className = 'c-ref'; r.href = '#'; r.textContent = ref(c);
    r.addEventListener('click', (e) => { e.preventDefault(); const el = blockFor(c); if (el) { reveal(el); el.scrollIntoView({ block: 'center' }); el.classList.add('flash'); setTimeout(() => el.classList.remove('flash'), 1300); } });
    box.append(r);
    if (has(c.quote)) { const q = document.createElement('blockquote'); q.textContent = c.quote; box.append(q); }
    const t = document.createElement('div'); t.textContent = c.text || ''; box.append(t);
    if (has(c.reply)) {
      const rp = document.createElement('div'); rp.className = 'c-reply';
      const k = document.createElement('span'); k.className = 'k'; k.textContent = 'Reply' + (has(c.agent) ? ' · ' + c.agent : '');
      const p = document.createElement('span'); p.textContent = c.reply;
      rp.append(k, p); box.append(rp);
    }
    const row = document.createElement('div'); row.className = 'row';
    const msg = document.createElement('span'); msg.className = 'saved';
    const cp = document.createElement('button'); cp.type = 'button'; cp.className = 'btn'; cp.textContent = 'Copy';
    cp.addEventListener('click', () => copyText(asText(c), msg, 'Copied.'));
    const st = document.createElement('button'); st.type = 'button'; st.className = 'btn';
    st.textContent = c.status === 'resolved' ? 'Reopen' : 'Resolve';
    st.addEventListener('click', () => { saveComment(id, { status: c.status === 'resolved' ? 'open' : 'resolved' }); });
    row.append(msg, cp, st); box.append(row);
    return box;
  }
  function renderDrawer(focusId) {
    drawer.replaceChildren();
    const head = document.createElement('header');
    const h = document.createElement('h2'); h.textContent = 'Comments';
    const tools = document.createElement('div'); tools.className = 'row';
    const msg = document.createElement('span'); msg.className = 'saved';
    const all = document.createElement('button'); all.type = 'button'; all.className = 'btn'; all.textContent = 'Copy all open';
    all.addEventListener('click', () => copyText(openList().map(([, c]) => asText(c)).join('\n\n'), msg, 'Copied. Paste it into chat.'));
    const x = document.createElement('button'); x.type = 'button'; x.className = 'btn'; x.textContent = 'Close';
    x.addEventListener('click', () => { drawer.remove(); drawer = null; });
    tools.append(msg, all, x); head.append(h, tools); drawer.append(head);
    const sync = document.createElement('p'); sync.className = 'sync muted';
    sync.textContent = cmWrite ? `Saved to ${MD.replace(/\.md$/, '')}.state.json; agents reply there.` : 'Not served: comments stay in this browser. Copy them into chat.';
    drawer.append(sync);
    const list = Object.entries(comments).sort(([, a], [, b]) => (a.status === 'resolved') - (b.status === 'resolved') || String(a.createdAt).localeCompare(String(b.createdAt)));
    if (!list.length) { const p = document.createElement('p'); p.className = 'muted'; p.textContent = 'No comments yet. Select text in any block, or click a chart node.'; drawer.append(p); }
    for (const [id, c] of list) {
      const item = commentItem(id, c);
      drawer.append(item);
      if (id === focusId) { item.classList.add('flash'); setTimeout(() => item.scrollIntoView({ block: 'nearest' }), 0); }
    }
  }
  function showDrawer(focusId) {
    if (!drawer) { drawer = document.createElement('aside'); drawer.className = 'c-drawer'; document.body.append(drawer); }
    renderDrawer(focusId);
  }
  fab.addEventListener('click', () => (drawer ? (drawer.remove(), drawer = null) : showDrawer()));
  const cmLocal = () => { const d = loadDraft(); d.comments = comments; saveDraft(d); };
  function saveComment(id, data) {
    comments[id] = { ...(comments[id] || {}), ...data };
    cmLocal(); paintComments();
    if (cmWrite) cmWrite(id, data, 0);
  }

  // selection / node click -> "Comment" button -> popover
  let addBtn = null, pop = null;
  const clearUI = () => { if (addBtn) addBtn.remove(); addBtn = null; };
  const closePop = () => { if (pop) pop.remove(); pop = null; };
  const anchorOf = (node) => {
    const el = node && (node.nodeType === 1 ? node : node.parentElement);
    if (!el || !(page.contains(el) || (pv && pv.contains(el))) || el.closest('.q, .challenge, textarea, .c-pin, .tabs')) return null;
    const n = el.closest('[data-node]');
    if (n && n.dataset.md) return { el: n, md: n.dataset.md, node: n.dataset.node };
    const b = el.closest('[data-md]');
    return b ? { el: b, md: b.dataset.md } : null;
  };
  const placeAt = (box, x, y) => { box.style.left = Math.max(8, Math.min(x + scrollX, scrollX + innerWidth - box.offsetWidth - 8)) + 'px'; box.style.top = (y + scrollY + 8) + 'px'; };
  function openPop(a, quote, x, y) {
    closePop(); clearUI();
    pop = document.createElement('div'); pop.className = 'c-pop';
    const r = document.createElement('div'); r.className = 'c-ref'; r.textContent = ref({ md: a.md, node: a.node });
    pop.append(r);
    if (has(quote)) { const q = document.createElement('blockquote'); q.textContent = quote; pop.append(q); }
    const ta = document.createElement('textarea'); ta.placeholder = 'Comment for Claude'; ta.setAttribute('aria-label', 'Comment');
    const row = document.createElement('div'); row.className = 'row';
    const cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'btn'; cancel.textContent = 'Cancel';
    const save = document.createElement('button'); save.type = 'button'; save.className = 'btn'; save.textContent = 'Save comment';
    cancel.addEventListener('click', closePop);
    save.addEventListener('click', () => {
      if (!has(ta.value)) { ta.focus(); return; }
      const id = 'cm-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
      const row = { md: a.md, quote: quote || '', text: ta.value.trim(), status: 'open', createdAt: new Date().toISOString() };
      if (a.node) row.node = a.node;
      saveComment(id, row);
      closePop();
      showDrawer(id);
    });
    row.append(cancel, save);
    pop.append(ta, row);
    document.body.append(pop);
    placeAt(pop, x, y);
    ta.focus();
  }
  document.addEventListener('mouseup', (e) => {
    if ((pop && pop.contains(e.target)) || (addBtn && addBtn.contains(e.target)) || (drawer && drawer.contains(e.target))) return;
    // In the viewer a drag pans, and on a test flow a node click selects; the panel's button comments instead.
    if (pv && e.target.closest && e.target.closest('.pv-canvas') && (pvMoved || (view && view.tf))) return;
    setTimeout(() => {
      clearUI();
      const sel = getSelection();
      const text = sel && !sel.isCollapsed ? sel.toString().trim() : '';
      let a = null, x = e.clientX, y = e.clientY;
      if (text) {
        a = anchorOf(sel.anchorNode);
        const b = anchorOf(sel.focusNode);
        if (a && b && a.el !== b.el) {             // selection spans blocks: widen to the range
          const [s1, e1] = a.md.split('-').map(Number), [s2, e2] = b.md.split('-').map(Number);
          a = { el: a.el, md: `${Math.min(s1, s2)}-${Math.max(e1, e2)}` };
        }
        const rect = sel.getRangeAt(0).getBoundingClientRect();
        x = rect.left; y = rect.bottom;
      } else {
        const n = e.target.closest && e.target.closest('svg [data-node]');
        if (n && n.dataset.md) a = { el: n, md: n.dataset.md, node: n.dataset.node };
      }
      if (!a) return;
      addBtn = document.createElement('button');
      addBtn.type = 'button'; addBtn.className = 'c-add'; addBtn.textContent = 'Comment';
      const quote = text;
      addBtn.addEventListener('mousedown', (ev) => ev.preventDefault());
      addBtn.addEventListener('click', () => openPop(a, quote, x, y));
      document.body.append(addBtn);
      placeAt(addBtn, x, y);
    }, 0);
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { closePop(); clearUI(); } });
  paintComments();

  // ---------- connect ----------
  (async () => {
    const db = await dbReady;
    if (!db) {
      setSync(qSync, 'warn', 'Answers stay in this browser. Use "Copy answers as text" and paste them into chat.');
      setSync(cSync, 'warn', 'Replies stay in this browser.');
      return;
    }
    const syncs = [qSync, cSync].filter(Boolean);
    const stale = setTimeout(() => syncs.forEach((el) => setSync(el, 'warn', "Can't reach saved data yet. Edits save once it connects.")), 10000);
    const live = (el, text) => { clearTimeout(stale); setSync(el, 'live', text); };
    const fail = (el) => (e) => {
      clearTimeout(stale);
      setSync(el, 'warn', e && e.code === 'server_stopped' ? 'serve.py stopped. Edits stay in this browser until it runs again.' : `Saved data stopped (${e && e.code}). Reload to reconnect.`);
    };
    const follow = (coll, cards, state, apply, msg, el, text, assign) => {
      const exists = new Set();
      const busy = {};
      const w = makeWriter(db, coll, exists, msg, true);
      db.collection(coll).onSnapshot((snap) => {
        if (!snap.metadata.fromCache && el) live(el, text);
        for (const d of snap.docs) {
          exists.add(d.id);
          if (!state[d.id] || (busy[d.id] && busy[d.id]())) continue;
          state[d.id] = assign(state[d.id], d.data() || {});
          apply(d.id);
        }
      }, fail(el));
      return (id, data, delay) => { busy[id] = w(id, data, delay); };
    };
    if (qCards.length) qWrite = follow('answers', qCards, qState, (id) => { qApply(id); qLocal(); }, qMsg, qSync,
      db.local ? `Answers save as you type to ${db.file}. Agent edits to that file show up here.` : 'Answers save as you type.',
      (s, v) => ({ ...s, ...v, choice: v.choice || '', note: v.note || '', sent: v.sent || '' }));
    if (cCards.length) cWrite = follow('challenges', cCards, cState, (id) => { cApply(id); cLocal(); }, cMsg, cSync,
      db.local ? `Replies save as you type to ${db.file}.` : 'Replies save as you type.', (s, v) => ({ ...s, ...v, sent: v.sent || '' }));
    const exists = new Set(Object.keys(baked.comments || {}));
    cmWrite = makeWriter(db, 'comments', exists, () => {}, false);
    db.collection('comments').onSnapshot((snap) => {
      for (const d of snap.docs) { exists.add(d.id); comments[d.id] = { ...(comments[d.id] || {}), ...(d.data() || {}) }; }
      cmLocal(); paintComments();
    }, () => {});
  })();
})();
