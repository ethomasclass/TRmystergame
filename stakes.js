// Stakes: why the night matters even though no baron sent the gun.
// An unsigned wire ("THE JOB IS NOT FINISHED") makes the Colonel's 6 AM train the deadline; the Evening Wire's
// proof of "MORGAN BEHIND SHOT" waits to run at six; a case board (Morgan, Baer, Armour, Taft, Schrank) is
// stamped CLEARED / SUSPECT / OPEN from what the pair has found. The wire turns out to be a crank. The verdict stays open.
(function () {
  const C = window.CASE, KEY = 'bmcStakes1', $ = id => document.getElementById(id);
  const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js): t = plain text, h = HTML
  const S = Object.assign({ heard: [], policy: [], seen: [], board: {}, crank: false, aha: false }, JSON.parse(localStorage.getItem(KEY) || '{}'));
  const save = () => localStorage.setItem(KEY, JSON.stringify(S));
  const WHO = ['morgan', 'baer', 'armour', 'taft', 'schrank'];
  const NAME = { morgan: 'J. P. Morgan', baer: 'George F. Baer', armour: 'J. Ogden Armour', taft: 'William H. Taft', schrank: 'John Schrank' };
  const ROLE = { morgan: 'Banker', baer: 'Coal and railroads', armour: 'Meat packer', taft: 'The President', schrank: 'The gunman, in the cells' };
  const PORTRAITS = 'assets/dialog/ink/';

  // ---- new evidence: the rival paper's proof, and the traced wire
  C.clues.wire_proof = {
    kind: 'item', title: 'A proof of tomorrow\'s Evening Wire', kicker: 'Evidence · the rival paper', icon: 'paper',
    body: '<div style="background:#f3ecd2;border:2px solid #2a1f14;padding:10px 14px;margin:4px 0 10px;font-family:Georgia,serif;text-align:center">'
      + '<div style="font:700 13px Georgia;letter-spacing:.2em">THE EVENING WIRE &middot; SIX O\'CLOCK EXTRA &middot; ONE CENT</div>'
      + '<div style="font:900 34px/1 \'IM Fell English SC\',Georgia,serif;margin:6px 0;color:#7a1a10">MORGAN BEHIND SHOT</div>'
      + '<div style="font-style:italic;font-size:15px">Wall Street king "wanted Colonel silenced," say friends of the Wire</div></div>'
      + '<p>A wet proof, smuggled out of the <i>Wire</i>\'s pressroom by one of Nora\'s delivery boys. No names, no evidence.</p>'
      + '<p>Walt: "Dunne\'s paper runs this at six. Beat them to the street with real evidence and the Wire spikes it."</p>'
      + '<p class="src">Game addition: the Evening Wire and its headline are invented.</p>',
    note: 'The Evening Wire will run "MORGAN BEHIND SHOT" at six, with no evidence. File first, with evidence, and they spike it.', tags: ['morgan'],
  };
  C.clues.crank_wire = {
    kind: 'note', title: 'The unsigned wire, traced', kicker: 'Evidence · Central Police Station', icon: 'note', image: 'assets/items/unsigned_wire.png',
    body: '<p>Police traced "THE JOB IS NOT FINISHED." to the Third Street office at 8:41, sent by a drunk, cheering man. Patrolmen found him asleep in Rollfink\'s saloon.</p>'
      + '<p>No gun, no friends in high places, no memory of the wire. A crank. The Colonel\'s train is safe.</p>'
      + '<p class="src">Game addition: the wire and the man who sent it are invented. Cranks did write to famous men after the shooting.</p>',
    note: 'The "job is not finished" wire was a crank: a drunk from Rollfink\'s saloon. No plot behind it.', tags: ['schrank'],
  };

  // ---- remember what was heard and seen (the board reads these)
  const wrap = (name, rec) => { if (!window.Casebook || !Casebook[name]) return; const f = Casebook[name]; Casebook[name] = function (...a) { rec(...a); return f.apply(this, a); }; };
  wrap('heard', k => { if (!S.heard.includes(k)) { S.heard.push(k); save(); refresh(); } });
  wrap('policy', w => { if (!S.policy.includes(w)) { S.policy.push(w); save(); refresh(); } });
  wrap('examine', id => { if (!S.seen.includes(id)) { S.seen.push(id); save(); refresh(); } });

  const lies = () => (window.Intrigue && Intrigue.lies) || [];
  const facts = w => {
    if (w === 'schrank') {
      const notes = S.seen.includes('notes'), said = S.heard.includes('sergeant.said');
      return [['His own papers: no third term', notes], ['Doyle: the dream of McKinley\'s ghost', said]];
    }
    return [['Motive: what Roosevelt did to him', S.policy.includes(w) || S.heard.includes(w + '.quarrel')],
            ['His lie broken', lies().includes(w)],
            ['Alibi at 8:10 (the rival\'s notebook)', !!(window.Intrigue && Intrigue.caught)]];
  };
  const can = (w, stamp) => {
    const f = facts(w).map(x => x[1]);
    if (w === 'schrank') return stamp === 'motive' ? f[0] && f[1] : stamp === 'open';
    if (stamp === 'cleared') return f[1] && f[2];
    if (stamp === 'suspect') return f[0] && f[1];
    return stamp === 'open';
  };
  const solved = () => WHO.filter(w => S.board[w] && S.board[w] !== 'open').length;

  // ---- styles
  const css = document.createElement('style');
  css.textContent = `
#stMission{margin:calc(var(--u)*8) 0 calc(var(--u)*6);padding:calc(var(--u)*8) calc(var(--u)*10);border:calc(var(--u)*1.5) solid #a8432c;background:rgba(90,22,8,.35);border-radius:calc(var(--u)*4);cursor:pointer;pointer-events:auto}
#stMission b{display:block;font:400 calc(var(--u)*15)/1.2 "IM Fell English SC",Georgia,serif;letter-spacing:.06em;color:#f0a070}
#stMission span{display:block;font:calc(var(--u)*18)/1.25 "IM Fell English",Georgia,serif;color:#f0dfb8}
#stMission i{display:flex;justify-content:space-between;align-items:center;font:normal calc(var(--u)*16)/1 "IM Fell English SC",Georgia,serif;color:#e9c47a;margin-top:calc(var(--u)*6)}
#stMission .m{flex:1;height:calc(var(--u)*8);margin:0 calc(var(--u)*10);background:#1a120b;border:1px solid #8a5f22;border-radius:calc(var(--u)*4);overflow:hidden}
#stMission .m u{display:block;height:100%;background:linear-gradient(90deg,#c99a4b,#f4d98a);text-decoration:none}
#stBoard{position:fixed;inset:0;z-index:9200;display:none;align-items:center;justify-content:center;background:rgba(6,10,14,.82)}
#stBoard.on{display:flex}
#stBoard .cork{position:relative;width:min(1180px,96vw);padding:24px 26px 20px;border:12px solid #5a3a1c;border-radius:6px;box-shadow:0 20px 60px #000,inset 0 0 40px rgba(0,0,0,.5);
  background:radial-gradient(circle at 20% 30%,rgba(255,255,255,.06) 0 2px,transparent 3px) 0 0/23px 19px,radial-gradient(circle at 70% 60%,rgba(0,0,0,.12) 0 2px,transparent 3px) 0 0/17px 21px,#b8875a;font-family:'IM Fell English',Georgia,serif}
#stBoard h2{margin:0 0 4px;font:400 32px/1 'IM Fell English SC',Georgia,serif;color:#2a1608;text-align:center}
#stBoard .sub{text-align:center;color:#3a2410;font-size:17px;margin-bottom:14px}
#stBoard .slots{display:grid;grid-template-columns:repeat(5,1fr);gap:14px}
#stBoard .card{position:relative;background:#f1e6cc;padding:10px 10px 12px;box-shadow:0 6px 14px rgba(0,0,0,.45);transform:rotate(var(--r));color:#2a1e14;font-size:14px;min-height:340px}
#stBoard .card:before{content:"";position:absolute;left:50%;top:-8px;width:16px;height:16px;margin-left:-8px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#ff8a6a,#a8231a);box-shadow:0 2px 3px rgba(0,0,0,.5)}
#stBoard .pic .boardSeal{position:absolute;right:4px;top:4px;width:46px;height:46px;transform:rotate(-8deg)}
#stBoard .pic{position:relative;height:130px;background:#2a1f14 center 12%/cover no-repeat;border:2px solid #8a5f22;margin-bottom:6px;filter:sepia(.25)}
#stBoard h3{margin:0;font:400 18px/1.1 'IM Fell English SC',Georgia,serif}
#stBoard .role{font-style:italic;color:#6b5236;font-size:13px;margin-bottom:6px}
#stBoard ul{list-style:none;margin:0 0 8px;padding:0}#stBoard li{margin:3px 0;line-height:1.2}#stBoard li b{display:inline-block;width:16px;color:#7a1a10}#stBoard li.y b{color:#2f6a2a}
#stBoard .btns{display:flex;flex-wrap:wrap;gap:4px}
#stBoard .btns button{font:13px 'IM Fell English SC',Georgia,serif;padding:3px 7px;border:1.5px solid #5a3a1c;background:#2a1f14;color:#f1e6cc;border-radius:3px;cursor:pointer}
#stBoard .btns button:disabled{opacity:.3;cursor:not-allowed}
#stBoard .stamp{position:absolute;left:50%;top:92px;transform:translate(-50%,-50%) rotate(-14deg);font:400 26px/1 'IM Fell English SC',Georgia,serif;letter-spacing:.06em;padding:4px 10px;border:3px solid;border-radius:4px;pointer-events:none;white-space:nowrap;mix-blend-mode:multiply;opacity:.88}
#stBoard .stamp.cleared{color:#2f6a2a}#stBoard .stamp.suspect{color:#a8231a}#stBoard .stamp.motive{color:#1f3f7a;font-size:20px}
#stBoard .foot{display:flex;justify-content:space-between;align-items:center;margin-top:14px;color:#2a1608;font-size:16px}
#stBoard .foot button{font:18px 'IM Fell English SC',Georgia,serif;padding:6px 16px;background:#2a1f14;color:#f1e6cc;border:2px solid #b5874a;border-radius:3px;cursor:pointer}
.stCard{position:fixed;inset:0;z-index:9300;display:none;align-items:center;justify-content:center;background:rgba(6,10,14,.8)}.stCard.on{display:flex}
.stCard .p{background:#efe4c8;border:3px solid #8a6a3a;box-shadow:0 10px 40px #000;padding:22px 28px;max-width:min(720px,92vw);font:19px/1.4 'IM Fell English',Georgia,serif;color:#2a1f14}
.stCard h2{margin:0 0 6px;font:400 30px/1 'IM Fell English SC',Georgia,serif}.stCard .k{font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:#7a5a2a}
.stCard .tg{background:#f6eeda;border:1px solid #b9a984;padding:12px 16px;font:20px/1.3 Consolas,'Courier New',monospace;letter-spacing:.04em;margin:10px 0}
.stCard button{font:18px 'IM Fell English',Georgia,serif;padding:6px 14px;margin-top:8px;background:#2a1f14;color:#efe4c8;border:2px solid #b5874a;border-radius:3px;cursor:pointer}`;
  document.head.appendChild(css);
  const stop = o => { for (const t of ['pointerdown', 'keydown']) o.addEventListener(t, e => e.stopPropagation()); };

  // ---- HUD mission line and meter (in the case panel)
  function hud() {
    const obj = $('obj'); if (!obj) return;
    let m = $('stMission');
    if (!m) { m = document.createElement('div'); m.id = 'stMission'; m.title = ez('Open the case board (C)'); const h = obj.querySelector('h1'); h.after(m);
      m.addEventListener('pointerdown', e => e.stopPropagation()); m.onclick = e => { e.stopPropagation(); board(); }; }
    const n = solved();
    m.innerHTML = ezh(`<b>${S.crank ? 'The wire was a crank · the train is safe' : 'Mission'}</b><span>Clear or name every suspect before the Colonel's train leaves (6:00 AM).</span>
      <i>Case solved <span class="m"><u style="width:${n * 20}%"></u></span> ${n} of 5</i>`);
  }
  function refresh() { hud(); if ($('stBoard') && $('stBoard').classList.contains('on')) board(); }

  // ---- the case board
  const LABEL = { cleared: 'Cleared', suspect: 'Suspect', motive: 'His own motive', open: 'Open' };
  function board() {
    let o = $('stBoard'); if (!o) { o = document.createElement('div'); o.id = 'stBoard'; document.body.appendChild(o); stop(o); o.addEventListener('click', e => { if (e.target === o) o.classList.remove('on'); }); }
    const rot = [-1.6, 1.2, -0.8, 1.8, -1.2];
    o.innerHTML = ezh(`<div class="cork"><h2>The Case Board</h2><div class="sub">Pin what you know. Clear a man with a broken lie and an alibi; mark him a suspect with a motive and a broken lie. Every slot stamped is worth 50 points.</div>
      <div class="slots">${WHO.map((w, k) => { const st = S.board[w] || 'open', F = facts(w);
        const opts = w === 'schrank' ? ['motive', 'open'] : ['cleared', 'suspect', 'open'];
        return `<div class="card" style="--r:${rot[k]}deg"><div class="pic" style="background-image:url(${PORTRAITS}${w}_neutral.png)">${window.Casebook && Casebook.seal ? Casebook.seal(w, 'boardSeal') : ''}</div>
          <h3>${NAME[w]}</h3><div class="role">${ROLE[w]}</div>
          <ul>${F.map(([t, y]) => `<li class="${y ? 'y' : ''}"><b>${y ? '✓' : '·'}</b>${t}</li>`).join('')}</ul>
          <div class="btns">${opts.map(s => `<button data-w="${w}" data-s="${s}" ${can(w, s) ? '' : 'disabled'} title="${can(w, s) ? '' : 'You need more evidence for this.'}">${LABEL[s]}</button>`).join('')}</div>
          ${st !== 'open' ? `<div class="stamp ${st}">${LABEL[st]}</div>` : ''}</div>`; }).join('')}</div>
      <div class="foot"><span>Case solved: <b>${solved()} of 5</b>. ${S.crank ? 'The wire was a crank, but the story still has to be right.' : 'The Colonel\'s train leaves at 6:00 AM.'}</span><button id="stClose">Back to the case</button></div></div>`);
    o.querySelectorAll('.btns button').forEach(b => b.onclick = e => { e.stopPropagation(); const w = b.dataset.w, s = b.dataset.s; if (!can(w, s)) return;
      S.board[w] = s; save(); window.BMCAudio && BMCAudio.thump && BMCAudio.thump(); refresh(); if (w === 'schrank' && s === 'motive' && !S.aha) aha(); });
    o.querySelector('#stClose').onclick = e => { e.stopPropagation(); o.classList.remove('on'); };
    o.classList.add('on');
  }
  function card(id, html) {
    let o = $(id); if (!o) { o = document.createElement('div'); o.id = id; o.className = 'stCard'; document.body.appendChild(o); stop(o); }
    o.innerHTML = ezh(`<div class="p">${html}<br><button>Go on</button></div>`); o.querySelector('button').onclick = e => { e.stopPropagation(); o.classList.remove('on'); }; o.classList.add('on');
  }
  function aha() {
    S.aha = true; save();
    card('stAha', `<div class="k">The case board</div><h2>What Schrank wrote down</h2>
      <p>Schrank wrote his own reasons down and carried them in his pocket: no man should have a third term, and the ghost of McKinley told him in a dream to avenge his death.</p>
      <p>His notes name no one else. That does not prove nobody sent him: a baron could still have used a man like that. Your board can argue it either way, if your evidence backs it. Start with the man with the gun.</p>`);
  }
  function crank() {
    S.crank = true; save(); hud();
    if (window.Casebook) Casebook.jot('crank_wire', C.clues.crank_wire.note, ['schrank']);
    card('stCrank', `<div class="k">Central Police Station · ${window.Intrigue ? Intrigue.timeStr(Intrigue.mins) : ''}</div><h2>The wire, traced</h2>
      <div class="tg">THE JOB IS NOT FINISHED.</div>
      <p>Sergeant Doyle sends a boy: the unsigned wire came from the Third Street office at 8:41, sent by a drunk the clerk remembered. Patrolmen found him asleep in Rollfink's saloon. No gun, no friends in high places, no memory of it. A crank.</p>
      <p>The Colonel's train is safe. Your story still has to be right: the <i>Wire</i> prints at six.</p>`);
  }
  // the cold open's wire, shown as a stage of its own (intrigue.js calls this)
  const WIRE_STAGE = `<div class="cap"><span style="font-size:1.5vw;color:#cbb88f">NORA BRENNAN, TELEGRAPH OPERATOR</span><br>"Walt, this just came over the wire. No name on it."</div>
    <div style="background:#f1e8d0;color:#2a1f14;font:2.4vw/1.3 Consolas,'Courier New',monospace;padding:1.4vw 2.4vw;margin:1.6vw 0;border:3px solid #8a6a3a;box-shadow:0 8px 30px #000;transform:rotate(-1.5deg)">MILWAUKEE OCT 14 1912 8:41 PM<br><b style="font-size:3vw">THE JOB IS NOT FINISHED.</b><br><span style="font-size:1.4vw">(UNSIGNED)</span></div>
    <div class="cap" style="font-size:2vw">"If somebody sent Schrank, the Colonel is still in danger when his train leaves at six.<br>Clear them or name them before it goes."</div>`;

  const busy = () => !!document.querySelector('#dlg.on, .iq.on, .iqcold.on, #boss.on, .stCard.on, #stBoard.on, #examine.on, .overlay.on, #opRoot.on');   // not over the title menu either
  setInterval(() => { if (!S.crank && !busy() && window.Intrigue && (Intrigue.mins >= 420 || (Intrigue.caught && Intrigue.mins >= 240))) crank(); }, 1500);
  addEventListener('keydown', e => { if ((e.key === 'c' || e.key === 'C') && !e.ctrlKey && !e.metaKey && !document.querySelector('#dlg.on, .iq.on, .iqcold.on, .overlay.on') && document.activeElement.tagName !== 'INPUT') board(); });
  addEventListener('load', () => setTimeout(hud, 300));
  setTimeout(hud, 1500);

  window.Stakes = {
    board, WIRE_STAGE, solved,
    rankPts: () => (solved() >= 5 ? 2 : solved() >= 3 ? 1 : 0),
    get crank() { return S.crank; }, get board() { return Object.assign({}, S.board); }, get aha() { return S.aha; },
    reset() { localStorage.removeItem(KEY); },
  };
})();
