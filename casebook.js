// Detective's satchel (Bag) and Notepad, plus the examine card with "Pocket it" / "Jot it down".
// Saved in localStorage so a pair keeps its case across a reload. window.Casebook is the interface.
(() => {
  const C = window.CASE, KEY = 'bmcCase1';
  const $ = id => document.getElementById(id);
  const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js): t = plain text, h = HTML
  const S = Object.assign({ bag: [], notes: [], cols: { motive: [], means: [], opp: [] }, own: {}, policies: [] }, JSON.parse(localStorage.getItem(KEY) || '{}'));
  const save = () => localStorage.setItem(KEY, JSON.stringify(S));
  const sfx = n => window.BMCAudio && window.BMCAudio[n] && window.BMCAudio[n]();
  let hooks = { onClose() {}, present: null, toast() {} };

  // ---- inked placeholder pictures for evidence (until painted item art exists)
  const ICON = {
    case: '<rect x="18" y="38" width="84" height="40" rx="20" fill="#7d8790" stroke="#141010" stroke-width="5"/><path d="M28 50 L92 50" stroke="#c9d2d8" stroke-width="4"/><path d="M90 40 C84 52 86 64 96 72" stroke="#141010" stroke-width="5" fill="none"/><path d="M30 70 L62 70" stroke="#4a5058" stroke-width="5"/>',
    paper: '<path d="M22 26 L98 22 L100 92 L24 96 Z" fill="#e3d6b8" stroke="#141010" stroke-width="5"/><path d="M32 36 L88 34" stroke="#141010" stroke-width="7"/><path d="M32 50 L60 49 M32 58 L60 57 M32 66 L60 65 M32 74 L60 73 M68 49 L88 48 M68 57 L88 56" stroke="#5a5048" stroke-width="3"/><rect x="66" y="62" width="22" height="22" fill="#8a7d6a" stroke="#141010" stroke-width="3"/>',
    bill: '<path d="M30 18 L92 24 L88 102 L26 96 Z" fill="#efe2c2" stroke="#141010" stroke-width="5"/><path d="M38 32 L84 36" stroke="#a8432c" stroke-width="8"/><path d="M38 48 L82 52 M38 58 L74 61" stroke="#141010" stroke-width="4"/><path d="M40 72 C52 64 62 84 76 74 M44 86 C56 80 64 92 72 88" stroke="#6b5a44" stroke-width="5" fill="none" opacity=".7"/>',
    note: '<path d="M26 30 L96 26 L92 64 L84 70 L94 80 L62 92 L28 94 Z" fill="#f1ead6" stroke="#141010" stroke-width="5"/><path d="M34 42 L86 40 M34 52 L82 50 M34 62 L76 60 M34 72 L64 71" stroke="#2c3a6a" stroke-width="3"/>',
  };
  const pic = k => `<svg viewBox="0 0 120 120" aria-hidden="true">${ICON[k] || ICON.note}</svg>`;

  // ---- wax seals: one colour (Okabe-Ito, colourblind-safe) and one bold emblem per man, so a clue shows who it is ABOUT without a name.
  // Drawn on a 64 grid; the emblem is dark ink so it reads on every colour, down to 20 px. CASE.mark (case.js) says which clue wears which.
  const SEAL = {
    morgan:  { c: '#E69F00', name: 'Morgan', e: '<rect x="13" y="40" width="38" height="6" rx="2"/><rect x="21" y="16" width="22" height="26" rx="2"/><rect x="21" y="33" width="22" height="4" fill="#fbf1d8"/>' },
    baer:    { c: '#0072B2', name: 'Baer', e: '<path d="M15 41 L20 24 L33 16 L47 22 L50 38 L41 49 L24 50 Z"/><path d="M33 16 L31 32 L50 38 M31 32 L20 24 M31 32 L24 50" stroke="#fbf1d8" stroke-width="2.2" fill="none" opacity=".75"/>' },
    armour:  { c: '#D55E00', name: 'Armour', e: '<path d="M6 17 C9 28 17 30 24 27 L24 23 C18 25 12 23 6 17 Z M58 17 C55 28 47 30 40 27 L40 23 C46 25 52 23 58 17 Z"/><path d="M22 23 L42 23 L39 41 C37 49 27 49 25 41 Z"/><circle cx="27.5" cy="31" r="2.2" fill="#fbf1d8"/><circle cx="36.5" cy="31" r="2.2" fill="#fbf1d8"/>' },
    taft:    { c: '#009E73', name: 'Taft', e: '<rect x="10" y="47" width="44" height="7" rx="1"/><rect x="16" y="35" width="32" height="12"/><path d="M17 35 C17 19 47 19 47 35 Z"/><rect x="29" y="12" width="6" height="11"/><circle cx="32" cy="10" r="3"/><path d="M22 37 V45 M28 37 V45 M36 37 V45 M42 37 V45" stroke="#fbf1d8" stroke-width="2.4"/>' },
    schrank: { c: '#999999', name: 'Schrank', e: '<path d="M32 8 L45 30 L39 46 L25 46 L19 30 Z"/><rect x="24" y="46" width="16" height="8" rx="1"/><path d="M32 22 L32 40" stroke="#fbf1d8" stroke-width="2.5"/><circle cx="32" cy="22" r="3.2" fill="#fbf1d8"/>' },
    history: { c: '#999999', name: 'the history', e: '<path d="M8 19 C17 15 25 16 31 21 L31 49 C25 44 17 43 8 47 Z M56 19 C47 15 39 16 33 21 L33 49 C39 44 47 43 56 47 Z"/><path d="M13 26 C19 24 23 25 27 27 M13 32 C19 30 23 31 27 33 M37 27 C41 25 45 24 51 26 M37 33 C41 31 45 30 51 32" stroke="#fbf1d8" stroke-width="2" fill="none"/>' },
  };
  const RIM = (() => { let d = ''; for (let k = 0; k < 28; k++) { const a = k / 28 * Math.PI * 2, r = k % 2 ? 29.5 : 31.5; d += (k ? 'L' : 'M') + (32 + Math.cos(a) * r).toFixed(1) + ' ' + (32 + Math.sin(a) * r).toFixed(1); } return d + 'Z'; })();
  const markOf = id => C.mark && C.mark[id];
  // seal(who) or seal(null, clueId): the SVG with a screen-reader-only "About: Morgan" label, or '' for a clue with no seal
  function seal(who, cls) {
    const S2 = SEAL[who]; if (!S2) return '';
    return `<span class="seal ${cls || ''}" data-who="${who}"><svg viewBox="0 0 64 64" aria-hidden="true" focusable="false"><path d="${RIM}" fill="${S2.c}" stroke="#2a1608" stroke-width="2"/>`
      + `<circle cx="32" cy="32" r="24" fill="none" stroke="#2a1608" stroke-opacity=".35" stroke-width="1.5"/><g fill="#1d1510">${S2.e}</g></svg><span class="sr">${ez('About: ' + S2.name)}</span></span>`;
  }
  const clueSeal = (id, cls) => seal(markOf(id), cls);

  // ---- examine card
  const plain = c => window.Easy ? Easy.doc(c.image || (/src="([^"]+)"/.exec(c.body) || [])[1]) : '';   // easy reading: what the writing in the picture says
  let current = null;
  function examine(id, extra) {
    const c = C.clues[id]; current = id;
    $('exKicker').textContent = ez(c.kicker); $('exTitle').textContent = ez(c.title); $('exBody').innerHTML = ezh(c.body) + plain(c);
    $('exPic').innerHTML = c.image ? `<img src="${c.image}" alt="">` : pic(c.icon);
    { const old = $('exCard').querySelector(':scope > .seal'); if (old) old.remove(); const sl = clueSeal(id, 'exSeal'); if (sl) $('exCard').insertAdjacentHTML('beforeend', sl); }
    const pocketed = S.bag.includes(id), jotted = S.notes.some(n => n.id === id);
    const pk = $('exPocket'); pk.hidden = c.kind !== 'item'; pk.disabled = pocketed; pk.textContent = ez(pocketed ? 'In your bag' : 'Pocket it');
    const jt = $('exJot'); jt.disabled = jotted; jt.textContent = ez(jotted ? 'Noted' : 'Jot it down');
    $('examine').classList.add('on'); (pk.hidden || pocketed ? jt : pk).focus();
    if (extra) extra();
  }
  function closeExamine() { $('examine').classList.remove('on'); current = null; hooks.onClose(); }
  function pocket(id) {
    if (S.bag.includes(id)) return; S.bag.push(id); save(); sfx('thump'); badge(); bump('bagBtn');
    hooks.toast('Pocketed: ' + ez(C.clues[id].title).replace(/^An? /, '').replace(/^./, m => m.toUpperCase()));
  }
  function jot(id, text, tags) {
    if (S.notes.some(n => n.id === id)) return false;
    S.notes.push({ id, text, tags: tags || [] }); save(); sfx('pencil'); badge(); bump('padBtn'); return true;
  }
  const jotClue = id => { const c = C.clues[id]; if (jot(id, c.note, c.tags)) hooks.toast('Jotted in your notepad'); };
  // a policy card: what Roosevelt did that hit this man. Shown on his notepad tab; its note goes to the Motive board's tray.
  function policy(who) {
    const c = C.policy && C.policy[who]; if (!c || S.policies.includes(who)) return false;
    S.policies.push(who); jot('policy_' + who, c.note, [who]); save(); bump('padBtn');
    hooks.toast('Policy card added to your notepad: ' + c.title); return true;
  }
  const esc = t => String(t).replace(/[&<>"]/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[m]));
  const policyCard = (who, c) => `<div class="policy"><div class="k">Policy card \u00b7 ${esc(c.year)}</div><h4>${esc(c.title)}</h4><p>${esc(c.summary)}</p>${c.extra ? `<p class="ex">${esc(c.extra)}</p>` : ''}<p><b>Why it matters to him:</b> ${esc(c.why)}</p>${c.real ? `<p class="real">Real words: ${esc(c.real)}</p>` : ''}<p class="ask">Students: does this give him a MOTIVE?</p></div>`;
  function heard(key) { const h = C.heard[key]; if (h && jot(key, h.text, h.tags)) hooks.toast('Jotted: ' + h.text.split(':')[0]); }

  // ---- bag
  let presentTo = null, bagSel = null;
  function openBag(who) {
    presentTo = who || null; bagSel = null; sfx('paper');
    $('bagTitle').textContent = ez(who ? 'Present evidence to ' + who : 'Your bag');
    renderBag(); $('bag').classList.add('on'); $('bag').classList.toggle('presenting', !!who);
    ($('bagGrid').querySelector('button') || $('bagClose')).focus();
  }
  function renderBag() {
    const g = $('bagGrid'); g.innerHTML = '';
    // no cap: one slot per item, padded with empty slots to fill the row (at least two rows); the grid scrolls if it ever runs long
    const n = Math.max(10, Math.ceil(S.bag.length / 5) * 5);
    for (let i = 0; i < n; i++) {
      const id = S.bag[i], b = document.createElement('button'); b.className = 'slot';
      if (id && C.clues[id]) {
        b.innerHTML = ((C.clues[id].image || C.clues[id].thumb) ? `<img src="${C.clues[id].image || C.clues[id].thumb}" alt="">` : pic(C.clues[id].icon)) + `<span>${ez(C.clues[id].title).replace(/^An? /, '')}</span>` + clueSeal(id, 'tileSeal');
        b.setAttribute('aria-label', ez(C.clues[id].title) + (SEAL[markOf(id)] ? '. ' + ez('About: ' + SEAL[markOf(id)].name) : '')); if (id === bagSel) b.classList.add('sel');
        b.onclick = () => { const st = g.scrollTop; bagSel = id; renderBag(); g.scrollTop = st; showBagItem(id); g.querySelector('.slot.sel').focus(); };
      } else { b.disabled = true; b.setAttribute('aria-label', ez('Empty slot')); }
      g.appendChild(b);
    }
    if (!bagSel) $('bagItem').innerHTML = ezh(S.bag.length ? '<p class="hint">Choose an item to look at it.</p>' : '<p class="hint">Nothing in here yet. Click glowing spots in the street, then <b>Pocket it</b>.</p>');
  }
  function showBagItem(id) {
    const c = C.clues[id];
    $('bagItem').innerHTML = ezh(`<div class="k">${c.kicker}</div><h3>${c.title}</h3>${c.body}`) + plain(c);
    const p = document.createElement('button'); p.className = 'btn present'; p.textContent = ez(presentTo ? 'Present to ' + presentTo.split(' ').pop(): 'Present');
    p.disabled = !presentTo; if (!presentTo) p.title = ez('Talk to someone, then choose "Show them something" to present evidence');
    p.onclick = () => { const who = presentTo; closeBag(); hooks.present && hooks.present(id, who); };
    $('bagItem').appendChild(p);
  }
  function closeBag() { $('bag').classList.remove('on'); presentTo = null; hooks.onClose(); }

  // ---- notepad: a tab per suspect and a Motive / Means / Opportunity page you sort notes into
  let tab = 'mmo';
  function openPad() { sfx('paper'); renderPad(); $('pad').classList.add('on'); $('padTabs').querySelector('[aria-selected=true]').focus(); }
  function closePad() { $('pad').classList.remove('on'); hooks.onClose(); }
  const noteEl = (n, where) => {
    const d = document.createElement('div'); d.className = 'note'; d.draggable = true; d.tabIndex = 0; d.dataset.id = n.id;
    d.textContent = ez(n.text); d.setAttribute('role', 'button');
    d.setAttribute('aria-label', ez(n.text) + ez(where ? '. In ' + where + '. Press Enter to move it.' : '. Press Enter, then choose a column.'));
    d.ondragstart = e => { e.dataTransfer.setData('text/plain', n.id); d.classList.add('drag'); };
    d.ondragend = () => d.classList.remove('drag');
    d.onclick = d.onkeydown = e => { if (e.type === 'keydown' && e.key !== 'Enter' && e.key !== ' ') return; e.preventDefault(); picked = picked === n.id ? null : n.id; renderPad(); };
    if (picked === n.id) d.classList.add('picked');
    return d;
  };
  let picked = null;
  function place(id, col) {
    for (const k in S.cols) S.cols[k] = S.cols[k].filter(x => x !== id);
    if (col !== 'tray') S.cols[col].push(id);
    picked = null; save(); sfx('pencil'); renderPad();
  }
  function renderPad() {
    const tabs = $('padTabs'); tabs.innerHTML = '';
    for (const [k, label] of [['mmo', 'Motive · Means · Opportunity'], ...Object.entries(C.suspects).map(([k, s]) => [k, s.name.split(' ').pop()]), ...(window.Score ? [['cur', `Curiosities ${Score.found.length}/7`]] : [])]) {
      const b = document.createElement('button'); b.role = 'tab'; b.textContent = ez(label); b.setAttribute('aria-selected', k === tab);
      b.onclick = () => { tab = k; renderPad(); $('padTabs').querySelector('[aria-selected=true]').focus(); }; tabs.appendChild(b);
    }
    if (window.Opening && Opening.four) { const f = document.createElement('button'); f.id = 'padFour'; f.type = 'button';
      f.innerHTML = '<span class="fourSeals" aria-hidden="true">' + ['morgan', 'baer', 'armour', 'taft'].map(w => seal(w)).join('') + '</span>' + ez('The Four');
      f.title = ez('See the four men again'); f.onclick = () => Opening.four(); tabs.appendChild(f); }
    const P = $('padPage'); P.innerHTML = '';
    if (tab === 'mmo') {
      P.innerHTML = ezh('<p class="hint">Drag each note into a column (or click a note, then click a column). <b>Motive</b>: why. <b>Means</b>: how. <b>Opportunity</b>: when and where.</p>');
      const grid = document.createElement('div'); grid.className = 'mmo';
      const placed = new Set(Object.values(S.cols).flat());
      for (const [k, label] of [['tray', 'Unsorted notes'], ['motive', 'Motive'], ['means', 'Means'], ['opp', 'Opportunity']]) {
        const col = document.createElement('div'); col.className = 'col ' + k; col.innerHTML = ezh(`<h4>${label}</h4>`);
        const ids = k === 'tray' ? S.notes.map(n => n.id).filter(i => !placed.has(i)) : S.cols[k];
        ids.forEach(i => { const n = S.notes.find(x => x.id === i); if (n) col.appendChild(noteEl(n, k === 'tray' ? '' : label)); });
        if (!ids.length) col.insertAdjacentHTML('beforeend', ezh(`<p class="empty">${k === 'tray' ? (S.notes.length ? 'All sorted.' : 'No notes yet. Jot down clues and testimony.') : 'Drop notes here'}</p>`));
        col.ondragover = e => { e.preventDefault(); col.classList.add('over'); };
        col.ondragleave = () => col.classList.remove('over');
        col.ondrop = e => { e.preventDefault(); col.classList.remove('over'); place(e.dataTransfer.getData('text/plain'), k); };
        col.onclick = e => { if (picked && !e.target.closest('.note')) place(picked, k); };
        if (picked) col.classList.add('target');
        grid.appendChild(col);
      }
      P.appendChild(grid);
    } else if (tab === 'cur') { Score.curiosities(P);
    } else {
      const s = C.suspects[tab];
      P.innerHTML = ezh(`<div class="who"><h3>${s.name}</h3><div class="k">${s.role}</div><p>${s.blurb}</p></div>`);
      if (C.policy && C.policy[tab]) P.insertAdjacentHTML('beforeend', ezh(S.policies.includes(tab) ? policyCard(tab, C.policy[tab])
        : `<div class="policy locked"><div class="k">Policy card</div><p>Ask ${s.name.split(' ').pop()} about his quarrel with Roosevelt to fill in this card.</p></div>`));
      const list = document.createElement('div'); list.className = 'tagged';
      const mine = S.notes.filter(n => n.tags.includes(tab));
      list.innerHTML = ezh('<h4>Notes about him</h4>' + (mine.length ? '' : '<p class="empty">Nothing yet.</p>'));
      mine.forEach(n => { const d = document.createElement('p'); d.className = 'line'; d.textContent = ez(n.text); list.appendChild(d); });
      P.appendChild(list);
      const ta = document.createElement('textarea'); ta.placeholder = ez('Your own notes on ' + s.name.split(' ').pop() + '...');
      ta.setAttribute('aria-label', ez('Your own notes on ' + s.name)); ta.value = S.own[tab] || '';
      ta.oninput = () => { S.own[tab] = ta.value; save(); }; P.appendChild(ta);
    }
  }

  // ---- HUD buttons
  function badge() { $('bagN').textContent = S.bag.length || ''; $('padN').textContent = S.notes.length || ''; }
  function bump(id) { const b = $(id); b.classList.remove('bump'); void b.offsetWidth; b.classList.add('bump'); }
  function stamp() { const s = $('stamp'); s.classList.remove('on'); void s.offsetWidth; s.classList.add('on'); sfx('thump'); if (!window.__keepStamp) setTimeout(() => s.classList.remove('on'), 2700); else s.style.animation = 'none', s.style.opacity = .95, s.style.transform = 'translate(-50%,-50%) rotate(-12deg)'; }

  function init(h) {
    hooks = Object.assign(hooks, h);
    // borrow the dialogue box's gilt corners for the parchment panels
    document.querySelectorAll('.gilt').forEach(p => document.querySelectorAll('#dlgBox .corner').forEach(c => p.appendChild(c.cloneNode(true))));
    $('bagBtn').onclick = e => { e.stopPropagation(); openBag(); };
    $('padBtn').onclick = e => { e.stopPropagation(); openPad(); };
    $('bagClose').onclick = closeBag; $('padClose').onclick = closePad;
    $('exClose').onclick = closeExamine;
    $('exPocket').onclick = () => { pocket(current); examine(current); };
    $('exJot').onclick = () => { jotClue(current); examine(current); };
    $('padReset').onclick = () => { if (confirm(ez('Start the case over? This clears your bag and notepad on this computer.'))) { localStorage.removeItem(KEY); localStorage.removeItem('bmcIntrigue1'); localStorage.removeItem('bmcBoss1'); localStorage.removeItem('bmcScore1'); localStorage.removeItem('bmcIv1'); localStorage.removeItem('bmcStakes1'); localStorage.removeItem('bmcMet1'); localStorage.removeItem('bmcFound1'); localStorage.removeItem('bmcSeen1'); location.reload(); } };
    if (window.Easy && $('padRead')) { $('padRead').innerHTML = '<span class="ezLab">Reading level</span>' + Easy.seg(); Easy.wire($('padRead')); }
    for (const id of ['examine', 'bag', 'pad']) $(id).addEventListener('pointerdown', e => e.stopPropagation());
    addEventListener('keydown', e => {
      if (e.target.tagName === 'TEXTAREA') return;
      if (e.key === 'Escape') { if (isOpen('pad')) closePad(); else if (isOpen('bag')) closeBag(); else if (isOpen('examine')) closeExamine(); }
      if ((e.key === 'b' || e.key === 'B') && !anyOpen() && !document.querySelector('#dlg.on')) openBag();
      if ((e.key === 'n' || e.key === 'N') && !anyOpen() && !document.querySelector('#dlg.on')) openPad();
    });
    badge();
  }
  const isOpen = id => $(id).classList.contains('on');
  const anyOpen = () => ['examine', 'bag', 'pad'].some(isOpen);
  window.Casebook = { seal, clueSeal, SEAL, init, jot, examine, pocket, jotClue, place, closeExamine, openBag, closeBag, openPad, heard, policy, stamp, anyOpen, has: id => S.bag.includes(id), get bag() { return S.bag.slice(); }, get notes() { return S.notes.slice(); }, get cols() { return JSON.parse(JSON.stringify(S.cols)); } };
})();
