// Easy reading: a separate layer over the game's text. The originals in the other files are never changed.
// window.Easy.t(text) gives the easy version of a plain string, Easy.h(html) of a piece of HTML; in the
// "Original 1912 voice" both hand back exactly what they were given. The words themselves are in simple_text.js.
//
// Which reading level is on: ?reading=easy|original in the address wins; then the player's own choice on this
// computer (bmcReading); then the class default the teacher set (bmcReadingDefault); then the original.
//
// Entries are [original, easy]. {0} {1} stand for text that changes; {0!} only matches when that part has an easy
// version of its own (or is kept as is); {0*} may hold markup. easy === '=' means "fine as it is, keep it".
(function (root) {
  const mem = {};
  const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return mem[k] || null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { mem[k] = v; } } };
  const ok = v => v === 'easy' || v === 'original' ? v : null;
  const OWN = 'bmcReading', DEF = 'bmcReadingDefault';
  let url = null;
  try { url = ok(new URLSearchParams(location.search).get('reading')); } catch (e) {}
  const level = () => url || ok(store.get(OWN)) || ok(store.get(DEF)) || 'original';

  // ---- the dictionary
  const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', middot: '\u00b7', nbsp: ' ', hellip: '\u2026', mdash: '\u2014' };
  const decode = s => s.replace(/&(#\d+|[a-z]+);/g, (m, e) => e[0] === '#' ? String.fromCharCode(+e.slice(1)) : ENT[e] || m);
  const norm = s => decode(s).replace(/\s+/g, ' ').trim();
  const exact = new Map(), pats = [], made = new Set(), missing = new Set(), memo = new Map();
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  function load(groups) {
    for (const g of groups) for (const [o, e] of g.items) {
      const key = norm(o), easy = e === '=' ? o : e;
      if (/\{\d[!*]?\}/.test(key)) {
        const kinds = [], ids = [];
        const re = key.split(/(\{\d[!*]?\})/).map(p => { const m = /^\{(\d)([!*]?)\}$/.exec(p); if (!m) return esc(p); ids.push(m[1]); kinds.push(m[2]); return m[2] === '*' ? '([\\s\\S]*?)' : '([^<]*?)'; }).join('');
        pats.push({ re: new RegExp('^' + re + '$'), kinds, ids, easy, size: key.replace(/\{\d[!*]?\}/g, '').length });
      } else { if (!exact.has(key)) exact.set(key, easy); made.add(norm(easy)); }
    }
    pats.sort((a, b) => b.size - a.size);   // the most particular pattern first
  }
  // the easy version of one whole string, or null
  function find(s) {
    const k = norm(s); if (!k) return null;
    if (exact.has(k)) return exact.get(k);
    if (memo.has(k)) return memo.get(k);
    let out = null;
    for (const p of pats) {
      const m = p.re.exec(k); if (!m) continue;
      const args = {}; let good = true;
      p.ids.forEach((id, i) => { const raw = m[i + 1], f = raw.includes('<') ? html(raw) : find(raw); if (f === null && p.kinds[i] === '!' && !made.has(norm(raw))) good = false; args[id] = f === null ? raw : raw.match(/^\s*/)[0] + f + raw.match(/\s*$/)[0]; });
      if (!good) continue;
      out = p.easy.replace(/\{(\d)[!*]?\}/g, (_, id) => args[id]); break;
    }
    if (out !== null) made.add(norm(out));
    if (memo.size > 4000) memo.clear();
    memo.set(k, out); return out;
  }
  const readable = s => /[A-Za-z]{2,}/.test(s);
  function text(s) {   // plain text: keeps the spaces around it; notes anything that has no easy version
    if (made.has(norm(s)) && !exact.has(norm(s))) return s;   // already easy
    const f = find(s);
    if (f !== null) return s.match(/^\s*/)[0] + f + s.match(/\s*$/)[0];
    if (readable(s) && !made.has(norm(s))) missing.add(norm(s));
    return s;
  }

  // ---- HTML: look each element's whole contents up first, then go inside. Works on the string itself, so nothing else is touched.
  const VOID = /^(br|img|input|hr|source|wbr)$/i, ATTR = /(\s(?:alt|title|aria-label|placeholder)=")([^"]*)(")/g;
  function parse(src) {
    const top = { open: '', kids: [], close: '' }, stack = [top];
    for (const tok of src.split(/(<[^>]+>)/)) {
      if (!tok) continue;
      const cur = stack[stack.length - 1], m = /^<(\/?)([a-zA-Z][\w-]*)/.exec(tok);
      if (!m) { cur.kids.push(tok); continue; }
      if (m[1]) { if (stack.length > 1) { cur.close = tok; stack.pop(); } else cur.kids.push(tok); continue; }
      const el = { tag: m[2], open: tok, kids: [], close: '' }; cur.kids.push(el);
      if (!VOID.test(m[2]) && !/\/>$/.test(tok)) stack.push(el);
    }
    return top;
  }
  const raw = n => typeof n === 'string' ? n : n.open + n.kids.map(raw).join('') + n.close;
  const attrs = tag => tag.replace(ATTR, (m, a, v, z) => a + (v ? text(v).replace(/"/g, '&quot;') : v) + z);
  function walk(n) {
    if (typeof n === 'string') return text(n);
    const inner = n.kids.map(raw).join(''), open = n.open && attrs(n.open);
    if (n.tag === 'style' || n.tag === 'script' || !readable(inner.replace(/<[^>]+>/g, ''))) return open + (n.kids.some(k => typeof k !== 'string') ? n.kids.map(walk).join('') : inner) + n.close;
    const f = find(inner);
    return open + (f !== null ? inner.match(/^\s*/)[0] + f + inner.match(/\s*$/)[0] : n.kids.map(walk).join('')) + n.close;
  }
  const html = s => walk(parse(String(s)));

  const groups = root.EASY_TEXT || [], docs = root.EASY_DOCS || {};
  const isOn = level() === 'easy';
  if (isOn || root.EASY_LOAD) load(groups);

  const Easy = {
    on: isOn,
    t: s => Easy.on && typeof s === 'string' ? text(s) : s,
    h: s => Easy.on && typeof s === 'string' ? html(s) : s,
    // the "In plain words" panel for a document that is a picture ('' in the original voice, or if the picture has no writing)
    doc: src => Easy.on && src && docs[src] ? `<div class="ezDoc"><b>In plain words</b>${docs[src]}</div>` : '',
    get level() { return level(); },
    get teacherDefault() { return ok(store.get(DEF)) || 'original'; },
    // a player's own choice: saved, and the page starts again at the same place (everything in the case is already saved)
    choose(v) {
      if (!ok(v)) return; store.set(OWN, v);
      if (v === (Easy.on ? 'easy' : 'original')) { drawSwitches(); return; }
      go(v);
    },
    // the teacher's class default: it is what a player who has not chosen gets
    setDefault(v) { if (ok(v)) { store.set(DEF, v); if (level() !== (Easy.on ? 'easy' : 'original')) go(level()); } },
    seg: () => `<span class="ezSeg" data-ez="own">${[['original', 'Original 1912 voice'], ['easy', 'Easy reading']].map(([v, t]) => `<button type="button" data-v="${v}" class="${v === (Easy.on ? 'easy' : 'original') ? 'sel' : ''}" aria-pressed="${v === (Easy.on ? 'easy' : 'original')}">${t}</button>`).join('')}</span>`,
    wire(el) { el.querySelectorAll('[data-ez] button').forEach(b => b.onclick = e => { e.stopPropagation(); Easy.choose(b.dataset.v); }); },
    missing, load, find, norm, parse, rawOf: raw, decode,
  };
  function drawSwitches() { document.querySelectorAll('[data-ez] button').forEach(b => b.classList.toggle('sel', b.dataset.v === (Easy.on ? 'easy' : 'original'))); }
  function go(v) {
    try { const u = new URL(location.href);
      if (u.searchParams.has('reading')) { u.searchParams.set('reading', v); location.href = u.href; return; }
      if (ok(mem[OWN])) { u.searchParams.set('reading', v); location.href = u.href; return; }   // nowhere to save it: carry it in the address
    } catch (e) {}
    location.reload();
  }

  // the fixed words in index.html (objectives, buttons) are put right once, before the game starts
  Easy.page = () => {
    if (!Easy.on || typeof document === 'undefined') return;
    for (const id of ['obj', 'hint', 'bubble', 'card', 'examine', 'bag', 'pad', 'dlg', 'stamp', 'loading']) { const el = document.getElementById(id); if (el) el.innerHTML = html(el.innerHTML); }
    for (const id of ['bagBtn', 'spotBtn', 'padBtn', 'sndBtn']) { const el = document.getElementById(id); if (!el) continue;
      el.setAttribute('aria-label', text(el.getAttribute('aria-label'))); const l = el.querySelector('.lbl'); if (l) l.textContent = text(l.textContent); }
    document.documentElement.classList.add('easy');
  };
  root.Easy = Easy;
  if (typeof document !== 'undefined') Easy.page();
})(typeof window !== 'undefined' ? window : globalThis);
