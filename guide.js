// Room clue count ("Clues here: N of M", a ROOM DONE stamp when full) and the always-on goal line.
// The goal line only ever names a place or a person to question next, never who is guilty.
(() => {
  const KEY = 'bmcFound1';
  const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js): t = plain text, h = HTML
  const QS = new URLSearchParams(location.search);
  const PUZ = { register: 'lobby', morse: 'news', lock: 'pfister', porter: 'depot' }[QS.get('puzzle')];
  const ROOM = PUZ || QS.get('scene') || 'street';
  const ORDER = ['street', 'lobby', 'station', 'news', 'depot', 'packing', 'pfister'];
  const ROOMS = {
    street:  { name: 'Third Street', how: 'out the hotel door', search: 'Search Third Street around the motor car',
               clues: ['case', 'news', 'bill', 'note'] },
    lobby:   { name: 'the Gilpatrick lobby', how: 'through the hotel door', search: 'Check the hotel register on the front desk',
               clues: ['register'] },
    station: { name: 'the police station', how: 'through the kitchen passage in the hotel lobby', search: 'Read the booking ledger and the papers on the table',
               clues: ['blotter', 'notes'] },
    news:    { name: 'the newspaper office', how: 'by the case board on Third Street', search: 'Search the newsroom: the wire desk, the wall of clippings, the notes',
               clues: ['telegram', 'wire_proof', 'baer_copy', 'clip_board', 'trust_notes'] },
    depot:   { name: 'Union Depot', how: 'by the case board on Third Street', search: 'Search Baer\'s private car and the baggage cart',
               clues: ['baer_letter', 'porter_log', 'coal_handbill', 'coal_ledger'], who: ['baer'] },
    packing: { name: 'the packing house', how: 'by the case board on Third Street', search: 'Search the packing floor and Armour\'s office',
               clues: ['insp_board', 'clock_board', 'company_letter', 'jungle', 'rail'], who: ['armour'] },
    pfister: { name: 'the Pfister Hotel', how: 'by the case board on Third Street', search: 'Look over the tables at the Pfister: by Taft, and by the fire',
               clues: ['program', 'certificate'], who: ['morgan', 'taft'] },
  };
  const NAMES = { morgan: 'Morgan', baer: 'Baer', armour: 'Armour', taft: 'Taft' };
  const found = new Set(JSON.parse(localStorage.getItem(KEY) || '[]'));
  const iv = () => { try { return JSON.parse(localStorage.getItem('bmcIv1') || '{}'); } catch (e) { return {}; } };

  const css = document.createElement('style');
  css.textContent = `
#gdCount{position:absolute;right:calc(var(--u)*28);top:calc(var(--u)*92);z-index:30;font-family:'IM Fell English SC',Georgia,serif;font-size:calc(var(--u)*22);
  padding:calc(var(--u)*6) calc(var(--u)*14);background:rgba(28,20,14,.86);color:#efe4c8;border:2px solid #8a6a3a;border-radius:4px;pointer-events:none;white-space:nowrap}
#gdCount b{color:#ffcf73;font-weight:normal}
#gdCount .st{position:absolute;right:calc(var(--u)*-10);top:calc(var(--u)*30);font-size:calc(var(--u)*20);letter-spacing:.08em;color:#c23a26;border:3px solid #c23a26;
  border-radius:4px;padding:0 calc(var(--u)*8);background:rgba(243,231,201,.92);transform:rotate(-8deg);opacity:0}
#gdCount.done .st{opacity:1}
#gdCount.stamp .st{animation:gdStamp .55s cubic-bezier(.2,1.6,.4,1) both}
@keyframes gdStamp{0%{opacity:0;transform:rotate(-8deg) scale(2.4)}100%{opacity:1;transform:rotate(-8deg) scale(1)}}
#gdGoal{position:absolute;left:calc(var(--u)*640);right:calc(var(--u)*300);bottom:calc(var(--u)*74);z-index:29;text-align:center;pointer-events:none}
#gdGoal span{display:inline-block;font-family:Georgia,serif;font-size:calc(var(--u)*23);color:#2a1f14;background:#efe2c2;border:2px solid #b5874a;border-radius:4px;
  padding:calc(var(--u)*5) calc(var(--u)*16);box-shadow:0 2px 10px rgba(0,0,0,.45)}
#gdGoal small{font-family:'IM Fell English SC',Georgia,serif;font-size:calc(var(--u)*18);color:#8a5a1a;margin-right:calc(var(--u)*10)}
body.opHide #gdCount,body.opHide #gdGoal,body:has(#dlg.on) #gdGoal{display:none}
#gdSwap{position:fixed;left:50%;top:22%;transform:translate(-50%,-20px);opacity:0;transition:.45s;z-index:60;pointer-events:none;text-align:center;
  background:#2a1f14;color:#efe4c8;border:3px solid #d9a441;border-radius:8px;padding:14px 26px;box-shadow:0 8px 30px rgba(0,0,0,.6);font-family:Georgia,serif}
#gdSwap.on{opacity:1;transform:translate(-50%,0)}#gdSwap b{display:block;font-family:'IM Fell English SC',Georgia,serif;font-size:30px;color:#f2c46a}#gdSwap span{font-size:18px}
#objMin{position:absolute;right:calc(var(--u)*8);top:calc(var(--u)*8);pointer-events:auto;cursor:pointer;display:flex;align-items:center;gap:calc(var(--u)*8);
  min-width:calc(var(--u)*44);min-height:calc(var(--u)*44);padding:0 calc(var(--u)*10);font:400 calc(var(--u)*22)/1 'IM Fell English SC',Georgia,serif;color:#efe4c8;
  background:rgba(42,31,20,.9);border:calc(var(--u)*1.5) solid rgba(232,162,74,.6);border-radius:calc(var(--u)*6)}
#objMin:hover{background:#3d2c1a}#objMin:focus-visible{outline:3px solid var(--amber,#e8a24a);outline-offset:2px}
#objMin .chev{display:inline-block;transition:transform .2s}#objMin .cnt{display:none;color:#ffcf73}
#obj h1{padding-right:calc(var(--u)*56)}
#obj.min{width:auto;padding:calc(var(--u)*8) calc(var(--u)*10) calc(var(--u)*8) calc(var(--u)*18)}
#obj.min>*:not(h1):not(#objMin){display:none}
#obj.min h1{font-size:calc(var(--u)*24);line-height:calc(var(--u)*44);padding-right:calc(var(--u)*120)}
#obj.min #objMin{top:calc(var(--u)*8)}
#obj.min #objMin .chev{transform:rotate(180deg)}#obj.min #objMin .cnt{display:inline}
.gdMore{margin-top:6px;font:inherit;font-size:.95em;background:#2a1f14;color:#efe4c8;border:0;border-radius:4px;padding:4px 14px;cursor:pointer}`;
  document.head.appendChild(css);

  let cEl, gEl, lastDone = null, mEl;
  // the checklist panel (top left) folds up to a slim title bar with the clue count; the choice is remembered (bmcObjMin1). Click the chevron, or press L.
  const MIN_KEY = 'bmcObjMin1';
  function objMin(on, keep) {
    const o = document.getElementById('obj'); if (!o || !mEl) return;
    o.classList.toggle('min', on); mEl.setAttribute('aria-expanded', String(!on));
    const lab = ez(on ? 'Show the checklist (L)' : 'Hide the checklist (L)'); mEl.setAttribute('aria-label', lab); mEl.title = lab;
    if (keep) localStorage.setItem(MIN_KEY, on ? '1' : '0');
  }
  function minUi() {
    const o = document.getElementById('obj'); if (!o || document.getElementById('objMin')) return;
    mEl = document.createElement('button'); mEl.id = 'objMin'; mEl.type = 'button';
    mEl.innerHTML = '<span class="cnt"></span><span class="chev" aria-hidden="true">&#9650;</span>';
    mEl.addEventListener('pointerdown', e => e.stopPropagation());
    mEl.onclick = e => { e.stopPropagation(); objMin(!o.classList.contains('min'), true); };
    o.appendChild(mEl); objMin(localStorage.getItem(MIN_KEY) === '1');
    addEventListener('keydown', e => {
      if ((e.key !== 'l' && e.key !== 'L') || e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
      if (busy() || (window.Casebook && Casebook.anyOpen())) return;
      objMin(!o.classList.contains('min'), true);
    });
  }
  function ui() {
    const stage = document.getElementById('stage') || document.body;
    minUi();
    cEl = document.createElement('div'); cEl.id = 'gdCount'; cEl.className = 'hud'; stage.appendChild(cEl);
    gEl = document.createElement('div'); gEl.id = 'gdGoal'; gEl.className = 'hud'; stage.appendChild(gEl);
  }
  const BOARD = { clip_board: ['clip_northern', 'clip_steel', 'clip_rat', 'clip_pinchot'], insp_board: ['stamp', 'inspector_log'], clock_board: ['rules', 'child_ledger'] };
  const isDone = id => BOARD[id] ? BOARD[id].every(k => found.has(k)) : found.has(id);
  function scan() {   // pick up anything examined since the last look (examined clues are ticked in the objectives list)
    const g = window.__game; let changed = false;
    const ex = window.Score && Score.examined ? Score.examined : [];
    for (const id of ex) if (!found.has(id)) { found.add(id); changed = true; }
    if (g) for (const h of g.hotspots) if (!h.actor && h.obj && !found.has(h.id)) { const li = document.getElementById(h.obj); if (li && li.classList.contains('done') && ROOMS[ROOM] && ROOMS[ROOM].clues.includes(h.id)) { found.add(h.id); changed = true; } }
    if (changed) localStorage.setItem(KEY, JSON.stringify([...found]));
  }
  const live = r => { const g = window.__game; const ids = ROOMS[r].clues; return r === ROOM && g ? ids.filter(id => g.hotspots.some(h => h.id === id)) : ids; };
  const left = r => live(r).filter(id => !isDone(id)).length;
  function suspectStep(r) {
    const S = iv();
    for (const w of ROOMS[r].who || []) {
      const s = S[w];
      if (!s || !s.told) return `Question ${NAMES[w]}: hear his evening, then show him your evidence`;
      if (!s.cracked) return `Break ${NAMES[w]}'s story: show him the evidence that contradicts it`;
    }
    return null;
  }
  // Pass 4: timed nudges (only with hints on). The clock stops while a card, talk or puzzle is open.
  let lastN = -1, lastT = Date.now(), nudge = 0;
  const busy = () => document.querySelector('#dlg.on, #examine.on, #clipBoard, .iqp, #bag.on, #pad.on') || document.body.classList.contains('opHide');
  const hintsOn = () => !window.Opening || Opening.hints;
  function nudgeTick(n) {
    const now = Date.now();
    if (n !== lastN || busy()) { lastN = n; lastT = now; }
    const idle = now - lastT;
    nudge = !hintsOn() || !left(ROOM) ? 0 : idle > 90000 ? 2 : idle > 45000 ? 1 : 0;
  }
  function nextSpot() {
    const g = window.__game; if (!g) return null;
    const id = live(ROOM).find(i => !isDone(i)); const h = id && g.hotspots.find(x => x.id === id);
    return h ? ez(h.label).replace(/ \(\d things\)$/, '') : null;
  }
  function goal() {
    if (window.Intrigue && Intrigue.filed) return 'Your report is filed. Read the front page.';
    if (left(ROOM) && nudge === 2 && nextSpot()) return `Still to find here: the ${nextSpot().toLowerCase()}. Look for the bright gold ring.`;
    if (left(ROOM)) return ROOMS[ROOM].search;
    const here = suspectStep(ROOM); if (here) return here;
    for (const r of ORDER) {
      if (r === ROOM) continue;
      if ((left(r) || suspectStep(r)) && r === 'street') return 'Go back out to Third Street: there is more to find there.';
      if (left(r) || suspectStep(r)) return ROOM === 'street' || (ROOM === 'lobby' && r === 'station') ? `Go to ${ROOMS[r].name}, ${ROOMS[r].how}.` : `Go to ${ROOMS[r].name}: head back out to Third Street first.`;
    }
    return 'You have seen everything. File your report with Walt before six.';
  }
  function tick() {
    if (!cEl) return;
    scan();
    const ids = live(ROOM), n = ids.filter(isDone).length, done = ids.length > 0 && n === ids.length;
    cEl.innerHTML = ezh(`Clues here: <b>${n}</b> of ${ids.length}<span class="st">ROOM DONE</span>`);
    cEl.classList.toggle('done', done);
    if (mEl) { const c = mEl.firstChild, t = ids.length ? `${n}/${ids.length}` : ''; if (c.textContent !== t) c.textContent = t; }
    if (lastDone === false && done) { cEl.classList.add('stamp'); setTimeout(() => cEl.classList.remove('stamp'), 700); }
    lastDone = done;
    nudgeTick(n);
    const t = goal();
    if (gEl.dataset.t !== t) { gEl.dataset.t = t; gEl.innerHTML = ezh(`<span><small>Next step</small>${t}</span>`); }
  }
  // Pass 4: partner swap on entering a room (once per visit)
  function swapPrompt() {
    const qs = new URLSearchParams(location.search); if (!qs.get('scene') && !qs.get('from')) return;
    const t = document.createElement('div'); t.id = 'gdSwap';
    t.innerHTML = ezh('<b>New room: swap!</b><span>Partner, take the mouse. The other one reads the clues aloud.</span>');
    document.body.appendChild(t); requestAnimationFrame(() => t.classList.add('on'));
    setTimeout(() => { t.classList.remove('on'); setTimeout(() => t.remove(), 600); }, 4200);
  }
  // Pass 4: long cards show the first paragraph; the rest sits behind "More"
  function trimCards() {
    if (!window.Casebook || Casebook.__trim) return; Casebook.__trim = true;
    const ex = Casebook.examine;
    Casebook.examine = function (...a) {
      const r = ex.apply(this, a), b = document.getElementById('exBody');
      if (b) { const ps = [...b.children].filter(e => e.tagName === 'P'), words = b.textContent.trim().split(/\s+/).length;
        if (words > 40 && ps.length > 1) { ps.slice(1).forEach(p => p.hidden = true);
          const m = document.createElement('button'); m.className = 'gdMore'; m.textContent = ez('More \u25B8');
          m.onclick = () => { ps.forEach(p => p.hidden = false); m.remove(); }; b.appendChild(m); } }
      return r; };
  }
  const start = () => { if (!window.__game) return setTimeout(start, 400); ui(); tick(); setInterval(tick, 600); trimCards(); setTimeout(swapPrompt, 1800); };
  if (ROOMS[ROOM]) start();
  window.Guide = { get nudge() { return nudge; }, reset() { localStorage.removeItem(KEY); }, get found() { return [...found]; } };
})();
