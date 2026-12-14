// Detective Score: points for clues, hidden curiosities, interview skill, the case board and beating the Evening Wire.
// A gilt counter by the clock with "+50" pop-ups, a Curiosities tab in the notepad, and a results card at the end.
// The score never depends on WHICH suspect the pair names: the verdict stays open. Saved in localStorage (bmcScore1).
(function () {
  const C = window.CASE, KEY = 'bmcScore1', $ = id => document.getElementById(id);
  const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js): t = plain text, h = HTML
  const S = Object.assign({ ex: [], lb: [], eggs: [], lost: {}, thrown: 0, wrongN: 0, combo: {}, cracks: [], wrongAtCrack: 0, pts: 0 },
    JSON.parse(localStorage.getItem(KEY) || '{}'));
  const save = () => localStorage.setItem(KEY, JSON.stringify(S));
  const sfx = n => window.BMCAudio && window.BMCAudio[n] && window.BMCAudio[n]();
  const BOSSES = ['morgan', 'baer', 'armour', 'taft'];
  const NAME = { morgan: 'J. P. Morgan', baer: 'George F. Baer', armour: 'J. Ogden Armour', taft: 'William H. Taft' };
  // every clue a pair can look at across the seven places (eggs are counted apart)
  const ALL_CLUES = ['case', 'news', 'bill', 'note', 'register', 'blotter', 'notes', 'program', 'telegram', 'clip_northern', 'clip_steel', 'clip_rat',
    'clip_pinchot', 'trust_notes', 'baer_copy', 'wire_proof', 'baer_letter', 'porter_log', 'coal_ledger', 'coal_handbill', 'stamp', 'inspector_log',
    'rules', 'child_ledger', 'rail', 'jungle', 'company_letter'];
  const BREAKERS = () => [...new Set(Object.values(C.lieBreakers || {}).flatMap(m => Object.keys(m)))];

  // ---- the seven curiosities: hidden, no marker, no Tab name. Each true to the record, with real and invented marked.
  const EGGS = {
    faith: { where: 'Hotel Gilpatrick lobby', title: 'The Colonel’s pocket book of speeches', icon: 'book',
      body: '<p>A small red book in worn leather on the side table: printed speeches, the kind the Colonel’s staff handed out by the hundred.</p>'
        + '<p>Tonight’s speech was 50 typed pages, folded in half in his breast pocket beside his steel spectacle case. Schrank’s bullet tore through the folded pages and dented the case. Together they slowed it enough to save his life, and he spoke for about an hour and a half before he let them take him to hospital.</p>',
      real: 'Real: the folded 50-page speech, the bullet through it, the dented spectacle case, the long speech that followed.', fake: 'Invented: this book, left on this table.' },
    bear: { where: 'Third Street', title: 'A Teddy bear in Pfeiffer’s window', icon: 'bear',
      body: '<p>A plush bear with button eyes in the window of Pfeiffer’s toy shop. The card says “Teddy’s Bear.”</p>'
        + '<p>In November 1902, on a hunt in Mississippi, President Roosevelt refused to shoot a bear his guides had tied to a tree. Clifford Berryman drew it as a cartoon for the <i>Washington Post</i>. In Brooklyn, shopkeepers Morris and Rose Michtom sewed a toy bear and called it “Teddy’s bear,” and toy makers everywhere followed. By 1912 they were in every toy shop in the country.</p>',
      real: 'Real: the 1902 hunt, Berryman’s cartoon, the Michtoms’ toy bear.', fake: 'Invented: Pfeiffer’s toy shop.' },
    pin: { where: 'Union Depot', title: 'A “Bull Moose” campaign button', icon: 'pin',
      body: '<p>A tin button by the platform benches, a moose’s head on it, dropped by someone off the campaign train.</p>'
        + '<p>When the Republicans picked Taft in June 1912, Roosevelt’s supporters walked out and formed the Progressive Party. He told reporters he felt “as strong as a bull moose,” and the name stuck. The Bull Moose Party wanted women’s votes, an eight-hour workday, limits on child labor and the direct election of senators.</p>',
      real: 'Real: the Progressive “Bull Moose” Party of 1912, its moose buttons, its platform.', fake: 'Invented: this button, by these benches.' },
    dream: { where: 'Central Police Station', title: 'Schrank’s letter “To the people of the United States”', icon: 'letter',
      body: '<p>A folded page sewn into the lining of the prisoner’s coat, the pencil rubbed soft from carrying.</p>'
        + '<p>In paraphrase: Schrank wrote that in September 1901 he dreamed President McKinley sat up in his coffin, pointed at a figure he knew as Theodore Roosevelt, and named him as his murderer. McKinley told him to avenge his death. Schrank added that no man should be allowed a third term.</p>',
      real: 'Real: the writings police found on Schrank and what they said (given here in paraphrase, not his exact words).', fake: 'Invented: finding it in the coat lining yourself.' },
    seidel: { where: 'The packing house', title: 'A Socialist Party handbill', icon: 'flyer',
      body: '<p>Tucked behind the time clock: a red handbill with a worker’s fist and hammer, calling packing-house hands to vote Socialist.</p>'
        + '<p>Milwaukee elected Emil Seidel its mayor in 1910, the first Socialist to run a big American city. People called them “sewer socialists” because they cared most about clean water, sewers, parks and honest city government. In 1912 Seidel ran for vice president beside Eugene V. Debs.</p>',
      real: 'Real: Mayor Emil Seidel, the “sewer socialists,” the Debs and Seidel ticket of 1912.', fake: 'Invented: this handbill behind this time clock.' },
    spike: { where: 'The newspaper office', title: 'A wire on Nora’s spike', icon: 'wire',
      body: '<p>The spike holds the wires the paper killed. The top one, from a stringer in Chicago: “SHOOTER PART OF ANARCHIST RING. MORE TO COME.”</p>'
        + '<p>Walt’s pencil across it: “Who says? No names, no proof. SPIKED.” A rival paper might have run it anyway, in letters two inches high. That is yellow journalism: a scary headline first, the facts later, or never.</p>',
      real: 'Real: papers did print wild rumors about anarchist plots after shootings like this one.', fake: 'Invented: Nora, Walt, the stringer and this wire.' },
    pinchot: { where: 'The Pfister Hotel', title: 'Pinchot’s forestry pamphlet', icon: 'book',
      body: '<p>A green pamphlet with an etched forest on the cover, left on a lounge sofa.</p>'
        + '<p>Gifford Pinchot ran the U.S. Forest Service for Roosevelt and argued that forests, water and coal belong to all the people, not just the companies. In 1910 President Taft fired him after Pinchot publicly attacked Taft’s Interior Secretary. Roosevelt took Pinchot’s side, and the quarrel helped split the Republican Party. In 1912 Pinchot campaigned for the Bull Moose.</p>',
      real: 'Real: Pinchot, the Forest Service, his firing by Taft in 1910, his work for the Progressives.', fake: 'Invented: a copy left in the Pfister, with Taft in the room.' },
  };
  const ICON = {
    book: '<path d="M20 24h38c6 0 10 4 10 10v62c0-5-4-8-10-8H20z" fill="#3e6a3a" stroke="#141010" stroke-width="4"/><path d="M100 24H72c-6 0-4 4-4 10v62c0-5 4-8 10-8h22z" fill="#4a7a44" stroke="#141010" stroke-width="4"/><path d="M28 40h28M28 50h24" stroke="#e9d39a" stroke-width="3"/>',
    bear: '<circle cx="60" cy="68" r="28" fill="#9a6a3a" stroke="#141010" stroke-width="4"/><circle cx="60" cy="38" r="20" fill="#a8763f" stroke="#141010" stroke-width="4"/><circle cx="44" cy="22" r="8" fill="#9a6a3a" stroke="#141010" stroke-width="4"/><circle cx="76" cy="22" r="8" fill="#9a6a3a" stroke="#141010" stroke-width="4"/><circle cx="53" cy="36" r="3"/><circle cx="67" cy="36" r="3"/><ellipse cx="60" cy="46" rx="7" ry="5" fill="#e2c69a" stroke="#141010" stroke-width="2"/>',
    pin: '<circle cx="60" cy="60" r="40" fill="#efe2c2" stroke="#141010" stroke-width="5"/><circle cx="60" cy="60" r="32" fill="none" stroke="#a8432c" stroke-width="4"/><path d="M38 46c6 2 10-2 12-8 2 6 6 8 10 6 4 2 8 0 10-6 2 6 6 10 12 8-2 8-10 10-16 10l-2 20h-8l-2-20c-6 0-14-2-16-10z" fill="#5a3a1c" stroke="#141010" stroke-width="2"/>',
    letter: '<path d="M24 20h62l10 10v72H24z" fill="#f1ead6" stroke="#141010" stroke-width="4"/><path d="M34 38h48M34 48h44M34 58h48M34 68h36M34 78h44" stroke="#2c3a6a" stroke-width="3"/>',
    flyer: '<path d="M22 18l76 6-4 82-74-6z" fill="#e8d2b0" stroke="#141010" stroke-width="4"/><path d="M32 34l58 4" stroke="#a8231a" stroke-width="10"/><path d="M34 54l50 3M34 64l44 3M34 74l50 3" stroke="#141010" stroke-width="4"/>',
    wire: '<path d="M60 8v100" stroke="#5a5a5a" stroke-width="4"/><path d="M26 40l66-6 4 34-66 6z" fill="#f6eeda" stroke="#141010" stroke-width="4"/><path d="M34 50l50-5M36 60l40-4" stroke="#141010" stroke-width="3"/>',
  };
  const pic = k => `<svg viewBox="0 0 120 120" aria-hidden="true">${ICON[k] || ICON.letter}</svg>`;

  // ---- styles
  const css = document.createElement('style');
  css.textContent = `
#scHud{position:absolute;left:50%;transform:translateX(-50%);bottom:calc(100% + var(--u)*40);min-width:calc(var(--u)*150);padding:calc(var(--u)*6) calc(var(--u)*12) calc(var(--u)*7);
  background:linear-gradient(#2a1f14,#1a120b);border:calc(var(--u)*2) solid #c99a4b;border-radius:calc(var(--u)*6);box-shadow:0 0 0 calc(var(--u)*1) #5a3a14,0 calc(var(--u)*4) calc(var(--u)*14) rgba(0,0,0,.6);
  color:#f4d98a;font:400 calc(var(--u)*14)/1 "IM Fell English SC",Georgia,serif;letter-spacing:.06em;text-align:center;pointer-events:auto;cursor:pointer;white-space:nowrap}
#scHud b{display:block;font:400 calc(var(--u)*30)/1.05 "IM Fell English SC",Georgia,serif;color:#ffe6a6;text-shadow:0 1px 0 #5a3a14,0 0 calc(var(--u)*8) rgba(244,190,90,.5);letter-spacing:.02em}
#scHud small{display:block;font:italic calc(var(--u)*13)/1.1 "IM Fell English",Georgia,serif;color:#d8b878;margin-top:calc(var(--u)*2)}
.scRank{display:inline-block;margin-top:calc(var(--u)*3);padding:calc(var(--u)*1) calc(var(--u)*9);border:calc(var(--u)*1.5) solid;border-radius:calc(var(--u)*10);font:400 calc(var(--u)*14)/1.2 'IM Fell English SC',Georgia,serif;box-shadow:inset 0 calc(var(--u)*1) 0 rgba(255,255,255,.5),0 calc(var(--u)*1) calc(var(--u)*3) rgba(0,0,0,.4)}
.scRank i{display:inline-block;width:.6em;height:.6em;border-radius:50%;margin-right:.35em;vertical-align:.05em}
.scRank.big{font-size:20px;padding:2px 14px;vertical-align:middle}
#scHud .scMine{position:absolute;right:calc(var(--u)*-66);top:50%;transform:translateY(-50%);width:calc(var(--u)*54);filter:drop-shadow(0 calc(var(--u)*3) calc(var(--u)*4) rgba(0,0,0,.6))}
#scHud .scMine svg{width:100%;display:block}
#scStamp{position:fixed;left:50%;top:22%;transform:translateX(-50%);z-index:9800;display:flex;align-items:center;gap:18px;padding:14px 26px 14px 18px;background:linear-gradient(#2a1f14,#140f0a);border:2px solid #c99a4b;border-radius:8px;color:#f0dfb8;pointer-events:none;opacity:0;font-family:'IM Fell English',Georgia,serif}
#scStamp.on{animation:scSt 2.9s forwards}
@keyframes scSt{0%{opacity:0}8%{opacity:1}85%{opacity:1}100%{opacity:0}}
#scStamp .m{position:relative;width:96px;height:96px;overflow:hidden;border-radius:50%}
#scStamp .m svg{width:96px;height:96px}
#scStamp.on .m svg{animation:scSlam .45s cubic-bezier(.3,1.6,.5,1) both}
@keyframes scSlam{0%{transform:scale(2.4) rotate(-18deg);opacity:0}70%{transform:scale(.92) rotate(3deg);opacity:1}100%{transform:none}}
#scStamp .sh{position:absolute;top:-20%;left:-60%;width:40%;height:140%;background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,240,.75),rgba(255,255,255,0));transform:skewX(-20deg)}
#scStamp.on .sh{animation:scShine .9s .55s ease-in-out both}
@keyframes scShine{0%{left:-60%}100%{left:130%}}
#scStamp .t{font-size:18px;line-height:1.2;color:#cdb88a}#scStamp b{display:block;font:400 32px 'IM Fell English SC',Georgia,serif;color:#ffe6a6}#scStamp small{display:block;font-style:italic;font-size:17px}
@media (prefers-reduced-motion:reduce){#scStamp.on .m svg,#scStamp.on .sh{animation:none}}
#scHud.bump b{animation:scBump .5s}@keyframes scBump{30%{transform:scale(1.25);color:#fff}}
body:has(#dlg.on) #scHud{opacity:.35}
.scPop{position:absolute;left:50%;bottom:100%;transform:translateX(-50%);font:400 calc(var(--u)*22)/1 "IM Fell English SC",Georgia,serif;color:#ffe08a;text-shadow:0 2px 4px #000;white-space:nowrap;pointer-events:none;animation:scPop 1.8s ease-out forwards}
.scPop.neg{color:#ff8a70}.scPop small{display:block;font:italic calc(var(--u)*14)/1.1 "IM Fell English",Georgia,serif;color:#f1e6cc}
@keyframes scPop{0%{opacity:0;transform:translate(-50%,10px)}15%{opacity:1}75%{opacity:1}100%{opacity:0;transform:translate(-50%,-46px)}}
.scEgg{position:fixed;inset:0;z-index:9400;display:none;align-items:center;justify-content:center;background:rgba(6,10,14,.8)}.scEgg.on{display:flex}
.scEgg .p{position:relative;max-height:92vh;overflow:auto;background:radial-gradient(circle at 30% 20%,#fff6d8,#f0dca0 60%,#d9b86a);border:4px solid #b5873a;box-shadow:0 0 0 3px #5a3a14,0 0 60px rgba(255,200,90,.45),0 10px 40px #000;
  padding:20px 26px 18px;max-width:min(680px,92vw);font:18px/1.4 'IM Fell English',Georgia,serif;color:#2a1f14;border-radius:6px}
.scEgg .k{font:400 15px/1 'IM Fell English SC',Georgia,serif;letter-spacing:.12em;color:#8a5f22}.scEgg h2{margin:4px 0 8px;font:400 28px/1.05 'IM Fell English SC',Georgia,serif}
.scEgg .row{display:flex;gap:16px;align-items:flex-start}.scEgg svg{width:110px;flex:none}
.scEgg .src{font-size:14px;color:#5a4426;border-top:1px dashed #8a6a3a;padding-top:6px;margin-top:8px}
.scEgg button{font:18px 'IM Fell English',Georgia,serif;padding:6px 14px;margin-top:8px;background:#2a1f14;color:#efe4c8;border:2px solid #b5874a;border-radius:3px;cursor:pointer}
.scCur{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px;margin-top:8px}
.scCur .c{background:linear-gradient(#f6e4a8,#e8cc7a);border:2px solid #b5873a;border-radius:5px;padding:8px 10px;font-size:14px;line-height:1.3;color:#2a1f14;cursor:pointer}
.scCur .c.no{background:#e3d6b8;border:2px dashed #a8946a;color:#8a7a5a;cursor:default}
.scCur .c svg{width:52px;float:left;margin:0 8px 4px 0}.scCur .c b{display:block;font:400 16px/1.1 'IM Fell English SC',Georgia,serif}
#scRes{position:fixed;inset:0;z-index:9600;display:none;align-items:center;justify-content:center;background:rgba(6,10,14,.85)}#scRes.on{display:flex}
#scRes .p{background:#efe4c8;border:3px solid #8a6a3a;box-shadow:0 10px 40px #000;padding:12px 24px 12px;width:min(880px,94vw);max-height:94vh;overflow:auto;font:16px/1.35 'IM Fell English',Georgia,serif;color:#2a1f14}
#scRes h2{margin:0;font:400 30px/1 'IM Fell English SC',Georgia,serif;text-align:center}#scRes .tot{text-align:center;font:400 40px/1.05 'IM Fell English SC',Georgia,serif;color:#7a4a10}
#scRes .tier{text-align:center;font:italic 18px 'IM Fell English',Georgia,serif;margin-bottom:4px}
#scRes .bars{display:grid;grid-template-columns:auto 1fr 56px;gap:1px 12px;align-items:center;margin:4px 0;font-size:15px;line-height:1.25}#scRes .bars span:nth-child(3n+1){white-space:nowrap}#scRes .ivs{display:grid;grid-template-columns:1fr 1fr;gap:0 16px;font-size:15px}
#scRes .bars i{display:block;height:11px;background:linear-gradient(90deg,#c99a4b,#f4d98a);border:1px solid #8a5f22;border-radius:7px}#scRes .bars i.neg{background:#c86a5a}
#scRes .bars span:nth-child(3n){text-align:right;font-variant-numeric:tabular-nums}
#scRes .badges{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:6px 0}
#scRes .bd{text-align:center;font-size:13px;line-height:1.2;padding:6px 4px;border:2px solid #b5873a;border-radius:6px;background:#f6e8b8}#scRes .bd.no{opacity:.4;filter:grayscale(1);background:#e3d6b8}
#scRes .bd svg{width:42px;height:42px;display:block;margin:0 auto 3px}#scRes .bd b{display:block;font:400 15px 'IM Fell English SC',Georgia,serif}
#scRes .case{margin-top:4px;padding:5px 12px;border:2px dashed #2a1f14;font:18px Consolas,'Courier New',monospace;text-align:center;background:#f6eeda}
#scRes button{font:18px 'IM Fell English',Georgia,serif;padding:6px 14px;margin:8px 6px 0 0;background:#2a1f14;color:#efe4c8;border:2px solid #b5874a;border-radius:3px;cursor:pointer}
@media print{#scRes{position:static;background:none}#scRes .noprint{display:none}}`;
  document.head.appendChild(css);
  const stop = o => { for (const t of ['pointerdown', 'keydown']) o.addEventListener(t, e => e.stopPropagation()); };

  // ---- what each boss interview earned
  function boss(w) {
    const s = window.Interview && Interview.state(w); if (!s) return { pos: 0, neg: 0, rows: [] };
    const reads = (s.reads.r1 ? 1 : 0) + (s.reads.r2 ? 1 : 0), dmg = Math.round(100 - Math.max(0, s.comp));
    const rows = [['Composure broken', dmg], ['Cracked him', s.cracked ? 100 : 0], ['Reads right', reads * 40], ['His question answered', s.quiz ? 40 : 0],
      ['Caught off guard', s.offguard ? 60 : 0], ['Nerves hit', (s.nerve || []).length * 30]];
    let pos = rows.reduce((a, r) => a + r[1], 0);
    if (S.combo[w]) { rows.push(['On a roll! x1.5', Math.round(pos * 0.5)]); pos = Math.round(pos * 1.5); }
    const neg = -20 * (S.lost[w] || 0);
    return { pos, neg, rows };
  }
  const intr = () => window.Intrigue || {};
  const filed = () => intr().filed || null;
  const wire = () => !!(filed() && window.Stakes && (filed().late || !filed().ev));
  function parts() {
    const P = [];
    P.push({ k: 'ev', cat: 'Evidence', label: 'Clues examined', v: S.ex.length * 10 });
    P.push({ k: 'lb', cat: 'Evidence', label: 'Key lie-breakers found', v: S.lb.length * 25 });
    P.push({ k: 'egg', cat: 'Curiosities', label: 'Rare finds', v: S.eggs.length * 50 });
    for (const w of BOSSES) { const b = boss(w); P.push({ k: 'iv_' + w, cat: 'Interviews', label: NAME[w], v: b.pos }); }
    const lost = Object.values(S.lost).reduce((a, n) => a + n, 0);
    P.push({ k: 'lost', cat: 'Interviews', label: 'Credibility lost', v: -20 * lost });
    P.push({ k: 'thrown', cat: 'Interviews', label: 'Thrown out', v: -50 * S.thrown });
    const board = window.Stakes ? Stakes.board : {};
    P.push({ k: 'board', cat: 'Case', label: 'Board slots stamped', v: 50 * Object.values(board).filter(x => x && x !== 'open').length });
    P.push({ k: 'aha', cat: 'Case', label: 'The Schrank twist', v: window.Stakes && Stakes.aha ? 150 : 0 });
    const F = filed();
    if (F) {
      P.push({ k: 'wire', cat: 'Case', label: wire() ? 'The Wire printed first' : 'The Wire spiked', v: wire() ? -150 : 200 });
      const left = F.late ? 0 : Math.max(0, Math.floor(((intr().DEADLINE || 600) - (F.at ?? intr().mins ?? 600)) / 60));
      P.push({ k: 'speed', cat: 'Speed', label: `${left} hour${left === 1 ? '' : 's'} to spare`, v: 25 * left });
    }
    return P;
  }
  const total = () => Math.max(0, parts().reduce((a, p) => a + p.v, 0));
  const TIERS = [[0, 'Rookie'], [500, 'Detective'], [1000, 'Sergeant'], [1600, 'Inspector'], [2300, 'Chief Detective'], [3000, 'Pinkerton-grade legend']];
  const tier = t => TIERS.filter(x => t >= x[0]).pop()[1];
  const nextTier = t => TIERS.find(x => x[0] > t);

  // achievement medals: engraved metal, each with its own enamel, drawn in code
  const SYM = {
    hound: () => window.Opening ? Opening.ICONS.hound[1] : '',
    quill: () => window.Opening ? Opening.ICONS.quill[1] : '',
    lantern: () => window.Opening ? Opening.ICONS.lantern[1] : '',
    spiked: () => '<rect x="10" y="10" width="44" height="44" fill="#f3ecd2" stroke="none"/><path d="M15 20h34M15 28h26M15 36h30M15 44h22" stroke="#3a2410" stroke-width="3" fill="none"/><path d="M8 50L56 16" stroke="#b3241a" stroke-width="7"/>',
    snow: () => '<path d="M32 6v52M9.5 19l45 26M9.5 45l45-26M32 6l-5 6M32 6l5 6M32 58l-5-6M32 58l5-6" stroke-width="5" stroke-linecap="round" fill="none"/><circle cx="32" cy="32" r="6" stroke="none"/>',
  };
  let mid = 0;
  function medal(enamel, sym, ribbon) {
    const id = 'md' + (++mid);
    return `<defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff0b8"/><stop offset=".3" stop-color="#e2b55a"/><stop offset=".65" stop-color="#a87a2a"/><stop offset="1" stop-color="#6e4a12"/></linearGradient></defs>
      <path d="M22 0h20l-4 18H26z" fill="${ribbon[0]}"/><path d="M28 0h8v18h-8z" fill="${ribbon[1]}"/>
      <circle cx="32" cy="40" r="23" fill="url(#${id})" stroke="#4a300c" stroke-width="1.6"/><circle cx="32" cy="40" r="20" fill="none" stroke="#4a300c" stroke-width=".8" stroke-dasharray="1 2"/>
      <circle cx="32" cy="40" r="16.5" fill="${enamel}" stroke="#4a300c" stroke-width="1.2"/>
      <g transform="translate(20.5 28.5) scale(.36)" fill="#f4d98e" stroke="#f4d98e">${sym()}</g>
      <ellipse cx="24" cy="30" rx="10" ry="4" fill="#fff" opacity=".18" transform="rotate(-30 24 30)"/>`;
  }
  const BADGES = [
    { id: 'blood', name: 'Bloodhound', how: 'Examined every clue', ok: () => ALL_CLUES.every(id => S.ex.includes(id)), get svg() { return medal('#8a3a1a', SYM.hound, ['#6a2a10', '#d8b06a']); } },
    { id: 'silver', name: 'Silver Tongue', how: 'An S grade from all four bosses', ok: () => BOSSES.every(w => (Interview.state(w) || {}).grade === 'S'), get svg() { return medal('#6d7882', SYM.quill, ['#2c3a5a', '#d8dde2']); } },
    { id: 'curious', name: 'Curious Mind', how: 'Found all seven curiosities', ok: () => S.eggs.length >= Object.keys(EGGS).length, get svg() { return medal('#2f6a3a', SYM.lantern, ['#1f4a2c', '#e2c070']); } },
    { id: 'wire', name: 'Beat the Wire', how: 'Filed in time, with evidence', ok: () => !!filed() && !wire(), get svg() { return medal('#8e1d16', SYM.spiked, ['#5a120e', '#efe4c8']); } },
    { id: 'ice', name: 'Ice Cold', how: 'Never lost a credibility badge', ok: () => !Object.values(S.lost).some(n => n > 0) && (window.Interview ? Interview.cracked().length > 0 : false), get svg() { return medal('#3f78a6', SYM.snow, ['#1f3f5e', '#dff0fb']); } },
  ];
  // rank metals: tin, bronze, silver, gold, gold with red enamel, black and gold
  const METALS = { 'Rookie': ['#c4c8ca', '#7d8387', '#4a4f52'], 'Detective': ['#e8b27a', '#a8683a', '#5a3214'], 'Sergeant': ['#f2f4f6', '#b4bcc2', '#5e666c'],
    'Inspector': ['#fff0b8', '#e2b55a', '#7a5418'], 'Chief Detective': ['#fff0b8', '#e2b55a', '#8e1d16'], 'Pinkerton-grade legend': ['#f6d98c', '#1a1612', '#c99a4b'] };
  const rankPill = (T, big) => { const m = METALS[T] || METALS.Rookie, dark = T === 'Pinkerton-grade legend';
    return `<span class="scRank${big ? ' big' : ''}" style="background:linear-gradient(180deg,${m[0]},${m[1]});border-color:${m[2]};color:${dark ? '#f6d98c' : '#2a1d10'}">${T === 'Chief Detective' ? '<i style="background:#8e1d16"></i>' : ''}${T}</span>`; };

  // ---- HUD counter and pop-ups
  let shown = null, prev = null;
  function hud() {
    const clock = $('clock'); if (!clock) return;
    let h = $('scHud');
    if (!h) { h = document.createElement('div'); h.id = 'scHud'; h.title = ez('Your Detective Score (click for the breakdown)'); clock.appendChild(h);
      h.addEventListener('pointerdown', e => e.stopPropagation()); h.onclick = e => { e.stopPropagation(); results(false); }; }
    const t = total();
    if (shown !== t) { h.innerHTML = ezh(`${window.Opening && Opening.badge ? `<span class="scMine" title="${Opening.byline}">${Opening.badgeSVG(Opening.badge)}</span>` : ''}Detective Score<b>${t.toLocaleString()}</b>${rankPill(tier(t))}`); if (shown !== null) { h.classList.remove('bump'); void h.offsetWidth; h.classList.add('bump'); } shown = t; }
  }
  function pop(v, why) {
    const h = $('scHud'); if (!h || !v) return;
    const p = document.createElement('div'); p.className = 'scPop' + (v < 0 ? ' neg' : '');
    p.innerHTML = ezh(`${v > 0 ? '+' : ''}${v}<small>${why}</small>`); h.appendChild(p); setTimeout(() => p.remove(), 1900);
  }
  function tick() {
    // cracks: the combo check runs once per crack, in order
    if (window.Interview) for (const w of BOSSES) {
      const s = Interview.state(w);
      if (s && s.cracked && !S.cracks.includes(w)) {
        if (S.cracks.length && S.wrongN === S.wrongAtCrack) { S.combo[w] = true; setTimeout(() => toastBig('On a roll! Two lies in a row without a slip: this crack counts x1.5'), 1500); }
        S.cracks.push(w); S.wrongAtCrack = S.wrongN; save();
      }
    }
    const P = parts(), m = Object.fromEntries(P.map(p => [p.k, p]));
    if (prev) for (const k in m) { const d = m[k].v - (prev[k] ? prev[k].v : 0); if (d) pop(d, m[k].label); }
    prev = m; hud();
    const got = BADGES.filter(b => b.ok()).map(b => b.id), fresh = got.filter(id => !(S.medals || []).includes(id));
    if (fresh.length) { S.medals = got; save(); if (prev && tick.ran) fresh.forEach((id, k) => setTimeout(() => stampMedal(BADGES.find(b => b.id === id)), 900 + k * 3200)); }
    tick.ran = true;
  }
  function stampMedal(B) {
    let d = $('scStamp'); if (!d) { d = document.createElement('div'); d.id = 'scStamp'; document.body.appendChild(d); }
    d.innerHTML = ezh(`<div class="m"><svg viewBox="0 0 64 64">${B.svg}</svg><i class="sh"></i></div><div class="t">Badge earned<b>${B.name}</b><small>${B.how}</small></div>`);
    d.classList.remove('on'); void d.offsetWidth; d.classList.add('on'); clearTimeout(stampMedal.t); stampMedal.t = setTimeout(() => d.classList.remove('on'), 2900);
    try { const A = window.BMCAudio; if (A && !A.muted && A.thump) A.thump(); if (A && !A.muted && A.chime) setTimeout(() => A.chime(), 260); } catch (e) {}
  }
  const toast = t => { const el = $('toast'); if (!el) return; el.textContent = ez(t); el.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove('on'), 4200); };
  const toastBig = t => toast(t);

  // ---- hooks into the other parts of the game
  const wrapC = (obj, name, before) => { if (!obj || !obj[name]) return; const f = obj[name]; obj[name] = function (...a) { const r = f.apply(this, a); before(r, ...a); return r; }; };
  if (window.Casebook) wrapC(Casebook, 'examine', (r, id) => {
    if (!C.clues[id] || EGGS[id]) return;
    if (!S.ex.includes(id)) { S.ex.push(id); save(); }
    if (BREAKERS().includes(id) && !S.lb.includes(id)) { S.lb.push(id); save(); setTimeout(() => toast('Key evidence! This could break someone\'s story.'), 1200); }
  });
  function hookIntrigue() {
    if (!window.Intrigue || Intrigue.__scored) return; Intrigue.__scored = true;
    wrapC(Intrigue, 'wrong', (r, who) => {
      if (!r || !BOSSES.includes(who)) return;
      S.lost[who] = (S.lost[who] || 0) + 1; S.wrongN++; if (r.out) S.thrown++; save();
    });
  }
  hookIntrigue(); addEventListener('load', hookIntrigue);
  addEventListener('bmc:wrong', () => { S.wrongN++; save(); });   // a wrong read breaks a combo too

  // ---- curiosities
  function egg(id) {
    const E = EGGS[id]; if (!E) return;
    const fresh = !S.eggs.includes(id);
    if (fresh) { S.eggs.push(id); save(); sfx('chime'); toast(`Rare find! ${E.title} (+50). See Curiosities in your notepad.`); }
    let o = $('scEggCard'); if (!o) { o = document.createElement('div'); o.id = 'scEggCard'; o.className = 'scEgg'; document.body.appendChild(o); stop(o); o.addEventListener('click', e => { if (e.target === o) { o.classList.remove('on'); if (egg.onClose) egg.onClose(); } }); }
    o.innerHTML = ezh(`<div class="p"><div class="k">${fresh ? 'Rare find! &middot; ' : ''}Curiosity ${Object.keys(EGGS).indexOf(id) + 1} of ${Object.keys(EGGS).length} &middot; ${E.where}</div>
      <h2>${E.title}</h2><div class="row"><img src="assets/eggs/${id}_card.png" alt="" style="width:190px;flex:none;filter:drop-shadow(0 4px 8px rgba(0,0,0,.35))"><div>${E.body}</div></div>
      <div class="src">${E.real}<br>${E.fake}</div><button>Back to the case</button></div>`);
    o.querySelector('button').onclick = e => { e.stopPropagation(); o.classList.remove('on'); if (egg.onClose) egg.onClose(); };
    o.classList.add('on'); o.querySelector('button').focus();
    tick();
  }
  function curiosities(P) {
    const n = S.eggs.length, all = Object.keys(EGGS).length;
    P.innerHTML = ezh(`<div class="who"><h3>Curiosities</h3><div class="k">${n} of ${all} found &middot; +50 each</div>
      <p>Seven things are hidden around Milwaukee tonight, true pieces of 1912 that have nothing to do with the case. They have no glow and no name until your pointer finds them.</p></div>`);
    const g = document.createElement('div'); g.className = 'scCur';
    for (const [id, E] of Object.entries(EGGS)) {
      const got = S.eggs.includes(id), d = document.createElement('div'); d.className = 'c' + (got ? '' : ' no');
      d.innerHTML = ezh(got ? `<img src="assets/eggs/${id}_card.png" alt="" style="width:52px;float:left;margin:0 8px 4px 0"><b>${E.title}</b>${E.where}` : `<b>???</b>Somewhere in ${E.where.replace(/^The /, "the ")}`);
      if (got) d.onclick = e => { e.stopPropagation(); egg(id); };
      g.appendChild(d);
    }
    P.appendChild(g);
  }

  // ---- results card
  const hash = s => { let h = 7; for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 46649; return h.toString(36).toUpperCase().padStart(3, '0'); };
  function results(final) {
    const P = parts(), t = total(), T = tier(t), nx = nextTier(t), F = filed();
    const max = Math.max(200, ...P.map(p => Math.abs(p.v)));
    const bits = BADGES.map(b => b.ok() ? 1 : 0), code = parseInt(bits.join(''), 2).toString(36).toUpperCase();
    const names = window.Opening && Opening.badge ? Opening.byline : (F ? F.names : '');
    const caseNo = `BMC-${t}-${code}-${hash(names + '|' + t + '|' + code + '|' + S.eggs.length)}`;
    let o = $('scRes'); if (!o) { o = document.createElement('div'); o.id = 'scRes'; document.body.appendChild(o); stop(o); o.addEventListener('click', e => { if (e.target === o) o.classList.remove('on'); }); }
    const ivRows = BOSSES.map(w => { const b = boss(w); return `<details style="margin:2px 0"><summary>${NAME[w]}: ${b.pos + b.neg} points</summary><div style="font-size:14px;padding-left:16px">${b.rows.filter(r => r[1]).map(r => `${r[0]}: +${r[1]}`).join(' &middot; ') || 'Not questioned yet.'}${b.neg ? ` &middot; Credibility lost: ${b.neg}` : ''}</div></details>`; }).join('');
    o.innerHTML = ezh(`<div class="p"><h2>${final ? 'Case Closed' : 'Your Detective Score so far'}</h2>
      <div class="tot">${t.toLocaleString()}</div><div class="tier">${rankPill(T, true)}${nx ? ` &middot; ${nx[0] - t} more for ${nx[1]}` : ' &middot; the top of the force'}</div>
      <div class="bars">${P.filter(p => p.v || p.k === 'ev' || p.k === 'egg').map(p => `<span>${p.cat}: ${p.label}</span><span><i class="${p.v < 0 ? 'neg' : ''}" style="width:${Math.round(Math.abs(p.v) / max * 100)}%"></i></span><span>${p.v > 0 ? '+' : ''}${p.v}</span>`).join('')}</div>
      <div style="font-size:14px;color:#5a4426">Clues examined: ${S.ex.filter(id => ALL_CLUES.includes(id)).length} of ${ALL_CLUES.length} &middot; Lie-breakers: ${S.lb.length} of ${BREAKERS().length} &middot; Curiosities: ${S.eggs.length} of ${Object.keys(EGGS).length}</div>
      <div class="ivs">${ivRows}</div>
      <div class="badges">${BADGES.map(b => `<div class="bd ${b.ok() ? '' : 'no'}"><svg viewBox="0 0 64 64">${b.svg}</svg><b>${b.name}</b>${b.how}</div>`).join('')}</div>
      ${final ? `<div class="case">${window.Opening && Opening.badge ? `<span style="float:left;width:58px;margin:-2px 10px 0 0">${Opening.badgeSVG(Opening.badge)}</span>` : ''}Case number: <b>${caseNo}</b><br><small style="font-family:Georgia">${window.Opening && Opening.badge ? Opening.byline + ' &middot; write your badge number and this case number on your worksheet' : 'write this number on your worksheet for your teacher'}</small></div>` : '<p style="font-size:14px;text-align:center;margin:6px 0 0">Your case number appears when you file your story.</p>'}
      <p style="font-size:13px;color:#5a4426;margin:8px 0 0">Your score never depends on which man you named. It counts what you found, how you questioned, and whether you beat the <i>Wire</i>. "Pinkerton-grade" is after the Pinkerton National Detective Agency, the most famous private detectives of the day.</p>
      <div class="noprint"><button id="scPrint">Print</button><button id="scClose">${final ? 'Close' : 'Back to the case'}</button></div></div>`);
    o.querySelector('#scClose').onclick = e => { e.stopPropagation(); o.classList.remove('on'); };
    o.querySelector('#scPrint').onclick = e => { e.stopPropagation(); print(); };
    o.classList.add('on');
    return caseNo;
  }

  addEventListener('bmc:badge', () => { shown = null; hud(); });
  setInterval(tick, 600);
  addEventListener('load', () => setTimeout(tick, 400));
  setTimeout(tick, 1600);

  window.Score = {
    EGGS, egg, curiosities, results, total, tier, parts, badges: () => BADGES.map(b => [b.name, b.ok()]),
    get found() { return S.eggs.slice(); },
    get examined() { return S.ex.slice(); },
    eggTitle: id => EGGS[id] && EGGS[id].title,
    reset() { localStorage.removeItem(KEY); },
  };
})();
