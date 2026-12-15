// Intrigue layer: the night clock that carries across scenes, the 6 AM deadline and front page,
// the man in the grey coat, 30-second puzzles, informant notes, the cold open, interrogation pressure
// and the detective's rank. Saved in localStorage beside the casebook. window.Intrigue is the interface.
(() => {
  const C = window.CASE, KEY = 'bmcIntrigue1', $ = id => document.getElementById(id);
  const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js): t = plain text, h = HTML
  const S = Object.assign({ seen: [], mins: 0, sight: {}, marks: {}, thrown: {}, lies: [], notes: [], puzzles: {}, fails: {}, cold: false, caught: false, filed: null },
    JSON.parse(localStorage.getItem(KEY) || '{}'));
  let preview = false;   // a debug link's puzzle: nothing is saved
  const save = () => { if (!preview) localStorage.setItem(KEY, JSON.stringify(S)); };
  const sfx = (n, ...a) => window.BMCAudio && window.BMCAudio[n] && window.BMCAudio[n](...a);
  // 'open': who put Schrank up to it is argued, not marked (the teacher's reveal gives the history); 'graded': the game says who was right
  const VERDICT_MODE = 'open';
  const DEADLINE = 600;   // minutes after 8 PM: six in the morning
  const SUSPECTS = ['morgan', 'taft', 'baer', 'armour'];
  const NAMES = { morgan: 'J. P. Morgan', taft: 'President Taft', baer: 'George Baer', armour: 'J. Ogden Armour', schrank: 'John Schrank' };
  let hooks = { toast() {}, onTime() {}, jot: null, examine: null };
  const timeStr = m => { const h = (20 + Math.floor(m / 60)) % 24, mm = m % 60; return `${h % 12 || 12}:${String(mm).padStart(2, '0')} ${h >= 12 && h < 24 ? 'PM' : 'AM'}`; };

  // ---- invented clue: the rival reporter's notebook
  C.clues.rival_notebook = {
    kind: 'item', title: 'The rival reporter\'s notebook', kicker: 'Evidence · the man in the grey coat', icon: 'note', image: 'assets/intrigue/notebook.png',
    body: '<p>A rival reporter tailed the city\'s great men all night. His notebook for 8:10 PM, the minute of the shot:</p>'
      + '<p><b>Morgan</b>: the Pfister, on the long-distance telephone to New York.<br><b>Taft</b>: the Pfister, at the head of the banquet table.<br><b>Armour</b>: his packing-house office, signing the night\'s pay.<br><b>Baer</b>: the Gilpatrick lobby, hat in hand, nowhere near the door.<br>' + (VERDICT_MODE === 'open' ? '<b>Schrank</b>: on the sidewalk outside the Gilpatrick.</p><p>"I couldn\'t place any of them with Schrank tonight. But I couldn\'t rule it out, either."</p>' : '<b>Schrank</b>: alone on the sidewalk. Nobody spoke to him. Nobody went near him.</p>')
      + '<p class="src">Game addition: the grey-coated reporter and his notebook are invented.</p>',
    note: VERDICT_MODE === 'open' ? 'Rival\'s notebook: at 8:10 every one of the bosses was somewhere else. He could not place any of them with Schrank, or rule it out.' : 'Rival\'s notebook: at 8:10 every one of the bosses was somewhere else, and nobody went near Schrank.', tags: ['schrank', 'morgan', 'taft', 'baer', 'armour'],
  };

  // ---- styles
  const css = document.createElement('style');
  css.textContent = `
  .iq{position:fixed;inset:0;z-index:9000;display:none;align-items:center;justify-content:center;background:rgba(6,10,14,.82);font-family:'IM Fell English',Georgia,serif;color:#2a1f14}
  .iq.on{display:flex}
  .iqp{background:#efe4c8;border:3px solid #8a6a3a;box-shadow:0 10px 40px #000;padding:22px 28px;max-width:min(760px,92vw);max-height:92vh;overflow:auto;border-radius:4px}
  .iqp h2{margin:0 0 6px;font-family:'IM Fell English SC',Georgia,serif;font-size:28px}
  .iqp .k{font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:#7a5a2a}
  .iqp p{font-size:19px;line-height:1.4;margin:8px 0}
  .iqp button{font:inherit;font-size:18px;padding:6px 14px;margin:6px 6px 0 0;background:#2a1f14;color:#efe4c8;border:2px solid #b5874a;border-radius:3px;cursor:pointer}
  .iqp button.alt{background:#efe4c8;color:#2a1f14}
  .iqp input{font:inherit;font-size:20px;padding:4px 8px;border:2px solid #8a6a3a;background:#fbf5e4}
  .iqhint{color:#7a2a1a;font-style:italic}
  #iqDeadline{position:absolute;left:50%;transform:translateX(-50%);top:calc(var(--u)*-30);white-space:nowrap;font-size:calc(var(--u)*17);color:#e9b86a;text-shadow:0 1px 3px #000;letter-spacing:.04em}
  #iqFile{position:absolute;right:calc(var(--u)*28);top:calc(var(--u)*28);z-index:30;font-family:'IM Fell English SC',Georgia,serif;font-size:calc(var(--u)*24);padding:calc(var(--u)*8) calc(var(--u)*16);background:#2a1f14;color:#efe4c8;border:2px solid #b5874a;border-radius:4px;cursor:pointer;pointer-events:auto}
  .morse{font-family:Consolas,monospace;font-size:30px;letter-spacing:.15em;min-height:40px;color:#2a1f14}
  .mkey{display:grid;grid-template-columns:repeat(7,1fr);gap:2px 10px;font-family:Consolas,monospace;font-size:15px;margin:8px 0;background:#e3d6b8;padding:8px;border:1px dashed #8a6a3a}
  .dials{display:flex;gap:10px;margin:12px 0}.dial{display:flex;flex-direction:column;align-items:center;background:#2a1f14;color:#efe4c8;border-radius:6px;padding:4px 8px}
  .dial b{font-size:40px;font-family:Consolas,monospace;min-width:36px;text-align:center}.dial button{margin:0;padding:0 10px;font-size:16px}
  .tears{display:flex;gap:14px;align-items:center;flex-wrap:wrap}.tears svg{background:#fbf5e4;border:2px solid transparent;cursor:pointer}.tears svg:hover{border-color:#b5874a}
  .iqcold{position:fixed;inset:0;z-index:9500;background:#05080b;display:none;color:#efe4c8;font-family:'IM Fell English',Georgia,serif;overflow:hidden}
  .iqcold.on{display:block}.iqcold .st{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;opacity:0;transition:opacity 1.2s;text-align:center;padding:4vw}
  .iqcold .st.on{opacity:1}.iqcold .cap{font-size:2.4vw;max-width:70vw;line-height:1.35;text-shadow:0 2px 8px #000}
  .iqcold .flash{position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none}
  .iqcold .flash.go{animation:iqf 1.1s ease-out}@keyframes iqf{0%{opacity:1}100%{opacity:0}}
  .iqcold .skip{position:absolute;right:2vw;bottom:2vw;font:inherit;font-size:1.3vw;background:none;color:#cbb88f;border:1px solid #6a5a3a;padding:.4vw 1vw;cursor:pointer;z-index:2}
  .iqcold .arts{display:flex;gap:4vw;align-items:flex-end}.iqcold .art{width:24vw;background:#efe4c8;color:#2a1f14;padding:1vw;border:3px solid #8a6a3a;box-shadow:0 8px 30px #000;transform:rotate(-2deg)}
  .iqcold .art:nth-child(2){transform:rotate(2deg)}.iqcold .art img,.iqcold .art svg{width:100%;display:block}.iqcold .art p{font-size:1.2vw;margin:.6vw 0 0}
  .iqcold h1{font-family:'IM Fell English SC',Georgia,serif;font-size:6vw;margin:0;color:#e9b86a}
  .fp{background:#f4ecd6;color:#111;width:min(820px,94vw);padding:20px 30px 26px;font-family:Georgia,'Times New Roman',serif;border:1px solid #999;box-shadow:0 10px 40px #000}
  .fp .mast{font-family:'IM Fell English SC',Georgia,serif;font-size:52px;text-align:center;border-bottom:3px double #111;line-height:1.05}
  .fp .dl{display:flex;justify-content:space-between;font-size:13px;border-bottom:1px solid #111;padding:3px 0;margin-bottom:10px;text-transform:uppercase;letter-spacing:.05em}
  .fp .hl{font-family:'IM Fell English SC',Georgia,serif;font-size:40px;text-align:center;line-height:1.05;margin:6px 0}
  .fp .sub{font-size:20px;text-align:center;font-style:italic;margin-bottom:10px}
  .fp .cols{columns:2;column-gap:26px;column-rule:1px solid #999;font-size:15px;line-height:1.45;text-align:justify}
  .fp .by{font-variant:small-caps;font-weight:bold;margin-bottom:4px}
  .fp .q{font-style:italic;border-left:3px solid #111;padding-left:8px;margin:8px 0}
  .fp .rank{border:2px solid #111;padding:6px 10px;margin-top:12px;font-size:15px;break-inside:avoid}
  .fp .corr{border:2px solid #7a1a10;color:#7a1a10;padding:8px 10px;margin-top:12px;font-size:15px;background:#fbe9e2}
  @media print{body *{visibility:hidden!important}#iqAccuse,#iqAccuse *{visibility:visible!important}#iqAccuse{position:absolute;inset:0;background:#fff;display:block}.fp{box-shadow:none;border:0;width:100%}.noprint{display:none!important}}`;
  document.head.appendChild(css);

  const overlay = id => { let o = $(id); if (!o) { o = document.createElement('div'); o.id = id; o.className = 'iq'; document.body.appendChild(o);
    for (const t of ['pointerdown', 'keydown']) o.addEventListener(t, e => e.stopPropagation()); } return o; };
  const close = id => { const o = $(id); if (o) o.classList.remove('on'); };
  const anyOpen = () => !!document.querySelector('.iq.on, .iqcold.on');

  // ---- clock
  function add(m) {
    if (window.Opening && m > 0) m = Math.round(m * Opening.paceMul / 5) * 5;   // the teacher's class-length setting
    const before = S.mins; S.mins = Math.min(DEADLINE, S.mins + m); save();
    hooks.onTime();
    if (Math.floor(S.mins / 60) > Math.floor(before / 60)) setTimeout(informant, 900);
    if (S.mins >= DEADLINE && before < DEADLINE) setTimeout(() => { hooks.toast('Six o\'clock. The presses are rolling: Walt needs your report now.'); setTimeout(() => accuse(true), 1600); }, 600);
  }

  // ---- informant notes: once per game hour, pointing at a lie-breaker the pair has not found
  const TIPS = [
    ['porter_log', 'Ask Baer where he was at 7:40.'],
    ['telegram', 'A telegram about George Perkins came over the wire tonight. The operator at the newspaper copied it.'],
    ['program', 'Taft calls the Colonel his old friend. Read tonight\'s banquet program at the Pfister.'],
    ['company_letter', 'Armour keeps a letter in his office desk he never meant anyone to see.'],
    ['bill', 'The motorman knows more than he said. Look for a trampled paper by the curb.'],
  ];
  function informant() {
    const has = id => window.Casebook && Casebook.has(id);
    let tip = TIPS.find(([id]) => !has(id) && !S.notes.includes(id));
    if (!tip && !S.caught && !S.notes.includes('grey')) tip = ['grey', 'You are not the only one asking questions tonight. Mind the man in the grey coat. He keeps a notebook.'];
    if (!tip) return;
    S.notes.push(tip[0]); save();
    for (let k = 0; k < 14; k++) setTimeout(() => sfx('tick'), k * 70 + (k % 3) * 60);
    const o = overlay('iqNote');
    const art = tip[0] === 'porter_log' ? '<img src="assets/intrigue/note_740.png" alt="A crumpled note: Ask Baer where he was at 7:40" style="width:100%;display:block;margin:10px 0">' + (window.Easy ? Easy.doc('assets/intrigue/note_740.png') : '') : `<p style="font-size:26px;font-style:italic;margin:16px 0;transform:rotate(-1.5deg)">“${tip[1]}”</p>`;
    o.innerHTML = ezh(`<div class="iqp" style="max-width:560px;background:#f3ecd9"><div class="k">An anonymous note, slipped under the door</div>${art}<p style="text-align:right">— a friend</p>
      <button>Pocket the note</button></div>`);
    o.querySelector('button').onclick = () => { close('iqNote'); if (hooks.jot) hooks.jot('tip_' + tip[0], 'Anonymous note: ' + tip[1], []); };
    o.classList.add('on');
  }

  // ---- interrogation pressure
  const SHARP = [null, 'He frowns. "I don\'t see what that has to do with me."', '"You are wasting my evening, Detective. Show me something that matters, or go."',
    '"That is enough. Get out, and do not come back until you have something real."'];
  function wrong(who) {
    if (!SUSPECTS.includes(who)) return null;
    S.marks[who] = (S.marks[who] || 0) + 1;
    let text = SHARP[Math.min(3, S.marks[who])], out = false;
    if (S.marks[who] >= 3) { S.thrown[who] = S.mins + 60; S.marks[who] = 0; out = true; }
    save(); return { text, out };
  }
  function caught(who) { if (!S.lies.includes(who)) { S.lies.push(who); save(); } }
  const marks = who => S.marks[who] || 0;
  const thrownUntil = who => (S.thrown[who] || 0) > S.mins ? S.thrown[who] : 0;

  // ---- grey coat sightings
  const PLACE = { street: 'under a lamp across Third Street', lobby: 'up on the gallery', station: 'in the station doorway', packing: 'up on the catwalk', pfister: 'at the gallery rail',
    depot: 'in the steam by the far track', news: 'at the top of the press-room stairs' };
  function sight(scene) {
    if (S.sight[scene]) return; S.sight[scene] = true; save();
    const n = Object.keys(S.sight).length;
    if (hooks.jot) hooks.jot('grey_' + scene, n === 1 ? `A man in a grey coat, watching ${PLACE[scene]}. He slipped away when I came near.` : `Grey coat again, ${PLACE[scene]}. That is ${n} times tonight. Who is he?`, []);
    hooks.toast(n === 1 ? 'Someone in a grey coat was watching you.' : 'The man in the grey coat, again.');
  }
  const sightings = () => Object.keys(S.sight).length;
  function catchGrey() {
    const o = overlay('iqGrey');
    o.innerHTML = ezh(`<div class="iqp" style="display:flex;gap:20px;align-items:flex-start"><img src="assets/intrigue/greycoat_portrait.png" onerror="this.remove()" style="width:200px;border:2px solid #8a6a3a">
      <div><div class="k">The man in the grey coat</div><h2>Caught, at last</h2>
      <p>"All right, all right, you have me. Frank Dunne, of the <i>Evening Wire</i>. My editor put me on the big men the minute the Colonel came to town. Morgan, Taft, Baer, Armour: I have been on their heels all night."</p>
      <p>"You want to know who sent the gun? Here. Read it yourself. Just leave my name out of your paper."</p>
      <button>Take his notebook</button></div></div>`);
    o.querySelector('button').onclick = () => { close('iqGrey'); S.caught = true; save(); if (hooks.examine) hooks.examine('rival_notebook'); };
    o.classList.add('on');
  }

  // ---- 30-second puzzles that stand between the player and four clues
  const fails = id => S.fails[id] || 0;
  function attempt(id, ok, done, box) {
    if (ok) { S.puzzles[id] = true; save(); sfx('chime'); close('iqPuz'); done(); return; }
    S.fails[id] = fails(id) + 1; save(); sfx('thump');
    const f = fails(id), P = PUZ[id];
    box.querySelector('.iqhint').textContent = ez(f >= 2 && hintsOn() ? 'Hint: ' + P.hint : 'Not quite. Try again.');
    if (f >= 4) box.querySelector('.skipb').hidden = false;
  }
  const MORSE = { A: '.-', B: '-...', C: '-.-.', D: '-..', E: '.', F: '..-.', G: '--.', H: '....', I: '..', J: '.---', K: '-.-', L: '.-..', M: '--', N: '-.', O: '---', P: '.--.', Q: '--.-', R: '.-.', S: '...', T: '-', U: '..-', V: '...-', W: '.--', X: '-..-', Y: '-.--', Z: '--..' };
  const tear = (pts, flip) => `<svg width="120" height="150" viewBox="0 0 120 150"><path d="${flip ? 'M120 0 L' + pts.map(([x, y]) => `${x} ${y}`).join(' L') + ' L120 150 Z' : 'M0 0 L' + pts.map(([x, y]) => `${x} ${y}`).join(' L') + ' L0 150 Z'}" fill="#efe2c2" stroke="#3a2a1a" stroke-width="2"/>${flip ? '<path d="M70 30 L110 30 M70 45 L105 45 M72 60 L110 60" stroke="#2c3a6a" stroke-width="2"/>' : '<path d="M10 30 L50 30 M10 45 L46 45 M10 60 L52 60" stroke="#2c3a6a" stroke-width="2"/>'}</svg>`;
  const EDGES = [[[60, 0], [52, 20], [66, 38], [48, 60], [62, 82], [50, 104], [64, 126], [56, 150]],
    [[60, 0], [68, 22], [50, 44], [64, 66], [46, 88], [66, 110], [52, 132], [60, 150]],
    [[60, 0], [48, 26], [58, 52], [70, 76], [52, 98], [60, 122], [68, 150]]];
  const optional = id => !!(window.Opening && Opening.optionalPuzzles.includes(id));
  const hintsOn = () => !window.Opening || Opening.hints;
  const PUZ = {
    telegram: { title: 'The wire is still live', hint: 'Count the marks between the gaps. P is .--.  and the word is a man\'s surname.',
      html: () => `<p>Nora taps the sounder. "The Perkins wire came in on this line. Read the name back to me and I'll fetch you my copy."</p>
        <div style="display:flex;gap:18px;align-items:center"><div style="position:relative;width:300px;flex:none"><img src="assets/puzzles/sounder.png" alt="A brass telegraph sounder and a black key" style="width:300px;display:block"><img id="mbar" src="assets/puzzles/sounder_bar.png" alt="" style="position:absolute;left:138px;top:65px;width:76px;transition:transform 40ms;transform-origin:0 50%"></div>
        <div><div class="morse" id="mz">.--. . .-. -.- .. -. ...</div><button class="alt" id="mplay">Play it on the sounder</button></div></div>
        <div class="mkey">${Object.entries(MORSE).map(([k, v]) => `<span><b>${k}</b> ${v}</span>`).join('')}</div>
        <p>The word: <input id="mans" maxlength="12" autocomplete="off"> <button id="mgo">Read it back</button></p>`,
      wire(box, done) { const bar = box.querySelector('#mbar'), clack = (ms) => { sfx('tick'); bar.style.transform = 'translateY(3px) rotate(2deg)'; setTimeout(() => bar.style.transform = '', ms); };
        box.querySelector('#mplay').onclick = () => { let t = 0; for (const ch of '.--. . .-. -.- .. -. ...') { setTimeout(() => ch !== ' ' && clack(ch === '-' ? 210 : 80), t); t += ch === '-' ? 300 : ch === '.' ? 130 : 260; } };
        const go = () => attempt('telegram', box.querySelector('#mans').value.trim().toUpperCase() === 'PERKINS', done, box);
        box.querySelector('#mgo').onclick = go; box.querySelector('#mans').onkeydown = e => { if (e.key === 'Enter') go(); }; } },
    register: { title: 'A torn page in the register', hint: 'The two edges must lock together: every point on the left fits a notch on the right.',
      html: () => `<p>Half a page has been torn out of tonight's register and stuffed behind the cover. Which torn half fits it?</p>
        <div class="tears" style="align-items:flex-start;background:#2e241a;padding:12px;border-radius:4px;gap:12px"><img src="assets/puzzles/register_left.png" alt="The torn page left in the register" style="height:250px"><span style="font-size:26px;align-self:center;color:#efe4c8">+</span>${[2, 0, 1].map((k, j) => `<span data-k="${k}" role="button" tabindex="0" aria-label="Torn piece ${j + 1}" style="cursor:pointer;padding:4px;border:2px solid transparent"><img src="assets/puzzles/register_right_${k}.png" alt="" style="height:250px;display:block"></span>`).join('')}</div>`,
      wire(box, done) { box.querySelectorAll('[data-k]').forEach(s => s.onclick = () => attempt('register', s.dataset.k === '0', done, box)); } },
    certificate: { title: 'Morgan\'s locked case', hint: 'Morgan lost his great railroad trust in court. A clipping on the newsroom wall gives the year.',
      html: () => `<p>A slim leather despatch case on the low table by the fire, locked with four brass number wheels. Morgan watches you closely.</p>
        <div style="display:flex;gap:16px;align-items:center"><img src="assets/puzzles/case.png" alt="Morgan's leather despatch case" style="width:200px;flex:none">
        <div style="position:relative;width:420px;height:319px;flex:none;background:url(assets/puzzles/case_lock_zoom.png) 0 0/420px 319px">
        ${[0, 1, 2, 3].map(k => { const x = [164, 197, 231, 266][k]; return `<button data-u="${k}" aria-label="Wheel ${k + 1} up" style="position:absolute;left:${x - 15}px;top:146px;width:30px;height:30px;padding:0;font-size:14px">▲</button><b id="dg${k}" style="position:absolute;left:${x - 14}px;top:193px;width:28px;height:44px;line-height:44px;text-align:center;font:700 26px Georgia,serif;color:#2a1a08;background:linear-gradient(#8a6a2a,#e8c873 35%,#f6dd94 50%,#c9a24e 65%,#6e5020);border-radius:4px;box-shadow:inset 0 0 0 1px #4a3410">0</b><button data-d="${k}" aria-label="Wheel ${k + 1} down" style="position:absolute;left:${x - 15}px;top:244px;width:30px;height:30px;padding:0;font-size:14px">▼</button>`; }).join('')}</div></div><button id="dgo">Try the lock</button>`,
      wire(box, done) { const v = [1, 9, 0, 0];
        const show = () => v.forEach((d, k) => box.querySelector('#dg' + k).textContent = d); show();
        box.querySelectorAll('[data-u]').forEach(b => b.onclick = () => { v[b.dataset.u] = (v[b.dataset.u] + 1) % 10; sfx('tick'); show(); });
        box.querySelectorAll('[data-d]').forEach(b => b.onclick = () => { v[b.dataset.d] = (v[b.dataset.d] + 9) % 10; sfx('tick'); show(); });
        box.querySelector('#dgo').onclick = () => attempt('certificate', v.join('') === '1904', done, box); } },
    porter_log: { title: 'A smudged line in the porter\'s log', hint: 'The train came in at 7:10. Add the half hour, then set the board.',
      html: () => `<div style="display:flex;gap:18px;align-items:flex-start"><img src="assets/puzzles/porter_log.png" alt="The porter's log page, a coal smudge over the time Mr. Baer went out" style="width:250px;flex:none"><div>
        <p>Coal dust has smeared the line you need. The porter's log only says: <i>"Mr. Baer left the car half an hour after we came in."</i></p>
        <p>The arrival board says: <b>READING SPECIAL ... ARRIVED 7:10</b>. Set the time Baer left:</p>
        <div class="dials"><div class="dial"><button data-h="1">▲</button><b id="bh">7</b><button data-h="-1">▼</button></div><b style="font-size:40px;align-self:center">:</b>
        <div class="dial"><button data-m="10">▲</button><b id="bm">00</b><button data-m="-10">▼</button></div></div><button id="bgo">Wipe the line clean</button></div></div>`,
      wire(box, done) { let h = 7, m = 0; const show = () => { box.querySelector('#bh').textContent = h; box.querySelector('#bm').textContent = String(m).padStart(2, '0'); };
        box.querySelectorAll('[data-h]').forEach(b => b.onclick = () => { h = ((h - 1 + +b.dataset.h + 12) % 12) + 1; sfx('tick'); show(); });
        box.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { m = (m + +b.dataset.m + 60) % 60; sfx('tick'); show(); });
        box.querySelector('#bgo').onclick = () => attempt('porter_log', h === 7 && m === 40, done, box); } },
  };
  function puzzle(id, done, demo) {
    const P = PUZ[id]; if (!P || (S.puzzles[id] && !demo)) return false;
    if (demo) { preview = true; S.fails[id] = demo.miss || 0; }
    const o = overlay('iqPuz');
    o.innerHTML = ezh(`<div class="iqp"><div class="k">A thirty-second puzzle</div><h2>${P.title}</h2>${P.html()}<p class="iqhint">${fails(id) >= 2 && hintsOn() ? 'Hint: ' + P.hint : ''}</p>
      <button class="alt" id="pz_close">Not now</button><button class="alt skipb" ${fails(id) >= 4 || optional(id) ? '' : 'hidden'}>${optional(id) ? 'Skip it (optional today)' : 'Skip it (costs an hour)'}</button></div>`);
    if (window.Easy && id === 'porter_log') o.querySelector('#bgo').insertAdjacentHTML('afterend', Easy.doc('assets/puzzles/porter_log.png'));
    const box = o.firstChild; P.wire(box, done);
    box.querySelector('#pz_close').onclick = () => close('iqPuz');
    box.querySelector('.skipb').onclick = () => { S.puzzles[id] = true; save(); close('iqPuz'); if (!demo && !optional(id)) add(60); done(); };
    o.classList.add('on'); return true;
  }

  // ---- cold open
  const SPEECH_SVG = '<svg viewBox="0 0 200 150"><rect x="20" y="15" width="160" height="120" fill="#f1e8d0" stroke="#3a2a1a" stroke-width="3"/><path d="M20 75 H180" stroke="#b9a984" stroke-width="2"/>' + Array.from({ length: 9 }, (_, k) => `<path d="M34 ${28 + k * 11} H${150 - (k % 3) * 18}" stroke="#4a4a5a" stroke-width="2.5"/>`).join('') + '<circle cx="118" cy="62" r="6" fill="#1a1010"/><circle cx="118" cy="62" r="11" fill="none" stroke="#6a3a20" stroke-width="2"/></svg>';
  const CASE_SVG = '<svg viewBox="0 0 200 150"><rect x="30" y="50" width="140" height="56" rx="28" fill="#7d8790" stroke="#141010" stroke-width="4"/><path d="M45 66 H155" stroke="#c9d2d8" stroke-width="3"/><path d="M118 52 C110 72 114 90 128 104" stroke="#141010" stroke-width="5" fill="none"/></svg>';
  const artImg = (src, svg, alt) => `<img src="${src}" alt="${alt}" onerror="this.outerHTML=decodeURIComponent('${encodeURIComponent(svg)}')">`;
  function coldOpen(done) {
    let o = $('iqCold');
    if (!o) { o = document.createElement('div'); o.id = 'iqCold'; o.className = 'iqcold'; document.body.appendChild(o); for (const t of ['pointerdown', 'keydown']) o.addEventListener(t, e => e.stopPropagation()); }
    o.innerHTML = ezh(`<div class="st" id="c1" style="background:radial-gradient(ellipse at 50% 30%,#3a2c18 0,#0b0d10 60%)"><svg viewBox="0 0 400 140" style="width:70vw;position:absolute;bottom:0">
        ${Array.from({ length: 26 }, (_, k) => { const x = 8 + k * 15.5, h = 60 + ((k * 37) % 25); return `<path d="M${x} 140 V${140 - h + 18} a9 9 0 1 1 1 0 Z" fill="#050608"/><circle cx="${x + 0.5}" cy="${140 - h + 8}" r="8" fill="#050608"/>`; }).join('')}
        <rect x="186" y="60" width="28" height="80" fill="#08090b"/><circle cx="200" cy="50" r="12" fill="#08090b"/><path d="M188 48 h24 l-4 -10 h-16 z" fill="#08090b"/></svg>
        <div class="cap" style="position:relative;top:-14vh">Milwaukee. Monday, October 14, 1912. Ten past eight at night.<br><span style="font-size:1.8vw;color:#cbb88f">Colonel Theodore Roosevelt steps out of the Hotel Gilpatrick to give a speech.</span></div></div>
      <div class="flash" id="cflash"></div>
      <div class="st" id="c2"><div class="cap">The crowd goes quiet. He staggers, and does not fall.<br><br><i style="font-size:3vw;color:#e9b86a">"It takes more than that to kill a Bull Moose."</i></div></div>
      <div class="st" id="c3"><div class="arts"><div class="art">${artImg('assets/intrigue/speech.png', SPEECH_SVG, 'The folded speech with the bullet hole')}<p>His speech: fifty pages, folded double in his coat. The bullet went straight through. (The words on it are a typed recreation of how he opened that night.)</p></div>
        <div class="art">${artImg('assets/intrigue/spectacle_case.png', CASE_SVG, 'The steel spectacle case')}<p>His steel spectacle case, in the same pocket. The bullet went through it too.</p></div></div>
        <div class="cap" style="font-size:1.6vw;margin-top:2vw;color:#cbb88f">These are real. Together they slowed the bullet, and Roosevelt spoke for over an hour with it in his chest.</div></div>
      <div class="st" id="c4"><div class="cap"><span style="font-size:1.5vw;color:#cbb88f">WALT KESSLER, NIGHT EDITOR</span><br>"The morning edition goes to press at six.<br>Whatever name you give me goes on the front page."</div></div>
      <div class="st" id="c4w">${window.Stakes ? Stakes.WIRE_STAGE : ''}</div>
      <div class="st" id="c5"><h1>The Bull Moose Case</h1><div class="cap" style="margin-top:2vw">Who, if anyone, sent the gun?</div><button class="skip" style="position:static;margin-top:3vw;font-size:1.8vw" id="cbegin">Begin</button></div>
      <button class="skip" id="cskip">Skip ▸</button>`);
    if (window.Easy) o.querySelector('#c3 .art p').insertAdjacentHTML('afterend', Easy.doc('assets/intrigue/speech.png'));
    o.classList.add('on');
    const T = [], at = (ms, f) => T.push(setTimeout(f, ms)), on = id => { o.querySelectorAll('.st').forEach(s => s.classList.toggle('on', s.id === id)); };
    const finish = () => { T.forEach(clearTimeout); o.classList.remove('on'); S.cold = true; save(); done && done(); };
    on('c1');
    at(6500, () => { o.querySelector('#cflash').classList.add('go'); sfx('thump'); on(null); });
    at(7600, () => on('c2')); at(14000, () => on('c3')); at(27000, () => on('c4')); if (window.Stakes) { at(34000, () => on('c4w')); at(45000, () => on('c5')); } else at(36000, () => on('c5'));
    o.querySelector('#cskip').onclick = finish; o.querySelector('#cbegin').onclick = finish;
  }

  // ---- rank and the front page
  const KEY_CLUES = ['bill', 'porter_log', 'telegram', 'program', 'company_letter', 'rival_notebook'];
  // does the pair's notepad back their pick? motive, means and opportunity each hold a note about that suspect
  // (for "acted alone", notes about Schrank), and the evidence they cite is about him too
  function support() {
    const F = S.filed; if (!F || !window.Casebook) return { cols: 0, cited: false, score: 0 };
    const tag = F.who === 'alone' ? 'schrank' : F.who, notes = Casebook.notes || [], cols = Casebook.cols || {};
    const about = id => { const n = notes.find(x => x.id === id); return !!(n && (n.tags || []).includes(tag)); };
    const filled = ['motive', 'means', 'opp'].filter(k => (cols[k] || []).some(about)).length;
    const cited = !!(C.clues[F.ev] && (C.clues[F.ev].tags || []).includes(tag));
    return { cols: filled, cited, score: filled + (cited ? 1 : 0) + (filled === 3 ? 1 : 0) };
  }
  function rank() {
    const lies = S.lies.filter(w => w !== 'otto').length + (S.lies.includes('otto') ? 1 : 0);
    const found = KEY_CLUES.filter(id => window.Casebook && Casebook.has(id)).length;
    const sup = support();
    const pts = (window.Interview ? Interview.rankPts() : 0) + lies * 2 + found + (VERDICT_MODE === 'open' ? sup.score : (S.filed && S.filed.who === 'alone' ? 3 : 0));
    const allPts = pts + (window.Stakes ? Stakes.rankPts() : 0), TIERS = ['Rookie', 'Detective Sergeant', 'Chief Detective'];
    let tier = allPts >= 12 ? 2 : allPts >= 6 ? 1 : 0; const wire = wirePrinted(), dropped = wire && tier > 0; if (wire) tier = Math.max(0, tier - 1);   // the Wire beat you: down a tier
    if (window.Score) return { lies, found, pts: allPts, sup, wire, dropped: false, board: window.Stakes ? Stakes.solved() : 0, title: Score.tier(Score.total()), score: Score.total() };
    return { lies, found, pts: allPts, sup, wire, dropped, board: window.Stakes ? Stakes.solved() : 0, title: TIERS[tier] };
  }
  // the rival Evening Wire prints "MORGAN BEHIND SHOT" at six unless the pair filed first, with evidence
  const wirePrinted = () => !!(window.Stakes && S.filed && (S.filed.late || !S.filed.ev));
  function accuse(forced) {
    const bag = window.Casebook ? Casebook.bag : [];
    const o = overlay('iqAccuse');
    o.innerHTML = ezh(`<div class="iqp"><div class="k">${forced ? 'Six o\'clock. The presses are rolling.' : 'Filing your story'}</div><h2>Walt wants a name</h2>
      <p>“Who sent the gun? Make it good. It goes on the front page.”</p>
      <p><b>Your answer:</b><br>${[['alone', 'Nobody. Schrank acted alone.'], ...SUSPECTS.map(s => [s, NAMES[s] + ' sent him.'])].map(([v, t], k) => `<label style="display:block;font-size:19px"><input type="radio" name="who" value="${v}" ${k ? '' : 'checked'}> ${t}</label>`).join('')}</p>
      <p><b>Your best evidence:</b><br><select id="iqEv" style="font:inherit;font-size:18px;max-width:100%">${bag.length ? bag.map(id => `<option value="${id}">${C.clues[id] ? C.clues[id].title : id}</option>`).join('') : '<option value="">(your bag is empty)</option>'}</select></p>
      <p><b>Signed:</b> ${window.Opening ? Opening.byline : 'the Star\'s hired detectives'}, for the <i>Morning Star</i></p>
      <button id="iqGo">Send it to the press room</button>${forced ? '' : '<button class="alt" id="iqBack">Keep investigating</button>'}</div>`);
    o.querySelector('#iqGo').onclick = () => { S.filed = { who: o.querySelector('input[name=who]:checked').value, ev: o.querySelector('#iqEv').value, names: window.Opening ? Opening.byline : 'the Star\'s hired detectives', late: !!forced, at: S.mins }; save(); if (window.PressRoll) { close('iqAccuse'); PressRoll(frontPage); } else frontPage(); };
    if (!forced) o.querySelector('#iqBack').onclick = () => close('iqAccuse');
    o.classList.add('on');
  }
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  function frontPage() {
    const F = S.filed, alone = F.who === 'alone', right = alone, R = rank(), ev = C.clues[F.ev], OPEN = VERDICT_MODE === 'open';
    const quote = ev ? ez(ev.note || ev.title).replace(/^[^:]*:\s*/, '') : 'Our reporters have their sources.';
    const name = NAMES[F.who];
    let hl = right ? 'COLONEL SHOT, SPEAKS ANYWAY; GUNMAN ACTED ALONE' : `${name.toUpperCase()} SENT THE GUNMAN, SAYS THIS PAPER`;
    let sub = right ? 'No baron sent Schrank, the Star\'s hired detectives find after a night on the trail' : `The Star\'s hired detectives name the man behind last night\'s shot`;
    let body = right
      ? `Colonel Roosevelt was shot outside the Hotel Gilpatrick at ten past eight last night and, with the bullet still in him, went on to speak for over an hour. Detectives hired by this paper spent the night questioning the great men the Colonel has made his enemies: the banker, the railroad man, the meatpacker and the President himself. Each had reasons to dislike him, and each was caught keeping something back. None of them sent the gun. John Schrank, a New York saloonkeeper, followed the Colonel from city to city on his own.`
      : `Colonel Roosevelt was shot outside the Hotel Gilpatrick at ten past eight last night and, with the bullet still in him, went on to speak for over an hour. This paper can now report that ${name} stood behind the attack. ${name} had good reason to hate the Colonel, and the detectives this paper hired say the evidence points his way.`;
    if (OPEN && alone) { hl = 'COLONEL SHOT, SPEAKS ANYWAY; GUNMAN ACTED ALONE, STAR FINDS'; sub = 'No one put Schrank up to it, the Star\'s detectives conclude after a night on the trail'; }
    if (OPEN && !alone) {
      hl = `${name.toUpperCase()} BEHIND LAST NIGHT'S SHOT, STAR'S DETECTIVES SAY`; sub = `After a night on the trail, the Star\'s detectives say the gunman did not act alone`;
      body = `Colonel Roosevelt was shot outside the Hotel Gilpatrick at ten past eight last night and, with the bullet still in him, went on to speak for over an hour. Detectives hired by this paper spent the night questioning the great men the Colonel has made his enemies. They conclude that ${name} put the gunman up to it, and they lay out their evidence below.`;
    }
    const o = overlay('iqAccuse');
    o.innerHTML = ezh(`<div style="display:flex;flex-direction:column;align-items:center;gap:10px;max-height:96vh;overflow:auto;padding:10px"><div class="fp">
      <img src="assets/intrigue/masthead.jpg" alt="The Milwaukee Morning Star, Tuesday, October 15, 1912" style="width:100%;display:block">
      <div class="dl"><span>Six O'Clock Extra</span><span>Milwaukee, Wis.</span><span>One Cent</span></div>
      <div class="hl">${hl}</div><div class="sub">${sub}</div>
      <div class="cols"><div class="by">${window.Opening && Opening.badge ? `<span style="display:inline-block;width:34px;vertical-align:middle;margin-right:6px">${Opening.badgeSVG(Opening.badge)}</span>` : ''}Investigation by ${esc(F.names)}, for the <i>Morning Star</i></div><p>${body}</p>
        <div class="q">“${esc(quote)}”<br><small>— from the evidence</small></div>
        <p>${right || OPEN ? 'Schrank told police that the ghost of President McKinley came to him in a dream and told him to avenge his death. He is held at the Central Police Station.' : 'A spokesman for ' + name + ' could not be reached at this hour.'}</p>
        <div class="rank"><b>Case file: ${R.title}</b>${R.score !== undefined ? ` &middot; Detective Score ${R.score.toLocaleString()}${R.wire ? ' (the Wire printed first: -150)' : ''}` : ''}${R.score === undefined && R.wire ? (R.title === 'Rookie' && !R.dropped ? ' (the Wire printed first)' : ' (down a tier: the Wire printed first)') : ''}<br>${window.Stakes ? `Case board solved: ${R.board} of 5<br>` : ''}Lies caught: ${R.lies} of 5 &middot; Key evidence found: ${R.found} of ${KEY_CLUES.length}<br>${OPEN ? `Case backed in your notepad: ${R.sup.cols} of 3 (motive, means, opportunity)${R.sup.cited ? ', and your evidence fits your answer' : ''}<br>` : ''}Time filed: ${timeStr(S.mins)}</div></div>
      ${right || OPEN ? '' : `<div class="corr"><b>CORRECTION, the next day.</b> The <i>Star</i> had to take it back. Nothing tied ${name} to the shooting. John Schrank acted alone; he said a dream had sent him. A court later found him insane, and he spent the rest of his life in a Wisconsin state hospital.</div>`}
      <p style="font-size:12px;margin-top:12px;color:#555">The Milwaukee Morning Star, Walt Kessler, Nora Brennan and the man in the grey coat are invented for this game. The shooting, the speech, the spectacle case and Schrank are real.</p></div>
      ${window.Stakes ? (R.wire ? `<div class="fp noprint" style="margin-top:14px;background:#efe2a8;border:3px solid #7a1a10">
        <div style="text-align:center;font:700 13px Georgia;letter-spacing:.2em">THE EVENING WIRE &middot; SIX O'CLOCK EXTRA</div>
        <div class="hl" style="color:#7a1a10;font-size:46px">MORGAN BEHIND SHOT</div>
        <svg viewBox="0 0 400 90" style="width:100%;display:block;background:#2a2218">${Array.from({ length: 34 }, (_, k) => { const x = 6 + k * 11.6, h = 34 + ((k * 29) % 18); return `<circle cx="${x}" cy="${90 - h}" r="5.5" fill="#0d0a07"/><rect x="${x - 6}" y="${90 - h + 4}" width="12" height="${h}" fill="#0d0a07"/>${k % 5 === 2 ? `<path d="M${x} ${90 - h - 2} l2 -16" stroke="#0d0a07" stroke-width="2.5"/>` : ''}`; }).join('')}
          <rect x="150" y="4" width="100" height="16" fill="#c9a05a"/><text x="200" y="16" font-size="10" text-anchor="middle" font-family="Georgia" fill="#2a1f14">THE PFISTER HOTEL</text></svg>
        <p style="font-size:15px;line-height:1.45;margin:8px 0 0">The <i>Wire</i> hit the street first. By seven a crowd was shouting for Morgan outside the Pfister, over a story with no evidence behind it. That is yellow journalism: a screaming headline over thin facts, printed before anyone checks. It can smear a man before the truth is out of bed. ${S.filed.late ? 'Your findings ran too, an hour behind it.' : 'Your findings ran too, but without evidence it could not stop theirs.'}</p></div>`
        : `<div class="noprint" style="margin-top:12px;background:#efe4c8;border:2px dashed #2f6a2a;padding:8px 14px;font:16px Georgia;color:#2f6a2a;max-width:820px"><b>SPIKED.</b> The <i>Evening Wire</i>'s "MORGAN BEHIND SHOT" never ran: the <i>Star</i> beat it to the street with evidence, and Dunne's editor pulled it.</div>`) : ''}
      <div class="noprint" style="position:sticky;bottom:0;padding:8px 12px;background:rgba(20,14,10,.88);border-radius:8px;box-shadow:0 -4px 14px rgba(0,0,0,.35)"><button onclick="print()" style="font:18px Georgia;padding:6px 14px">Print this front page</button> <button id="iqClose" style="font:18px Georgia;padding:6px 14px">Close</button></div></div>`);
    o.querySelector('#iqClose').onclick = () => { close('iqAccuse'); if (window.Score) Score.results(true); };
    if (window.Score) { const b = document.createElement('button'); b.textContent = ez('Your Detective Score'); b.style.cssText = 'font:18px Georgia;padding:6px 14px;margin-left:6px'; b.onclick = () => Score.results(true); o.querySelector('#iqClose').after(b); }
    o.classList.add('on'); sfx('thump');
  }

  // ---- HUD: the deadline under the clock and the file-your-story button
  function hud() {
    const clock = $('clock'); if (clock && !$('iqDeadline')) { const d = document.createElement('div'); d.id = 'iqDeadline'; d.textContent = ez('Presses roll 6:00 AM'); clock.appendChild(d); }
    if (!$('iqFile')) { const b = document.createElement('button'); b.id = 'iqFile'; b.className = 'hud'; b.textContent = ez('File your report');
      b.onclick = e => { e.stopPropagation(); accuse(false); }; b.addEventListener('pointerdown', e => e.stopPropagation()); ($('stage') || document.body).appendChild(b); }
  }

  function first(id) { if (S.seen.includes(id)) return false; S.seen.push(id); save(); return true; }
  function init(h) { hooks = Object.assign(hooks, h); hud(); }
  window.Intrigue = { VERDICT_MODE, support, init, add, first, get mins() { return S.mins; }, timeStr, DEADLINE, puzzle, coldOpen, get coldDone() { return S.cold; }, markCold() { S.cold = true; save(); }, sight, sightings, get caught() { return S.caught; }, get filed() { return S.filed ? Object.assign({}, S.filed) : null; }, get lies() { return S.lies.slice(); },
    catchGrey, wrong, lie: caught, marks, thrownUntil, accuse, frontPage, rank, informant, anyOpen, SUSPECTS,
    reset() { localStorage.removeItem(KEY); } };
})();
