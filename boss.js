// Suspect introductions: the first time the detective walks up to Morgan, Baer, Armour or Taft, the room dims,
// the camera leans in, a brass-and-drum sting plays, the key art slides in and a police-file dossier types on,
// stamped PERSON OF INTEREST. Once per suspect per case (localStorage bmcBoss1). No game time. Skip after 1 s.
(() => {
  const KEY = 'bmcBoss1';
  const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js): t = plain text, h = HTML
  const seen = new Set(JSON.parse(localStorage.getItem(KEY) || '[]'));
  const BOSS = {
    morgan: { name: 'J. P. MORGAN', sub: 'The Man Who Owns Wall Street',
      frames: { dir: 'assets/bosses/morgan_anim/', seq: [['A_low.jpg', 0.7], ['B_raise.jpg', 0.5], ['C_puff.jpg', 0.6], ['D_exhale.jpg', 1.1]], loop: 2,
        glow: { frame: 2, at: [0.574, 0.422] }, smoke: { frame: 3, at: [0.65, 0.37] }, mask: [0.6, 0.38, 0.27, 0.36] },
      lines: [
      'Banker. With his partners, sits on the boards of 112 companies worth $22 billion (Pujo Committee, 1912).',
      'In 1895 he lent the U.S. government gold to keep it from going broke.',
      'Roosevelt broke up his railroad trust in 1904.'] },
    baer: { name: 'GEORGE F. BAER', sub: 'The Coal King',
      frames: { dir: 'assets/bosses/baer_anim/', seq: [['A_rest.jpg', 0.7], ['B_curl.jpg', 0.5], ['C_grip.jpg', 0.6], ['D_hold.jpg', 1.1]], loop: 3,
        fx: [{ frame: 2, type: 'coal', at: [0.69, 0.8] }], mask: [0.68, 0.62, 0.34, 0.5] },
      lines: [
      'President of the Reading Railroad and its coal mines.',
      'In 1902 he refused to bargain with 147,000 striking miners.',
      "He wrote that God had given men like him control of the nation's property."] },
    armour: { name: 'J. OGDEN ARMOUR', sub: 'The Beef Trust',
      frames: { dir: 'assets/bosses/armour_anim/', seq: [['A_folded.jpg', 0.7], ['B_unfold.jpg', 0.5], ['C_tip.jpg', 0.6], ['D_smirk.jpg', 1.1]], loop: 3,
        fx: [{ frame: 3, type: 'steam', at: [0.6, 0.32] }], mask: [0.66, 0.55, 0.36, 0.6] },
      lines: [
      'Heir to one of the biggest meatpacking companies in the world.',
      'The government said he and other packers fixed prices; the Supreme Court agreed in 1905.',
      'The Jungle (1906) showed the country what happened inside plants like his.'] },
    taft: { name: 'WILLIAM HOWARD TAFT', sub: 'The President',
      frames: { dir: 'assets/bosses/taft_anim/', seq: [['A_raise.jpg', 0.7], ['B_down.jpg', 0.5], ['C_slam.jpg', 0.6], ['D_glare.jpg', 1.1]], loop: 3,
        fx: [{ frame: 2, type: 'slam', at: [[0.52, 0.85], [0.9, 0.85]] }], mask: [0.7, 0.5, 0.34, 0.55] },
      lines: [
      '27th President of the United States.',
      "Roosevelt's hand-picked successor in 1908, now his bitter rival.",
      'In June he took the Republican nomination Roosevelt wanted.'] },
  };
  const css = `
#boss{position:fixed;inset:0;z-index:60;pointer-events:none;opacity:0;transition:opacity .5s}
#boss.on{pointer-events:auto;opacity:1}
#boss .fr{position:absolute;inset:0;background:center/cover no-repeat;opacity:0;transition:opacity .2s linear}
#boss .fr.on{opacity:1}
#boss .glow{position:absolute;width:5vw;height:5vw;margin:-2.5vw 0 0 -2.5vw;border-radius:50%;background:radial-gradient(circle,rgba(255,190,90,.95) 0,rgba(255,120,30,.45) 30%,rgba(255,90,20,0) 70%);mix-blend-mode:screen;opacity:0;transition:opacity .25s}
#boss canvas.smoke{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
#boss .vig{position:absolute;inset:0;background:radial-gradient(ellipse at 70% 50%,rgba(0,0,0,0) 20%,rgba(0,0,0,.85) 75%)}
#boss .art{position:absolute;inset:0;background:#0b0d0e center/cover no-repeat;transform:translateX(100%);transition:transform .55s cubic-bezier(.2,.8,.25,1)}
#boss.art-in .art{transform:none}
#boss .art::after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,9,10,.92) 0%,rgba(8,9,10,.7) 38%,rgba(8,9,10,0) 60%)}
#boss .txt{position:absolute;left:5.5%;top:13%;width:44%;color:#efe2c4;font-family:"IM Fell English",Georgia,serif}
#boss h1{font:400 clamp(34px,5.2vw,86px)/1 "IM Fell English SC","IM Fell English",Georgia,serif;letter-spacing:.04em;margin:0;opacity:0;transform:scale(1.7);transform-origin:left center;transition:transform .22s cubic-bezier(.3,1.6,.5,1),opacity .12s;text-shadow:0 3px 0 #000,0 0 24px rgba(0,0,0,.8)}
#boss.title h1{opacity:1;transform:none}
#boss .rule{height:4px;margin:2.2vh 0 1.6vh;background:linear-gradient(90deg,#8a6a2c,#f3d58a,#8a6a2c 70%,transparent);width:0;transition:width .5s ease-out;box-shadow:0 0 10px rgba(243,213,138,.35)}
#boss.title .rule{width:92%}
#boss .sub{font:italic clamp(18px,2.2vw,36px)/1.2 "IM Fell English",Georgia,serif;color:#e8c47a;opacity:0;transition:opacity .4s}
#boss.title .sub{opacity:1}
#boss .file{margin-top:4vh;padding:2.2vh 2vw;background:rgba(233,220,192,.93);color:#1e1712;border-left:6px solid #8a2a1c;font:clamp(13px,1.3vw,21px)/1.45 "Courier New",Courier,monospace;box-shadow:0 8px 30px rgba(0,0,0,.6);opacity:0;transition:opacity .3s;position:relative;transform:rotate(-.6deg)}
#boss.file-in .file{opacity:1}
#boss .file p{margin:.5em 0;min-height:1.45em}
#boss .file .hd{font-weight:700;letter-spacing:.12em;font-size:.8em;color:#5a1e14;margin:0 0 .6em}
#boss .stamp{position:absolute;right:-1.5vw;bottom:-3.2vh;font:700 clamp(18px,2.2vw,36px)/1 "Courier New",monospace;color:#a8241a;border:4px solid #a8241a;padding:.3em .5em;letter-spacing:.08em;transform:rotate(-9deg) scale(2.2);opacity:0;transition:transform .16s cubic-bezier(.3,1.5,.5,1),opacity .1s;mix-blend-mode:multiply;background:rgba(233,220,192,.15)}
#boss.stamped .stamp{opacity:.92;transform:rotate(-9deg) scale(1)}
#boss .skip{position:absolute;right:2vw;bottom:2vh;font:italic 15px "IM Fell English",Georgia,serif;color:#cdbf9f;opacity:0;transition:opacity .4s}
#boss.can-skip .skip{opacity:.8}
#stage.boss-dim{transition:transform .6s ease-out,filter .6s;filter:saturate(.3) brightness(.62)}
@media (prefers-reduced-motion:reduce){#boss .art,#boss h1,#boss .stamp{transition:none}}`;
  document.head.appendChild(Object.assign(document.createElement('style'), { textContent: css }));
  const el = document.createElement('div'); el.id = 'boss'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-live', 'polite');
  el.innerHTML = ezh('<div class="art"><div class="frs"></div><div class="glow"></div><canvas class="smoke"></canvas></div><div class="vig"></div><div class="txt"><h1></h1><div class="rule"></div><div class="sub"></div><div class="file"><div class="hd">MILWAUKEE POLICE DEPT. &middot; FILE</div><p></p><p></p><p></p><div class="stamp">PERSON OF INTEREST</div></div></div><div class="skip">click to continue</div>');
  document.body.appendChild(el);

  let ac = null;
  const audio = () => { try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume(); } catch (e) { ac = null; } return ac; };
  const muted = () => !!(window.BMCAudio && BMCAudio.muted);
  function sting() {   // a low brass chord swelling under a timpani hit
    const a = audio(); if (!a || muted()) return; const t = a.currentTime + 0.02, out = a.createGain(); out.gain.value = 0.32; out.connect(a.destination);
    const lp = a.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.setValueAtTime(300, t); lp.frequency.linearRampToValueAtTime(1300, t + 0.5); lp.frequency.linearRampToValueAtTime(500, t + 2.4); lp.connect(out);
    for (const [f, d] of [[55, 0], [82.4, 4], [110, -5], [130.8, 3]]) {
      const o = a.createOscillator(), g = a.createGain(); o.type = 'sawtooth'; o.frequency.value = f; o.detune.value = d;
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.22, t + 0.18); g.gain.setValueAtTime(0.22, t + 1.2); g.gain.exponentialRampToValueAtTime(0.001, t + 2.8);
      o.connect(g); g.connect(lp); o.start(t); o.stop(t + 3);
    }
    const n = a.createBufferSource(), b = a.createBuffer(1, a.sampleRate * 1.2, a.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (a.sampleRate * 0.25));
    n.buffer = b; const nf = a.createBiquadFilter(); nf.type = 'lowpass'; nf.frequency.value = 180; const ng = a.createGain(); ng.gain.value = 1.4;
    n.connect(nf); nf.connect(ng); ng.connect(out); n.start(t);
    const k = a.createOscillator(), kg = a.createGain(); k.frequency.setValueAtTime(90, t); k.frequency.exponentialRampToValueAtTime(42, t + 0.5);
    kg.gain.setValueAtTime(0.9, t); kg.gain.exponentialRampToValueAtTime(0.001, t + 0.9); k.connect(kg); kg.connect(out); k.start(t); k.stop(t + 1);
  }
  function thump() { const a = audio(); if (!a || muted()) return; const t = a.currentTime, o = a.createOscillator(), g = a.createGain();
    o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(50, t + 0.15); g.gain.setValueAtTime(0.6, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
    o.connect(g); g.connect(a.destination); o.start(t); o.stop(t + 0.3); }
  function click() { const a = audio(); if (!a || muted()) return; const t = a.currentTime, n = a.createBufferSource(), b = a.createBuffer(1, 600, a.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / 90); n.buffer = b; const g = a.createGain(); g.gain.value = 0.35; const f = a.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 1800;
    n.connect(f); f.connect(g); g.connect(a.destination); n.start(t); }

  let busy = false;
  function play(who, focus, done) {
    const B = BOSS[who]; if (!B || seen.has(who) || busy) { done && done(); return false; }
    busy = true; seen.add(who); localStorage.setItem(KEY, JSON.stringify([...seen]));
    const stage = document.getElementById('stage'), timers = [], at = (ms, f) => timers.push(setTimeout(f, ms));
    let finished = false, typer = null, anim = null;
    const frs = el.querySelector('.frs'), glow = el.querySelector('.glow'), cv = el.querySelector('canvas.smoke');
    frs.innerHTML = ''; glow.style.opacity = 0; cv.getContext('2d').clearRect(0, 0, cv.width, cv.height);
    if (B.frames) {   // painted key frames under the title: a slow loop; only the arm and face region changes, the rest holds still
      const F = B.frames, [mx, my, rx, ry] = F.mask || [0.6, 0.4, 0.3, 0.4];
      const mask = `radial-gradient(ellipse ${rx * 100}% ${ry * 100}% at ${mx * 100}% ${my * 100}%, #000 62%, transparent 100%)`;
      const divs = F.seq.map(([f], i) => { const d = document.createElement('div'); d.className = 'fr'; d.style.backgroundImage = `url(${F.dir}${f})`;
        if (i) { d.style.webkitMaskImage = mask; d.style.maskImage = mask; } frs.appendChild(d); return d; });
      el.querySelector('.art').style.backgroundImage = `url(${F.dir}${F.seq[0][0]})`;
      divs[0].classList.add('on');
      if (F.glow) { glow.style.left = F.glow.at[0] * 100 + '%'; glow.style.top = F.glow.at[1] * 100 + '%'; }
      let k = 0, t0 = performance.now(), parts = [];
      const g = cv.getContext('2d');
      anim = () => {
        if (finished) return;
        const now = performance.now(), hold = F.seq[k][1] * 1000;
        if (now - t0 > hold) { const was = k; k = k + 1 < F.seq.length ? k + 1 : F.loop; t0 = now; divs.forEach((d, i) => d.classList.toggle('on', i === k || i === 0));
          if (k !== was) for (const e of F.fx || []) if (e.frame === k) burst(e); }
        const ph = (now - t0) / hold;
        if (F.glow) glow.style.opacity = k === F.glow.frame ? (0.55 + 0.45 * Math.sin(ph * Math.PI)).toFixed(2) : 0;
        const W = cv.clientWidth, H = cv.clientHeight; if (cv.width !== W) { cv.width = W; cv.height = H; }
        if (F.smoke && k === F.smoke.frame && ph < 0.7) for (let n = 0; n < 2; n++)
          (window.BMC_LOW && Math.random() < 0.6) || parts.push({ x: F.smoke.at[0] * W, y: F.smoke.at[1] * H, vx: -(30 + Math.random() * 40), vy: -(6 + Math.random() * 14), r: 6 + Math.random() * 6, a: 0.22 + Math.random() * 0.12, t: 0 });
        for (const e of F.fx || []) if (e.type === 'steam' && k === e.frame && Math.random() < 0.25)
          (window.BMC_LOW && Math.random() < 0.6) || parts.push({ x: e.at[0] * W + Math.random() * 40, y: e.at[1] * H + Math.random() * 30, vx: -(14 + Math.random() * 16), vy: -(4 + Math.random() * 6), r: 18 + Math.random() * 16, a: 0.12 + Math.random() * 0.06, t: 0, life: 4, grow: 0.5 });
        g.clearRect(0, 0, W, H);
        parts = parts.filter(p => p.t < (p.life || 3.2));
        for (const p of parts) { const L = p.life || 3.2; p.t += 1 / 60; p.x += p.vx / 60; p.y += p.vy / 60; p.vx *= p.drag || 0.992; p.vy += (p.grav || 0) / 60; p.r += p.grow ?? 0.35;
          const al = p.a * Math.min(1, p.t * 3) * (1 - p.t / L), c = p.c || '205,210,215';
          if (p.speck) { g.fillStyle = `rgba(${c},${Math.min(1, al * 3)})`; g.fillRect(p.x, p.y, p.r, p.r); continue; }
          const gr = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r);
          gr.addColorStop(0, `rgba(${c},${al})`); gr.addColorStop(1, `rgba(${c},0)`); g.fillStyle = gr; g.beginPath(); g.arc(p.x, p.y, p.r, 0, 7); g.fill(); }
        requestAnimationFrame(anim);
      };
      // one-off effects: the desk slam (shake, thump, dust) and the coal burst
      const burst = e => {
        const W = cv.clientWidth, H = cv.clientHeight, pts = Array.isArray(e.at[0]) ? e.at : [e.at];
        if (e.type === 'slam') { thump(); const art = el.querySelector('.art'); art.animate([{ transform: 'translate(0,0)' }, { transform: 'translate(-6px,4px)' }, { transform: 'translate(5px,-3px)' }, { transform: 'translate(-3px,2px)' }, { transform: 'translate(0,0)' }], { duration: 320 }); }
        for (const [x, y] of pts) for (let n = 0; n < (e.type === 'coal' ? 26 : 12); n++) {
          const an = -Math.PI * (0.1 + Math.random() * 0.8), sp = 40 + Math.random() * 120;
          (window.BMC_LOW && Math.random() < 0.6) || parts.push({ x: x * W, y: y * H, vx: Math.cos(an) * sp, vy: Math.sin(an) * sp * 0.6, r: 10 + Math.random() * 14, a: 0.2 + Math.random() * 0.12, t: 0, life: 1.6, drag: 0.95, grow: 0.6, c: e.type === 'coal' ? '70,62,55' : '190,165,130' });
          if (e.type === 'coal' && n % 2) (window.BMC_LOW && Math.random() < 0.6) || parts.push({ x: x * W, y: y * H, vx: Math.cos(an) * sp * 1.6, vy: Math.sin(an) * sp * 1.4, r: 2 + Math.random() * 2.5, a: 0.5, t: 0, life: 1.2, grav: 380, drag: 0.99, grow: 0, speck: true, c: '20,18,16' });
        }
      };
      requestAnimationFrame(anim);
    }
    el.className = ''; if (!B.frames) el.querySelector('.art').style.backgroundImage = `url(assets/bosses/${who}.jpg)`;
    el.querySelector('h1').textContent = ez(B.name); el.querySelector('.sub').textContent = ez(B.sub);
    const ps = el.querySelectorAll('.file p'); ps.forEach(p => p.textContent = '');
    if (stage) { stage.style.transformOrigin = `${(focus && focus[0] * 100) || 50}% ${(focus && focus[1] * 100) || 50}%`; stage.classList.add('boss-dim'); stage.style.transform = 'scale(1.1)'; }
    const finish = () => {
      if (finished) return; finished = true; timers.forEach(clearTimeout); clearInterval(typer);
      removeEventListener('keydown', key, true); el.removeEventListener('pointerdown', skip);
      el.classList.remove('on');
      if (stage) { stage.style.transform = ''; stage.classList.remove('boss-dim'); }
      setTimeout(() => { busy = false; el.className = ''; done && done(); }, 450);
    };
    let canSkip = false;
    const skip = e => { if (canSkip) { e && e.preventDefault(); finish(); } };
    const key = e => { if ([' ', 'Escape', 'Enter'].includes(e.key)) { e.preventDefault(); e.stopPropagation(); skip(); } };
    addEventListener('keydown', key, true); el.addEventListener('pointerdown', skip);
    at(1000, () => { canSkip = true; el.classList.add('can-skip'); });
    at(250, sting);
    at(600, () => el.classList.add('on'));
    at(750, () => el.classList.add('art-in'));
    at(1500, () => { el.classList.add('title'); thump(); if (window.Interview) Interview.play(who); });
    at(2500, () => el.classList.add('file-in'));
    // type the three lines like a police file
    let li = 0, ci = 0;
    at(2900, () => { typer = setInterval(() => {
      const L = '• ' + ez(B.lines[li]); ci += 2; ps[li].textContent = L.slice(0, ci); if (ci % 4 === 0) click();
      if (ci >= L.length) { li++; ci = 0; if (li >= B.lines.length) { clearInterval(typer); at(0, () => {}); stampAt(); } }
    }, 30); });
    const stampAt = () => { timers.push(setTimeout(() => { el.classList.add('stamped'); thump(); }, 350)); timers.push(setTimeout(finish, 3800)); };
    return true;
  }
  window.BossIntro = { play, has: who => seen.has(who), isBoss: who => !!BOSS[who], reset() { localStorage.removeItem(KEY); }, get busy() { return busy; } };
})();
