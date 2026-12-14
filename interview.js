// Gamified interviews with the four powerful suspects (Morgan, Baer, Armour, Taft), and their chiptune themes.
// Composure bar (his) and Credibility badges (the pair's: 3 minus Intrigue's patience marks), a testimony to
// press or challenge, two reads (Believe / Doubt), one policy question he throws back, and a crack at 0.
// Cracking him means he admits his lie. It does NOT mean he sent the gun: the open verdict is unchanged.
(function () {
  const KEY = 'bmcIv1';
  const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js): t = plain text, h = HTML
  const S = JSON.parse(localStorage.getItem(KEY) || '{}');
  const save = () => localStorage.setItem(KEY, JSON.stringify(S));
  const st = who => S[who] || (S[who] = { comp: 100, nerve: [], reads: {}, quiz: null, cracked: false, grade: null, lieHit: false });
  const muted = () => !!(window.BMCAudio && BMCAudio.muted);

  // ---- what each man says. Testimony lines are the game's fiction; quiz answers and bonus facts are the record.
  const D = {
    morgan: {
      lie: 2, breaker: 'telegram',
      intro: 'Very well. I will say it once, Detective, so listen.',
      lines: [
        { text: 'I came west to look at the new railroad terminals. Business, nothing more.', press: 'Business with whom? Partners. Men I have known for thirty years. That is all you need to know.', nerve: true },
        { text: 'I dined here with friends and heard the news at a quarter past eight, like everyone else.', press: 'Ask the headwaiter. I did not leave the dining room.' },
        { text: 'I have nothing to do with the Colonel\'s campaign. Not one dollar of my firm\'s money is in it.', press: 'Not one dollar, I said. What my partners do with their own money is their affair.', nerve: true },
      ],
      read1: { truth: true, yes: 'He did save the banks in 1907; that much is the record. He nods, as if you had passed a test.', no: 'He smiles. "Read a newspaper from 1907, Detective. I am the reason your bank opened its doors."' },
      read2: { truth: false, yes: '"Good. Then we understand each other." He relaxes. Too much.', no: 'His jaw tightens. For a moment the great man looks like a cornered one.' },
      quiz: { q: 'Do you even know what the Sherman Act does, Detective?', a: ['It outlaws trusts and combinations that restrain trade. His men used it to break up my Northern Securities.', 'It sets the price of a railroad ticket.', 'It created the Federal Reserve to run the banks.'], right: 0,
        yes: '"...Yes. The law of 1890. Nobody used it on a man like me until Roosevelt." He drums his fingers.', no: '"Wrong. And they let you carry a badge." He looks pleased with himself.' },
      crack: 'Enough. George Perkins, my partner, is paying the Bull Moose bills, and I knew it. I said nothing because it is nobody\'s business.',
      bonus: 'Morgan cracked: his partner George Perkins is one of the biggest money men behind Roosevelt\'s Progressive Party.',
      music: { bpm: 80, lead: -12, wave: 'square', perc: 'march', stacc: false },
    },
    baer: {
      lie: 1, breaker: 'porter_log',
      intro: 'If I must. Write it down and do not waste my time again.',
      lines: [
        { text: 'I arrived on my private car at six, on railroad business.', press: 'The Reading has interests in the West. I do not explain them to policemen.', nerve: true },
        { text: 'I never left my rail car tonight. I was reading.', press: 'The porter brought my supper at seven. After that I was alone. Ask him, if you like.', nerve: true },
        { text: 'The stationmaster knocked at nine and told me about the shooting.', press: 'He was very excited. I was not.' },
      ],
      read1: { truth: true, yes: 'He did take the commission\'s deal: ten percent and a nine-hour day. He hates that you know it.', no: '"Doubt it? Look it up. That commission cost me a fortune."' },
      read2: { truth: false, yes: '"Then we are done." He reaches for his papers a little too quickly.', no: 'He folds his hands to stop them moving. He does not look at you.' },
      quiz: { q: 'And what did his precious commission give my miners in 1902?', a: ['A ten percent raise and a nine-hour day.', 'Their union, recognized, and an eight-hour day.', 'Nothing. The army ran the mines all winter.'], right: 0,
        yes: '"...Correct. And no union. Remember that part." His voice is tight.', no: '"Wrong. They never got their union from me. Do your homework, Detective."' },
      crack: 'Fine! I left the car. I went to the Gilpatrick to hear what he would say about men like me. I was in the lobby when the shot went off.',
      bonus: 'Baer cracked: the 1902 coal strike commission gave miners a 10% raise and a 9-hour day, but never recognized their union.',
      music: { bpm: 100, lead: 0, wave: 'square', perc: 'cart', stacc: false },
    },
    armour: {
      lie: 1, breaker: 'company_letter',
      intro: 'Quickly, then. The night shift does not stop for policemen.',
      lines: [
        { text: 'I came up from Chicago on the afternoon train to look over the plant.', press: 'We may buy into it. That is all I will say about it.' },
        { text: 'I have no quarrel with the Colonel. Politics is no concern of a packer\'s.', press: 'The industry made its views known in Washington, as every industry does. That is not a quarrel.', nerve: true },
        { text: 'I was down on the killing floor from eight until your men came in.', press: 'Ask the foreman. I stood by the scale the whole time. Ask anyone. Anyone at all.', nerve: true },
      ],
      read1: { truth: true, yes: 'His own government\'s inspectors did confirm much of The Jungle. He looks at the wet floor.', no: '"Doubt it if you like. Our sales overseas fell through the floor all the same."' },
      read2: { truth: false, yes: '"Sensible man." He dabs his forehead. It is cold in here.', no: 'A drop of sweat runs down his temple. In a cold room.' },
      quiz: { q: 'What does the Meat Inspection Act actually require, then, if you are so clever?', a: ['Government inspectors check the animals and the carcasses, and stamp the meat that passes.', 'Every can must have its price printed on the lid.', 'All meat must be sold through government shops.'], right: 0,
        yes: '"...Yes. Government men, in my plant, every day." He spits the words.', no: '"Wrong. Go home and read the label on your sausage."' },
      crack: 'All right! We fought that law with everything we had. The packers hate his inspectors, and I hate him for sending them.',
      bonus: 'Armour cracked: the big packers lobbied hard against the 1906 Meat Inspection Act before it passed.',
      music: { bpm: 128, lead: 0, wave: 'square', perc: 'cleaver', stacc: true },
    },
    taft: {
      lie: 1, breaker: 'program',
      intro: 'Of course, Detective. A President has nothing to hide.',
      lines: [
        { text: 'I am here for a quiet dinner with friends of the party, nothing more.', press: 'A President may dine where he likes, Detective.', nerve: true },
        { text: 'Theodore and I are still friends, whatever the papers say.', press: 'We have had our differences. Friends do. I would rather not discuss the convention.', nerve: true },
        { text: 'My secretary brought me the news, and I telegraphed the Colonel at once.', press: 'To wish him a quick recovery. I meant every word of it.' },
      ],
      read1: { truth: true, yes: 'He did call Roosevelt a rat in a corner, and he does seem sorry. You believe that much.', no: '"I said it, Detective. In public. You may doubt my wisdom but not my words."' },
      read2: { truth: false, yes: '"Splendid." He beams. The beam does not reach his eyes.', no: 'He shifts in the chair, which complains. He does not answer at once.' },
      quiz: { q: 'You seem a clever young man. Tell me: why did Theodore form his Bull Moose Party?', a: ['My people won the Republican convention for me, so he walked out and started his own party.', 'The Democrats would not nominate him.', 'He wanted to abolish the tariff.'], right: 0,
        yes: '"...Quite right. He could not bear to lose." He looks less amused.', no: '"No, no. He lost the convention to me and could not stand it. Do read the papers."' },
      crack: 'No. We are not friends. Not since Chicago. He calls me a fathead, and I call him a dangerous egotist. There.',
      bonus: 'Taft cracked: by 1912 the old friends were trading insults on the campaign trail; Roosevelt called Taft a "fathead."',
      music: { bpm: 96, lead: 0, wave: 'square', perc: 'fanfare', stacc: false, sour: true },
    },
  };

  // ---- chiptune: one 8-bar boss motif in A minor, a variation per man
  const LEAD = [[0, null, 3, null, 7, 5, 3, null], [2, null, -2, null, 0, null, null, null], [0, null, 3, null, 7, 8, 7, null], [10, null, 8, 7, 5, null, null, null],
                [3, null, 5, null, 7, null, 3, null], [2, null, 3, 2, 0, null, -2, null], [-4, null, 0, null, 3, null, 2, null], [0, null, null, null, -5, null, -1, null]];
  const ROOT = [0, -2, 0, -4, 3, -2, -4, -5];
  const MAJ = n => n === null ? null : n + ([3, 8, 10].includes(((n % 12) + 12) % 12) ? 1 : 0);   // minor third/sixth/seventh -> major
  const M = { ac: null, out: null, timer: null, step: 0, next: 0, who: null, mul: 1, noise: null };
  const hz = n => 440 * Math.pow(2, n / 12);
  function ctx() {
    if (!M.ac) { M.ac = new (window.AudioContext || window.webkitAudioContext)(); M.out = M.ac.createGain(); M.out.gain.value = 0; M.out.connect(M.ac.destination);
      const b = M.ac.createBuffer(1, M.ac.sampleRate, M.ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; M.noise = b; }
    if (M.ac.state === 'suspended') M.ac.resume();
    return M.ac;
  }
  function tone(type, n, t, dur, v) {
    const o = M.ac.createOscillator(), g = M.ac.createGain(); o.type = type; o.frequency.value = hz(n);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + 0.006); g.gain.setValueAtTime(v, t + dur * 0.7); g.gain.linearRampToValueAtTime(0, t + dur);
    o.connect(g); g.connect(M.out); o.start(t); o.stop(t + dur + 0.02);
  }
  function hiss(t, dur, v, f, type = 'highpass') {
    const s = M.ac.createBufferSource(), fl = M.ac.createBiquadFilter(), g = M.ac.createGain(); s.buffer = M.noise; fl.type = type; fl.frequency.value = f;
    g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur); s.connect(fl); fl.connect(g); g.connect(M.out); s.start(t, Math.random() * 0.5); s.stop(t + dur + 0.02);
  }
  function kick(t, v) {
    const o = M.ac.createOscillator(), g = M.ac.createGain(); o.frequency.setValueAtTime(130, t); o.frequency.exponentialRampToValueAtTime(42, t + 0.14);
    g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.18); o.connect(g); g.connect(M.out); o.start(t); o.stop(t + 0.2);
  }
  function stepOnce(t, s, P, dur) {
    const bar = (s >> 3) & 7, i = s & 7, sour = P.sour && bar < 4;
    let n = LEAD[bar][i]; if (sour) n = MAJ(n);
    if (n !== null) { let k = 1; while (i + k < 8 && LEAD[bar][i + k] === null) k++;
      const len = P.stacc ? dur * 0.4 : dur * k * 0.92; tone(P.wave, n + P.lead, t, len, 0.11); if (sour) tone('square', n + P.lead + 12, t, len * 0.8, 0.04); }
    let r = ROOT[bar]; if (sour && r === 3) r = 4;
    if (P.perc === 'cart' ? true : i % 2 === 0) tone('triangle', r - 24, t, dur * (P.perc === 'cart' ? 0.8 : 1.8), 0.22);
    if (P.perc === 'march') { if (i === 0 || i === 4) kick(t, 0.5); if (i === 2 || i === 6) hiss(t, 0.12, 0.12, 1800); if (i % 2 === 0) tone('square', r - 36, t, dur * 1.6, 0.05); }
    if (P.perc === 'cart') { if (i % 2) hiss(t, 0.07, 0.14, 900, 'lowpass'); if (i === 0 || i === 4) kick(t, 0.45); if (i === 3 || i === 7) hiss(t, 0.04, 0.08, 4500); }
    if (P.perc === 'cleaver') { if (i % 2) hiss(t, 0.025, 0.13, 6500); if (i === 0 || i === 4) kick(t, 0.4); if (i === 7) hiss(t + dur / 2, 0.02, 0.1, 7000); }
    if (P.perc === 'fanfare') { if (i === 0 || i === 4) kick(t, 0.45); if ((bar === 3 || bar === 7) && i >= 6) { hiss(t, 0.05, 0.1, 2500); hiss(t + dur / 2, 0.05, 0.1, 2500); } else if (i === 2 || i === 6) hiss(t, 0.1, 0.09, 2200); }
  }
  function play(who) {
    if (!D[who] || M.who === who) return;
    try { ctx(); } catch (e) { return; }
    stop(true); M.who = who; M.step = 0; M.next = M.ac.currentTime + 0.1;
    M.out.gain.cancelScheduledValues(M.ac.currentTime); M.out.gain.setTargetAtTime(muted() ? 0 : 0.5, M.ac.currentTime, 0.3);
    const P = D[who].music;
    M.timer = setInterval(() => {
      M.out.gain.setTargetAtTime(muted() ? 0 : 0.5, M.ac.currentTime, 0.1);
      const dur = 60 / P.bpm / 2 / M.mul;
      while (M.next < M.ac.currentTime + 0.15) { stepOnce(M.next, M.step, P, dur); M.next += dur; M.step = (M.step + 1) % 64; }
    }, 30);
  }
  function stop(now) {
    clearInterval(M.timer); M.timer = null; M.who = null;
    if (M.ac && M.out) { M.out.gain.cancelScheduledValues(M.ac.currentTime); M.out.gain.setTargetAtTime(0, M.ac.currentTime, now ? 0.02 : 0.4); }
  }
  function jingle() {
    try { ctx(); } catch (e) { return; }
    stop(true); if (muted()) return;
    const t = M.ac.currentTime + 0.05; M.out.gain.cancelScheduledValues(t); M.out.gain.setValueAtTime(0.6, t);
    [3, 7, 10, 15].forEach((n, k) => { tone('square', n, t + k * 0.11, k === 3 ? 0.6 : 0.1, 0.13); tone('square', n + 12, t + k * 0.11, k === 3 ? 0.6 : 0.1, 0.04); });
    tone('triangle', -21, t + 0.33, 0.6, 0.25); kick(t + 0.33, 0.5);
  }

  // ---- HUD, tells, finisher
  const css = document.createElement('style');
  css.textContent = `
#ivHud{margin-top:calc(var(--u)*8);display:flex;gap:calc(var(--u)*22);align-items:center;font:calc(var(--u)*15)/1 "IM Fell English SC",Georgia,serif;color:#c99a4b;letter-spacing:.06em}
#ivHud .bar{width:calc(var(--u)*260);height:calc(var(--u)*14);border:calc(var(--u)*1.5) solid #b8893c;background:#1a120b;border-radius:calc(var(--u)*3);margin-top:calc(var(--u)*4);overflow:hidden;box-shadow:0 0 calc(var(--u)*6) rgba(0,0,0,.6) inset}
#ivHud .bar i{display:block;height:100%;width:100%;background:linear-gradient(#f4d98a,#c99a4b 55%,#8a5f22);transition:width .6s cubic-bezier(.2,.9,.3,1)}
#ivHud .bar.low i{background:linear-gradient(#f0a070,#b8502c 55%,#6a2412)}
#ivHud .badges{display:flex;gap:calc(var(--u)*6);margin-top:calc(var(--u)*4)}
#dlgPlate #ivHud .badges svg{position:static;left:auto;top:auto;width:calc(var(--u)*26);height:calc(var(--u)*28);transition:opacity .4s,filter .4s}
#ivHud .badges svg.lost{opacity:.25;filter:grayscale(1)}
#dlg.ivTell #dlgPortrait{animation:ivTell 1.8s ease-in-out}
@keyframes ivTell{0%,100%{transform:none}18%{transform:translateX(-.8%) rotate(-.7deg)}36%{transform:translateX(.6%)}54%{transform:translateX(-.4%) rotate(.5deg)}72%{transform:translateX(.2%)}}
#ivSweat{position:absolute;left:calc(var(--u)*330);top:calc(var(--u)*250);width:calc(var(--u)*12);height:calc(var(--u)*18);border-radius:50% 50% 50% 50%/60% 60% 40% 40%;background:radial-gradient(circle at 35% 35%,#fff,#bfe0ff 40%,rgba(140,190,240,.5));opacity:0;pointer-events:none}
#dlg.ivTell #ivSweat{animation:ivSweat 1.8s ease-in forwards}
@keyframes ivSweat{0%{opacity:0;transform:translateY(0)}20%{opacity:.95}100%{opacity:0;transform:translateY(calc(var(--u)*70))}}
#dlg.ivShake{animation:ivShake .5s linear}
@keyframes ivShake{0%,100%{transform:none}10%{transform:translate(-1.2%,.6%)}30%{transform:translate(1.1%,-.8%)}50%{transform:translate(-.8%,.4%)}70%{transform:translate(.6%,-.3%)}90%{transform:translate(-.3%,.2%)}}
#dlg.ivCracked #dlgPortrait{transform:translateY(5%) rotate(-2.5deg)!important;filter:grayscale(.45) brightness(.8) drop-shadow(calc(var(--u)*10) 0 calc(var(--u)*18) rgba(0,0,0,.6));transition:transform 1.6s cubic-bezier(.3,.7,.2,1),filter 1.6s}
#ivSlam{position:absolute;left:50%;top:38%;transform:translate(-50%,-50%) scale(2.4) rotate(-4deg);font:400 calc(var(--u)*110)/1 "IM Fell English SC",Georgia,serif;color:#f4d98a;text-shadow:0 0 calc(var(--u)*30) rgba(255,120,40,.8),calc(var(--u)*4) calc(var(--u)*4) 0 #5a1608;opacity:0;pointer-events:none;letter-spacing:.04em;white-space:nowrap}
#ivSlam.on{animation:ivSlam 2.2s cubic-bezier(.2,.9,.3,1) forwards}
@keyframes ivSlam{0%{opacity:0;transform:translate(-50%,-50%) scale(2.4) rotate(-4deg)}14%{opacity:1;transform:translate(-50%,-50%) scale(1) rotate(-4deg)}75%{opacity:1}100%{opacity:0;transform:translate(-50%,-50%) scale(1.04) rotate(-4deg)}}
#ivTimer{height:calc(var(--u)*8);background:#2a1f14;border:calc(var(--u)*1) solid #b8893c;border-radius:calc(var(--u)*4);margin-top:calc(var(--u)*10);max-width:calc(var(--u)*1100);overflow:hidden}
#ivTimer i{display:block;height:100%;background:linear-gradient(90deg,#a8432c,#e0a94f);width:100%}
#ivCard{position:absolute;right:calc(var(--u)*110);top:calc(var(--u)*120);width:calc(var(--u)*440);padding:calc(var(--u)*22) calc(var(--u)*28);background:#f1e6cc;color:#2a1e14;border:calc(var(--u)*3) double #8a5f22;box-shadow:0 calc(var(--u)*16) calc(var(--u)*40) rgba(0,0,0,.6);font:calc(var(--u)*22)/1.35 "IM Fell English",Georgia,serif;transform:rotate(1.5deg) translateY(-30%);opacity:0;transition:all .5s cubic-bezier(.2,.9,.3,1);cursor:pointer}
#ivCard.on{opacity:1;transform:rotate(1.5deg)}
#ivCard h3{margin:0 0 calc(var(--u)*6);font:400 calc(var(--u)*26)/1 "IM Fell English SC",Georgia,serif;letter-spacing:.04em}
#ivCard .g{float:right;font:400 calc(var(--u)*86)/.9 "IM Fell English SC",Georgia,serif;color:#a8432c;margin:calc(var(--u)*-4) 0 0 calc(var(--u)*12)}
#ivCard small{display:block;margin-top:calc(var(--u)*8);color:#6b5236;font-style:italic}
.ivKind{font:italic calc(var(--u)*19)/1 "IM Fell English",serif;color:#8a5f22;display:block;margin-bottom:calc(var(--u)*4)}`;
  document.head.appendChild(css);
  const $ = id => document.getElementById(id);
  const BADGE = '<svg viewBox="0 0 24 26"><path d="M12 1l9 4v7c0 6-4 10-9 13C7 22 3 18 3 12V5z" fill="#c99a4b" stroke="#5a3a14" stroke-width="1.4"/><path d="M12 7l1.6 3.4 3.7.4-2.8 2.5.8 3.7L12 15.2 8.7 17l.8-3.7-2.8-2.5 3.7-.4z" fill="#5a3a14"/></svg>';

  let A = null, who = null, line = -1;   // A: the dialog's hooks from game.js
  const cred = () => 3 - (window.Intrigue ? Intrigue.marks(who) : 0);
  function hud() {
    let h = $('ivHud');
    if (!who) { if (h) h.remove(); return; }
    if (!h) { h = document.createElement('div'); h.id = 'ivHud'; $('dlgPlate').appendChild(h); }
    const s = st(who);
    h.innerHTML = ezh(`<div><span>Composure</span><div class="bar${s.comp <= 35 ? ' low' : ''}"><i style="width:${Math.max(0, s.comp)}%"></i></div></div>
      <div><span>Credibility</span><div class="badges">${[0, 1, 2].map(k => BADGE.replace('<svg', `<svg class="${k < cred() ? '' : 'lost'}"`)).join('')}</div></div>`);
    if (!$('ivSweat')) { const sw = document.createElement('div'); sw.id = 'ivSweat'; $('dlg').appendChild(sw); }
    M.mul = 1 + 0.25 * (1 - Math.max(0, s.comp) / 100);
  }
  function tell() { const d = $('dlg'); d.classList.remove('ivTell'); void d.offsetWidth; d.classList.add('ivTell'); setTimeout(() => d.classList.remove('ivTell'), 1900); }
  function chip(pct, why) {
    const s = st(who); if (s.cracked) return;
    s.comp = Math.max(0, s.comp - pct); save(); hud();
    if (why) A.toast(why + `  (Composure -${pct}%)`);
    if (s.comp <= 0) setTimeout(crack, 900);
  }
  function grade(s) {
    const sc = cred() + (s.reads.r1 ? 1 : 0) + (s.reads.r2 ? 1 : 0) + (s.quiz ? 1 : 0);
    return sc >= 6 ? 'S' : sc === 5 ? 'A' : sc >= 3 ? 'B' : 'C';
  }
  function crack() {
    const s = st(who); if (s.cracked) return;
    s.cracked = true; s.grade = grade(s); save();
    const d = $('dlg'); d.classList.add('ivShake'); setTimeout(() => d.classList.remove('ivShake'), 600);
    let sl = $('ivSlam'); if (!sl) { sl = document.createElement('div'); sl.id = 'ivSlam'; d.appendChild(sl); }
    sl.textContent = ez('Contradiction!'); sl.classList.remove('on'); void sl.offsetWidth; sl.classList.add('on');
    jingle(); d.classList.add('ivCracked');
    if (window.Casebook) Casebook.jot('crack_' + who, D[who].bonus, ['motive']);
    A.node('_crack', { face: 'worried', text: D[who].crack, choices: () => [['...', () => { card(); A.say('_menu'); }]] });
    setTimeout(() => A.say('_crack'), 1300);
  }
  function card() {
    const s = st(who); let c = $('ivCard'); if (!c) { c = document.createElement('div'); c.id = 'ivCard'; $('dlg').appendChild(c); c.onclick = e => { e.stopPropagation(); c.classList.remove('on'); }; }
    c.innerHTML = ezh(`<span class="g">${s.grade}</span><span class="ivKind">Interview closed</span><h3>${A.name()}</h3>
      Credibility kept: ${cred()} of 3<br>Reads right: ${(s.reads.r1 ? 1 : 0) + (s.reads.r2 ? 1 : 0)} of 2<br>His question: ${s.quiz ? 'answered' : 'missed'}
      <small>He admitted his lie. That is not the same as sending the gun. A fact went in your notepad.</small>`);
    c.classList.add('on'); setTimeout(() => c.classList.remove('on'), 9000);
  }
  function read(k) {   // Believe / Doubt after a key answer
    const R = D[who][k], s = st(who);
    return [['Read him: I believe that.', () => resolve(true)], ['Read him: I don\'t buy it.', () => resolve(false)]];
    function resolve(b) {
      const ok = b === R.truth; s.reads[k === 'read1' ? 'r1' : 'r2'] = ok; save();
      A.node('_read', { face: ok ? 'worried' : 'point', text: b ? R.yes : R.no, choices: k === 'read1' && st(who).quiz === null ? () => [['...', fight]] : null });
      A.say('_read'); if (ok) chip(15, 'A good read.'); else dispatchEvent(new Event('bmc:wrong'));
      if (k === 'read2' && s.lieHit && !s.cracked && s.comp > 0) setTimeout(() => chip(s.comp, 'His story is out, and his lie is broken.'), ok ? 1400 : 600);
    }
  }
  let qTimer = null;
  function fight() {   // he throws a policy question back: 15 seconds
    const Q = D[who].quiz;
    A.node('_fight', { face: 'point', text: '"' + Q.q + '"', choices: () => Q.a.map((t, k) => [t, () => answer(k === Q.right)]), onShown: () => {
      let t0 = performance.now(), bar = document.createElement('div'); bar.id = 'ivTimer'; bar.innerHTML = '<i></i>'; $('dlgChoices').after(bar);
      clearInterval(qTimer); qTimer = setInterval(() => { const f = 1 - (performance.now() - t0) / 15000; const i = bar.querySelector('i'); if (i) i.style.width = Math.max(0, f * 100) + '%'; if (f <= 0) answer(false, true); }, 100);
    } });
    A.say('_fight');
    function answer(ok, timeout) {
      clearInterval(qTimer); const b = $('ivTimer'); if (b) b.remove();
      if (st(who).quiz !== null) return;
      st(who).quiz = ok; save();
      if (ok) { A.node('_ans', { face: 'worried', text: Q.yes }); A.say('_ans'); chip(15, 'He didn\'t expect you to know that.'); return; }
      const w = window.Intrigue ? Intrigue.wrong(who) : null; hud();
      A.node('_ans', { face: 'point', text: (timeout ? '"Cat got your tongue?" ' : '') + Q.no, end: !!(w && w.out) }); A.say('_ans');
      A.toast(w && w.out ? 'Thrown out! You lost the last of your credibility.' : 'Credibility -1');
    }
  }
  function testimony() {
    const T = D[who];
    A.node('testimony', { face: 'neutral', text: T.intro, choices: () => [['Go on.', () => A.say('t0')]] });
    T.lines.forEach((L, k) => {
      const last = k === T.lines.length - 1;
      A.node('t' + k, { face: 'neutral', text: `(${k + 1} of ${T.lines.length}) ${L.text}`, onShown: () => { line = k; }, choices: () => [
        ['Press him on that.', () => { const s = st(who), first = L.nerve && !s.nerve.includes(k);
          A.node('p' + k, { face: L.nerve ? 'worried' : 'neutral', text: L.press, choices: () => [['Back to his statement.', () => A.say('t' + k)]] });
          A.say('p' + k); if (L.nerve) tell(); if (first) { s.nerve.push(k); save(); chip(10, 'That hit a nerve.'); } }],
        ['Challenge it with evidence from your bag…', () => { line = k; window.Casebook && Casebook.openBag(A.name()); }],
        [last ? 'That\'s everything?' : 'Go on.', () => A.say(last ? 'tend' : 't' + (k + 1))],
      ] });
    });
    A.node('tend', { face: 'neutral', text: 'That is everything. Are we finished?', onShown: () => { tell(); const s = st(who); s.told = true; save(); if (s.lieHit && !s.cracked && s.reads.r2 !== undefined) chip(s.comp, 'His story is out, and his lie is broken.'); }, choices: () => st(who).reads.r2 === undefined ? read('read2') : null });
  }
  window.Interview = {
    D, play, stop, jingle,
    isSuspect: w => !!D[w],
    get active() { return !!who; },
    // called by openDialog for a suspect: adds the testimony and wires the reads into his existing answers
    attach(w, api) {
      A = api; who = w; line = -1; const s = st(w); const DLG = api.dlg();
      testimony();
      const labels = {}; for (const [k, v] of Object.entries(DLG.labels)) { if (k === 'bye') labels.testimony = 'Walk me through your evening, one thing at a time.'; labels[k] = v; }
      DLG.labels = labels; DLG.after = Object.assign({}, DLG.after, { testimony: 'quarrel' });
      if (DLG.nodes.quarrel2) { const q2 = DLG.nodes.quarrel2; q2.choices = () => st(who).reads.r1 === undefined ? read('read1') : null; q2.onShown = () => { if (st(who).reads.r1 === undefined) tell(); }; }
      A.node('_menu', { face: 'neutral', text: s.cracked ? 'Is there anything else, Detective?' : 'Anything else?' });
      $('dlg').classList.toggle('ivCracked', !!s.cracked);
      $('dlgRole').textContent = ez(DLG.role);   // credibility badges replace the patience dots
      hud(); play(w);
    },
    detach() { who = null; clearInterval(qTimer); const b = $('ivTimer'); if (b) b.remove(); hud(); $('dlg').classList.remove('ivCracked'); stop(); },
    refresh: hud,
    // evidence shown during an interview: the right item on the lie line breaks him open
    onPresent(item, hit) {
      if (!who) return; hud();
      if (!hit && !st(who).lieHit) { st(who).missed = true; save(); }
      if (hit && !st(who).lieHit) { st(who).lieHit = true; if (line === D[who].lie && !st(who).missed) { st(who).offguard = true; setTimeout(() => A.toast('Caught off guard! The right evidence, on the very line, first try. (+60)'), 2200); } save(); chip(line === D[who].lie ? 50 : 35, line === D[who].lie ? 'Caught in the lie!' : 'Caught out.'); const s = st(who); if (s.told && s.reads.r2 !== undefined && !s.cracked && s.comp > 0) setTimeout(() => chip(s.comp, 'His story is out, and his lie is broken.'), 1200); }
    },
    rankPts() { return Object.values(S).reduce((a, s) => a + ({ S: 3, A: 2, B: 1 }[s.grade] || 0), 0); },
    cracked() { return Object.keys(S).filter(k => S[k].cracked); },
    state: w => S[w],
    reset() { localStorage.removeItem(KEY); },
  };
})();
