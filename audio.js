// Street sound for the Bull Moose Case, all made in code (Web Audio): no sound files.
// Starts on the first click (browsers block sound until then). window.BMCAudio is the interface.
(() => {
  let ctx = null, master = null, muted = localStorage.getItem('bmcMute') === '1';
  const beds = {};             // name -> gain node whose level follows the detective
  let night = true, indoor = false, outside = null, outF = null, windGate = null, room = null;

  function noiseBuffer(sec, pink) {
    const n = ctx.sampleRate * sec, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < n; i++) {
      const w = Math.random() * 2 - 1;
      if (pink) { b0 = 0.99765 * b0 + w * 0.099; b1 = 0.963 * b1 + w * 0.2965; b2 = 0.57 * b2 + w * 1.0527; d[i] = (b0 + b1 + b2 + w * 0.1848) * 0.22; }
      else d[i] = w;
    }
    return b;
  }
  const loop = (buf) => { const s = ctx.createBufferSource(); s.buffer = buf; s.loop = true; s.loopStart = Math.random(); s.start(0, Math.random() * buf.duration); return s; };
  const filt = (type, f, q) => { const n = ctx.createBiquadFilter(); n.type = type; n.frequency.value = f; if (q) n.Q.value = q; return n; };
  const gain = v => { const g = ctx.createGain(); g.gain.value = v; return g; };
  const chain = (...n) => { for (let i = 0; i < n.length - 1; i++) n[i].connect(n[i + 1]); return n[n.length - 1]; };

  function build() {
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -20; comp.ratio.value = 3;
    master = gain(muted ? 0 : 0.9); chain(master, comp, ctx.destination);
    // everything from the street goes through one bus: indoors it drops and is muffled, as if through glass
    outF = filt('lowpass', indoor ? 520 : 18000); outside = gain(indoor ? 0.3 : 1); chain(outside, outF, master);
    windGate = gain(indoor ? 0 : 1);
    buildRoom();
    const pink = noiseBuffer(6, true), white = noiseBuffer(3, false);

    // wind: pink noise through a slowly wandering band, gusting
    const wf = filt('bandpass', 380, 0.6), wg = gain(0.022);
    chain(loop(pink), wf, wg, windGate, outside);
    const wl = ctx.createOscillator(), wlg = gain(220); wl.frequency.value = 0.07; chain(wl, wlg, wf.frequency); wl.start();
    const gl = ctx.createOscillator(), glg = gain(0.012); gl.frequency.value = 0.11; chain(gl, glg, wg.gain); gl.start();
    beds.wind = wg;

    // far-off city: a low rumble of traffic and the lake
    const rg = gain(0.05); chain(loop(pink), filt('lowpass', 160), rg, outside); beds.city = rg;

    // crowd murmur: a few 'voices' of band-limited noise whose loudness wanders like syllables
    const cg = gain(0); const cl = filt('lowpass', 1700); chain(cl, cg, outside); beds.crowd = cg;
    for (let v = 0; v < 7; v++) {
      const g = gain(0), f = filt('bandpass', 260 + Math.random() * 600, 5);
      chain(loop(pink), f, g, cl);
      const f2 = filt('bandpass', 1100 + Math.random() * 900, 7), g2 = gain(0);
      chain(loop(pink), f2, g2, cl);
      const talk = () => {
        const t = ctx.currentTime, on = Math.random() < 0.7, lvl = on ? 0.25 + Math.random() * 0.55 : 0;
        g.gain.setTargetAtTime(lvl, t, 0.04); g2.gain.setTargetAtTime(lvl * 0.5, t, 0.04);
        f.frequency.setTargetAtTime(240 + Math.random() * 650, t, 0.08);
        setTimeout(talk, 90 + Math.random() * 220 + (on ? 0 : Math.random() * 900));
      };
      talk();
    }

    // electric arc lamp: a fizzing crackle that sputters in bursts, only up close (downtown Milwaukee used arc lamps in 1912)
    const lg = gain(0), sp = gain(0.3); chain(loop(white), filt('bandpass', 3800, 0.7), sp, lg, outside); beds.lamp = lg;
    const sputter = () => { const t = ctx.currentTime; sp.gain.setValueAtTime(Math.random() < 0.15 ? 1 : 0.15 + Math.random() * 0.35, t); setTimeout(sputter, 15 + Math.random() * 70); };
    sputter();

    // arc-lamp hum: a low electric buzz with a few harmonics
    const bz = gain(0); chain(bz, filt('lowpass', 900), outside); beds.buzz = bz;
    for (const [f, a] of [[120, 1], [240, 0.5], [360, 0.25]]) { const o = ctx.createOscillator(), g = gain(a * 0.5); o.type = 'sawtooth'; o.frequency.value = f; chain(o, g, bz); o.start(); }
    setTimeout(rumble, 20000 + Math.random() * 15000);
    setTimeout(bell, 6000 + Math.random() * 8000);
    setTimeout(horse, 14000 + Math.random() * 10000);
  }

  // a streetcar's gong two blocks away
  function bell() {
    if (!ctx) return;
    const t = ctx.currentTime, out = chain(gain(0.09), filt('lowpass', 2600), outside);
    const pan = ctx.createStereoPanner(); pan.pan.value = Math.random() * 1.6 - 0.8; pan.connect(out);
    for (const at of [0, 0.32]) {
      for (const [f, a, d] of [[880, 1, 1.6], [2213, 0.45, 0.8], [3170, 0.25, 0.5]]) {
        const o = ctx.createOscillator(), g = gain(0); o.frequency.value = f;
        g.gain.setValueAtTime(0, t + at); g.gain.linearRampToValueAtTime(a, t + at + 0.004); g.gain.exponentialRampToValueAtTime(0.0008, t + at + d);
        chain(o, g, pan); o.start(t + at); o.stop(t + at + d + 0.1);
      }
    }
    setTimeout(bell, 28000 + Math.random() * 30000);
  }
  // a streetcar grinding past a block away: a low swell of rumble and wheel squeal
  function rumble() {
    if (!ctx) return;
    const t = ctx.currentTime, d = 9, g = gain(0), pan = ctx.createStereoPanner();
    pan.pan.setValueAtTime(-0.7, t); pan.pan.linearRampToValueAtTime(0.7, t + d);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.22, t + d * 0.45); g.gain.linearRampToValueAtTime(0, t + d);
    const s = loop(noiseBuffer(4, true)); chain(s, filt('lowpass', 220), g); chain(g, pan, outside); s.stop(t + d + 0.2);
    const sq = ctx.createOscillator(), sg = gain(0); sq.frequency.value = 2400 + Math.random() * 600;
    sg.gain.setValueAtTime(0, t + d * 0.35); sg.gain.linearRampToValueAtTime(0.006, t + d * 0.45); sg.gain.linearRampToValueAtTime(0, t + d * 0.6);
    chain(sq, sg, pan); sq.start(t); sq.stop(t + d);
    setTimeout(rumble, 40000 + Math.random() * 40000);
  }
  // a horse and wagon passing on the cobbles, left to right or right to left
  function horse() {
    if (!ctx) return;
    const t0 = ctx.currentTime, dur = 7, dir = Math.random() < 0.5 ? -1 : 1;
    const pan = ctx.createStereoPanner(), g = gain(0);
    pan.pan.setValueAtTime(-0.9 * dir, t0); pan.pan.linearRampToValueAtTime(0.9 * dir, t0 + dur);
    g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(0.5, t0 + dur / 2); g.gain.linearRampToValueAtTime(0, t0 + dur);
    chain(pan, g, filt('lowpass', 2200), outside);
    for (let t = 0; t < dur; t += 0.52) for (const off of [0, 0.11, 0.26, 0.34]) clop(t0 + t + off + Math.random() * 0.02, pan, 0.18 + Math.random() * 0.08);
    setTimeout(horse, 35000 + Math.random() * 40000);
  }
  function clop(t, dest, a) {
    const s = ctx.createBufferSource(); s.buffer = clopBuf || (clopBuf = noiseBuffer(0.06, false));
    const f = filt('bandpass', 700 + Math.random() * 300, 3), g = gain(0);
    g.gain.setValueAtTime(a, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.05);
    chain(s, f, g, dest); s.start(t);
  }
  let clopBuf = null;

  // one footstep on wet brick: a soft scuff and a low heel tap
  function buildPlant() {   // the packing house: steam hiss, drips, a chain hoist now and then, a far whistle
    const white = noiseBuffer(4, false);
    const hiss = gain(0.012); chain(loop(white), filt('highpass', 2600), hiss, room);
    const lfo = ctx.createOscillator(), lg = gain(0.008); lfo.frequency.value = 0.07; chain(lfo, lg); lg.connect(hiss.gain); lfo.start();
    const ping = (f, a, d) => { const t = ctx.currentTime, o = ctx.createOscillator(), g = gain(0); o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(f * 0.6, t + d);
      g.gain.setValueAtTime(a, t); g.gain.exponentialRampToValueAtTime(0.0005, t + d); chain(o, g, room); o.start(t); o.stop(t + d + 0.05); };
    setInterval(() => { if (ctx && ctx.state === 'running' && Math.random() < 0.6) ping(1400 + Math.random() * 900, 0.03, 0.12); }, 700);   // drips
    setInterval(() => {   // a chain hoist: a run of dull clanks
      if (!ctx || ctx.state !== 'running' || Math.random() < 0.5) return;
      for (let k = 0; k < 5; k++) setTimeout(() => ping(320 + Math.random() * 80, 0.035, 0.18), k * 140);
    }, 9000);
    setInterval(() => {   // far off, a works whistle
      if (!ctx || ctx.state !== 'running' || Math.random() < 0.6) return;
      const t = ctx.currentTime, o = ctx.createOscillator(), g = gain(0); o.frequency.value = 520; g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(0.012, t + 0.3); g.gain.setValueAtTime(0.012, t + 1.6); g.gain.linearRampToValueAtTime(0, t + 2.2);
      chain(o, filt('lowpass', 900), g, room); o.start(t); o.stop(t + 2.3);
    }, 30000);
  }
  function buildDepot() {   // the train shed: a locomotive breathing far off, a bell, couplings, the platform's echo
    const white = noiseBuffer(4, false);
    const hiss = gain(0.008); chain(loop(white), filt('bandpass', 1800, 0.7), hiss, room);
    const lfo = ctx.createOscillator(), lg = gain(0.006); lfo.frequency.value = 0.05; chain(lfo, lg); lg.connect(hiss.gain); lfo.start();
    const echo = ctx.createDelay(1.0), fb = gain(0.35); echo.delayTime.value = 0.23; chain(echo, fb, echo); chain(echo, filt('lowpass', 1800), gain(0.6), room);
    const ping = (f, a, d, type) => { const t = ctx.currentTime, o = ctx.createOscillator(), g = gain(0); if (type) o.type = type; o.frequency.setValueAtTime(f, t);
      g.gain.setValueAtTime(a, t); g.gain.exponentialRampToValueAtTime(0.0005, t + d); chain(o, g, room); g.connect(echo); o.start(t); o.stop(t + d + 0.05); };
    setInterval(() => {   // couplings: a bang and a ripple of clanks down the train
      if (!ctx || ctx.state !== 'running' || Math.random() < 0.55) return;
      for (let k = 0; k < 4; k++) setTimeout(() => ping(140 + Math.random() * 60, 0.05 / (k + 1), 0.25, 'square'), k * 260);
    }, 11000);
    setInterval(() => {   // a locomotive bell, far down the yard
      if (!ctx || ctx.state !== 'running' || Math.random() < 0.6) return;
      for (let k = 0; k < 6; k++) setTimeout(() => ping(880, 0.012, 0.6), k * 700);
    }, 26000);
    setInterval(() => {   // the engine letting off steam
      if (!ctx || ctx.state !== 'running' || Math.random() < 0.5) return;
      const t = ctx.currentTime, s = loop(white), g = gain(0); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.03, t + 0.4); g.gain.linearRampToValueAtTime(0, t + 3.0);
      chain(s, filt('highpass', 1200), g, room); s.stop(t + 3.1);
    }, 17000);
  }
  function buildRoom() {   // a quiet hotel lobby: room air, the faint hum of the electric bulbs, the desk clock
    const pink = noiseBuffer(4, true);
    room = gain(indoor ? 1 : 0); chain(room, master);
    chain(loop(pink), filt('lowpass', 260), gain(0.035), room);
    for (const [f, a] of [[120, 0.006], [240, 0.003]]) { const o = ctx.createOscillator(); o.frequency.value = f; chain(o, gain(a), room); o.start(); }
    if (new URLSearchParams(location.search).get('scene') === 'packing') { buildPlant(); return; }
    if (new URLSearchParams(location.search).get('scene') === 'depot') { buildDepot(); return; }
    const clk = filt('bandpass', 3200, 4), cg = gain(1); chain(clk, cg, room);
    let tock = false;
    setInterval(() => {   // tick ... tock, once a second
      if (!ctx || ctx.state !== 'running') return;
      const t = ctx.currentTime, s = ctx.createBufferSource(); s.buffer = clopBuf || (clopBuf = noiseBuffer(0.06, false));
      const g = gain(0); g.gain.setValueAtTime(tock ? 0.05 : 0.07, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.03);
      clk.frequency.setValueAtTime(tock ? 2500 : 3300, t); tock = !tock; chain(s, g, clk); s.start(t);
    }, 1000);
  }
  function setIndoor(on) {
    indoor = !!on; if (!ctx) return;
    const t = ctx.currentTime;
    outside.gain.setTargetAtTime(on ? 0.3 : 1, t, 0.5);
    outF.frequency.setTargetAtTime(on ? 520 : 18000, t, 0.5);
    windGate.gain.setTargetAtTime(on ? 0 : 1, t, 0.5);
    room.gain.setTargetAtTime(on ? 1 : 0, t, 0.5);
  }
  // footsteps: on wet brick a soft scuff and a low heel tap; indoors on tile, a sharper click
  function step(k) {
    if (!ctx) return;
    if (indoor) {
      const t = ctx.currentTime, s = ctx.createBufferSource(); s.buffer = clopBuf || (clopBuf = noiseBuffer(0.06, false));
      const f = filt('bandpass', 2600 + Math.random() * 500, 2.2), g = gain(0);
      g.gain.setValueAtTime(0.3 * k, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.045);
      chain(s, f, g, master); s.start(t);
      const o = ctx.createOscillator(), og = gain(0); o.frequency.setValueAtTime(190, t); o.frequency.exponentialRampToValueAtTime(110, t + 0.04);
      og.gain.setValueAtTime(0.22 * k, t); og.gain.exponentialRampToValueAtTime(0.001, t + 0.06);
      chain(o, og, master); o.start(t); o.stop(t + 0.08);
      return;
    }
    const t = ctx.currentTime, s = ctx.createBufferSource(); s.buffer = clopBuf || (clopBuf = noiseBuffer(0.06, false));
    const f = filt('bandpass', 1000 + Math.random() * 400, 1.4), g = gain(0);
    g.gain.setValueAtTime(0.32 * k, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.07);
    chain(s, f, g, master); s.start(t);
    const o = ctx.createOscillator(), og = gain(0); o.frequency.setValueAtTime(110, t); o.frequency.exponentialRampToValueAtTime(55, t + 0.06);
    og.gain.setValueAtTime(0.35 * k, t); og.gain.exponentialRampToValueAtTime(0.001, t + 0.08);
    chain(o, og, master); o.start(t); o.stop(t + 0.1);
  }
  // typewriter-ish tick as dialogue lines type in
  function tick() {
    if (!ctx) return;
    const t = ctx.currentTime, o = ctx.createOscillator(), g = gain(0);
    o.type = 'square'; o.frequency.value = 1500 + Math.random() * 500;
    g.gain.setValueAtTime(0.025, t); g.gain.exponentialRampToValueAtTime(0.0005, t + 0.025);
    chain(o, filt('bandpass', 2200, 2), g, master); o.start(t); o.stop(t + 0.03);
  }
  // a short rising two-note chime when a clue or item is noted
  function chime() {
    if (!ctx) return;
    const t = ctx.currentTime;
    [[659, 0], [988, 0.12]].forEach(([f, at]) => {
      const o = ctx.createOscillator(), g = gain(0); o.type = 'triangle'; o.frequency.value = f;
      g.gain.setValueAtTime(0, t + at); g.gain.linearRampToValueAtTime(0.12, t + at + 0.01); g.gain.exponentialRampToValueAtTime(0.0008, t + at + 0.9);
      chain(o, g, master); o.start(t + at); o.stop(t + at + 1);
    });
  }
  function thump() {   // something dropped into a leather satchel
    if (!ctx) return;
    const t = ctx.currentTime, o = ctx.createOscillator(), g = gain(0);
    o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(60, t + 0.12);
    g.gain.setValueAtTime(0.5, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.18); chain(o, g, master); o.start(t); o.stop(t + 0.2);
    const s = ctx.createBufferSource(); s.buffer = noiseBuffer(0.12, false); const ng = gain(0);
    ng.gain.setValueAtTime(0.18, t); ng.gain.exponentialRampToValueAtTime(0.001, t + 0.1); chain(s, filt('lowpass', 1200), ng, master); s.start(t);
  }
  function pencil() {   // a few quick pencil strokes on paper
    if (!ctx) return;
    const t = ctx.currentTime;
    for (let k = 0; k < 4; k++) {
      const s = ctx.createBufferSource(); s.buffer = noiseBuffer(0.2, false); const g = gain(0), at = t + k * 0.14 + Math.random() * 0.04;
      g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(0.07, at + 0.03); g.gain.linearRampToValueAtTime(0, at + 0.11);
      chain(s, filt('bandpass', 4200 + Math.random() * 1500, 2), g, master); s.start(at);
    }
  }
  function paper() {   // a page turning, for the pad and bag
    if (!ctx) return;
    const t = ctx.currentTime, s = ctx.createBufferSource(); s.buffer = noiseBuffer(0.3, false);
    const g = gain(0); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.12, t + 0.05); g.gain.exponentialRampToValueAtTime(0.001, t + 0.28);
    chain(s, filt('bandpass', 3000, 0.8), g, master); s.start(t);
  }

  // called every frame: how loud the crowd and lamps are, from the detective's spot (game pixels)
  function listen(x, y, crowd, light, dialog) {
    if (!ctx) return;
    const t = ctx.currentTime;
    const dc = crowd ? Math.hypot(x - crowd[0], (y - crowd[1]) * 1.6) : 1e9;
    const c = (night ? 0.55 : 0.22) * Math.max(0.12, Math.min(1, 1 - (dc - 200) / 1500)) * (dialog ? 0.45 : 1);
    beds.crowd.gain.setTargetAtTime(c, t, 0.3);
    // the brighter the pavement under the detective, the closer a lamp: its buzz and hiss come up
    beds.lamp.gain.setTargetAtTime(night ? 0.06 * Math.max(0, Math.min(1, (light - 0.18) * 4)) : 0, t, 0.3);
    beds.buzz.gain.setTargetAtTime(night ? 0.035 * Math.max(0, Math.min(1, (light - 0.18) * 4)) : 0, t, 0.3);
  }

  function start() { if (!ctx) build(); if (ctx.state === 'suspended') ctx.resume(); }
  function setMute(m) { muted = m; localStorage.setItem('bmcMute', m ? '1' : '0'); if (master) master.gain.setTargetAtTime(m ? 0 : 0.9, ctx.currentTime, 0.05); }
  window.BMCAudio = { start, listen, step, tick, chime, paper, thump, pencil, setMute, get muted() { return muted; }, setNight(n) { night = n; }, setIndoor };
})();
