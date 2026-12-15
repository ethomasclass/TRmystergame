/* Bull Moose Case — walking detective test.
   Pre-rendered Blender background + depth map + walk mask; toon sprites from
   the same camera.  Plain canvas, no libraries, no build step. */
{
// look: 'npr' (painted, default) or 'plain' (the original render); ?look=plain
const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js)
const LOOKS = ['r6ink', 'r6', 'r6day', 'r5p', 'r5', 'hybrid', 'npr3', 'npr', 'plain'], LOOK_NAME = { r6ink: 'Inked cast (new)', r6: 'Painted cast', r6day: 'Day (test)', r5p: 'Round 5 + painted detective', r5: 'Round 5 street', plain: 'Original', npr: 'Painted v2', npr3: 'Painted v3', hybrid: 'Hybrid' };
const LOOK = LOOKS.includes(new URLSearchParams(location.search).get('look')) ? new URLSearchParams(location.search).get('look') : 'r6ink';
const LIVE = LOOK === 'r6' || LOOK === 'r6day' || LOOK === 'r6ink', DAY = LOOK === 'r6day', INK = LOOK === 'r6ink';
const PORTRAITS = INK ? 'assets/dialog/ink/' : 'assets/dialog/';
const R5 = LOOK === 'r5' || LOOK === 'r5p';
let QS = new URLSearchParams(location.search), PUZ_LINK = { register: ['lobby', 'register'], morse: ['news', 'telegram'], lock: ['pfister', 'certificate'], porter: ['depot', 'porter_log'] }[QS.get('puzzle')],   // debug: ?puzzle=register|morse|lock|porter
  SCENE = LIVE ? (PUZ_LINK ? PUZ_LINK[0] : QS.get('scene')) : null, STATION = SCENE === 'station', PACKING = SCENE === 'packing', PFISTER = SCENE === 'pfister', DEPOT = SCENE === 'depot', NEWS = SCENE === 'news', LOBBY = SCENE === 'lobby' || STATION || PACKING || PFISTER || DEPOT || NEWS,   // LOBBY = any interior
  SPEAKER = STATION ? 'sergeant' : PACKING ? 'armour' : PFISTER ? 'morgan' : DEPOT ? 'baer' : NEWS ? 'editor' : LOBBY ? 'clerk' : 'otto';
const LOC = STATION ? 'assets/police_station/' : PACKING ? 'assets/packing_house/' : PFISTER ? 'assets/pfister_hotel/' : DEPOT ? 'assets/union_depot/' : NEWS ? 'assets/newspaper_office/' : LOBBY ? 'assets/gilpatrick_lobby/' : LIVE ? (DAY ? 'assets/gilpatrick5_map_day/' : 'assets/gilpatrick5_map_night/') : R5 ? 'assets/gilpatrick5_map/' : 'assets/gilpatrick/';
const SPR = INK ? 'assets/ink/' : LIVE ? 'assets/r5p/' : LOOK === 'plain' ? 'assets/' : LOOK === 'hybrid' ? 'assets/npr3/' : 'assets/' + LOOK + '/';  // r5 -> assets/r5/
const BG = { r6ink: 'beauty.png', r6: 'beauty.png', r6day: 'beauty.png', r5p: 'beauty.png', r5: 'beauty.png', plain: 'beauty.png', npr: 'beauty_npr.png', npr3: 'beauty_npr3.png', hybrid: 'beauty_hybrid.png' }[LOOK];
const LAMP_FX = LOOK === 'npr3' || LOOK === 'hybrid';
// street lamps (electric arc lamps) in the close view (screen px): head = glass, foot = base on the pavement
const LAMPS = [{ hx: 558, hy: 228, fx: 558, fy: 522 }, { hx: 1237, hy: 572, fx: 1237, fy: 862 },
  { hx: 1607, hy: 748, fx: 1607, fy: 1040 }, { hx: 1168, hy: 484, fx: 1168, fy: 640, small: true }];
const flick = (t, k) => 0.82 + 0.1 * Math.sin(t * 7.3 + k * 2.1) + 0.06 * Math.sin(t * 17.9 + k * 5.3) + 0.04 * Math.sin(t * 31.7 + k);
// v3: painted fog wisps drift over the scene as their own layer
const fogImg = new Image(); if (LOOK === 'npr3') fogImg.src = 'assets/gilpatrick/fog_wisps.png';
if (!LOBBY && (LOOK === 'hybrid' || LOOK === 'r6ink' || LOOK === 'r6')) fogImg.src = 'assets/gilpatrick/fog_wisps.png';
// view = the 1920x1080 canvas; world = the rendered playfield (bigger than the view for the follow camera)
const VW = 1920, VH = 1080;
const FCX = 8, FCY = 4;       // one floor cell in pixels of the floor plan: about 10 x 10 cm of ground
const STEP = 0.31;          // the tallest step anyone takes, in metres
let W = VW, H = VH, GW = W / FCX, GH = Math.ceil(H / FCY);
const SPEED = 1.9;          // metres per second on the ground (x1.8 when running: double-click)
const STRIDE = 1.45;        // metres per full walk cycle
const DET_SPEED = 2.3, DET_STRIDE = 1.6;   // the detective walks ~20% faster than the crowd, with a longer stride so it doesn't look hurried
const BIAS = 0.14;          // metres of slack in the depth test
const $ = id => document.getElementById(id);
const stage = $('stage');
let bgc = $('bg'), fgc = $('fg'), bg = bgc.getContext('2d'), fg = fgc.getContext('2d');
// Chrome can take a canvas's drawing surface away (GPU memory short, tab hidden, a Chromebook under load).
// We let the browser restore it, and if it has not come back soon we swap in fresh canvases.
const fgListeners = [];
const onFg = (t, f) => { fgListeners.push([t, f]); fgc.addEventListener(t, f); };
const ctxLost = c => !!(c && c.isContextLost && c.isContextLost());
function renewCanvases() {
  const fresh = old => { const c = document.createElement('canvas'); c.id = old.id; c.width = old.width; c.height = old.height;
    for (const a of ['aria-label', 'title']) if (old.getAttribute(a)) c.setAttribute(a, old.getAttribute(a));
    c.style.cssText = old.style.cssText; old.replaceWith(c); return c; };
  bgc = fresh(bgc); bg = bgc.getContext('2d');
  fgc = fresh(fgc); fgListeners.forEach(([t, f]) => fgc.addEventListener(t, f)); fg = fgc.getContext('2d');
  DBG.renewed++;
}
// debug: F3 shows camera, canvas state and any errors; errors are caught and logged, never fatal
const DBG = { on: false, errs: [], renewed: 0, lost: 0, recovered: 0, el: null };
function logErr(e) {
  const m = (e && (e.stack || e.message)) || String(e);
  DBG.errs.push(new Date().toLocaleTimeString() + ' ' + String(m).split('\n').slice(0, 2).join(' | '));
  if (DBG.errs.length > 6) DBG.errs.shift();
  console.error('[bmc]', e);
}
addEventListener('error', e => logErr(e.error || e.message));
addEventListener('unhandledrejection', e => logErr(e.reason));
addEventListener('keydown', e => { if (e.key === 'F3') { e.preventDefault(); DBG.on = !DBG.on;
  if (!DBG.el) { DBG.el = document.createElement('pre'); DBG.el.style.cssText = 'position:fixed;left:8px;top:8px;z-index:99999;margin:0;padding:8px 10px;max-width:60vw;white-space:pre-wrap;font:12px/1.35 Consolas,monospace;color:#d8f5c8;background:rgba(0,0,0,.8);border:1px solid #6a8;pointer-events:none'; document.body.appendChild(DBG.el); }
  if (!DBG.btns) {   // teacher preview: open any of the four puzzles in its room (same as the ?puzzle= link)
    DBG.btns = document.createElement('div'); DBG.btns.style.cssText = 'position:fixed;right:8px;top:60px;z-index:99999;display:flex;flex-direction:column;gap:6px;font:13px Consolas,monospace';
    for (const k of ['register', 'morse', 'lock', 'porter']) { const b = document.createElement('button'); b.textContent = 'Open puzzle: ' + k;
      b.style.cssText = 'padding:6px 10px;color:#d8f5c8;background:rgba(0,0,0,.85);border:1px solid #6a8;cursor:pointer;font:inherit';
      b.onpointerdown = ev => ev.stopPropagation();
      b.onclick = ev => { ev.stopPropagation(); const u = new URL(location.href); u.searchParams.delete('scene'); u.searchParams.delete('from'); u.searchParams.set('puzzle', k); location.href = u.href; };
      DBG.btns.appendChild(b); }
    { const b = DBG.btns.firstChild.cloneNode(); b.textContent = 'All characters: 3D paint'; b.id = 'dbgCast2d';
      b.onpointerdown = ev => ev.stopPropagation();
      b.onclick = ev => { ev.stopPropagation(); if (DBG.swapCast) DBG.swapCast(b).catch(logErr); }; DBG.btns.appendChild(b); }
    document.body.appendChild(DBG.btns); }
  DBG.el.style.display = DBG.btns.style.display = DBG.on ? 'flex' : 'none'; DBG.el.style.display = DBG.on ? 'block' : 'none'; } });

// ---------------------------------------------------------------- layout
function fit() {
  const s = Math.min(innerWidth / VW, innerHeight / VH);
  stage.style.width = VW * s + 'px'; stage.style.height = VH * s + 'px';
  stage.style.setProperty('--u', s + 'px');
}
addEventListener('resize', fit); fit();
{ const b = $('lookBtn'), next = LOOKS[(LOOKS.indexOf(LOOK) + 1) % LOOKS.length];
  b.textContent = LOOK_NAME[LOOK] + ' \u25B8 ' + LOOK_NAME[next];
  b.onclick = () => { const u = new URL(location.href); u.searchParams.set('look', next); location.href = u; }; }

// ---------------------------------------------------------------- loading
let loaded = 0; let TOTAL = 7;
const tick = () => { loaded++; const m = $('loadMsg'); if (m) m.textContent = Math.round(100 * loaded / TOTAL) + '%'; };
const img = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => { tick(); ok(i); }; i.onerror = () => no(new Error(src)); i.src = src; });
const json = src => fetch(src).then(r => { if (!r.ok) throw new Error(src); tick(); return r.json(); });
// depth16.png packs 16-bit depth as R * 256 + G
const pixels = (im) => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, im.width, im.height).data;
  c.width = c.height = 0; return d; };   // free the canvas at once: on a Chromebook every big canvas counts
// people sheets: bake a 2 px dark outer ink line and a thin warm rim (top and lamp side) into the pixels once, at load
const inkSheet = (d, w) => {
  const h = d.length / 4 / w, A = new Uint8Array(w * h);
  for (let i = 0, j = 3; i < A.length; i++, j += 4) A[i] = d[j];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x, o = i * 4, a = A[i];
    if (a < 90) {
      const near = (x > 1 && A[i - 2] > 160) || (x < w - 2 && A[i + 2] > 160) || (y > 1 && A[i - 2 * w] > 160) || (y < h - 2 && A[i + 2 * w] > 160)
        || (x > 0 && A[i - 1] > 160) || (x < w - 1 && A[i + 1] > 160) || (y > 0 && A[i - w] > 160) || (y < h - 1 && A[i + w] > 160);
      if (near) { d[o] = 26; d[o + 1] = 18; d[o + 2] = 12; d[o + 3] = 235; }
    } else if ((y > 0 && A[i - w] < 60) || (x > 0 && A[i - 1] < 60)) {
      d[o] = d[o] * 0.78 + 62; d[o + 1] = d[o + 1] * 0.8 + 44; d[o + 2] = d[o + 2] * 0.85 + 18;
    }
  }
  return d;
};

json(LOC + 'scene.json').then(scene => {
  W = scene.width; H = scene.height; GW = Math.ceil(W / FCX); GH = Math.ceil(H / FCY);
  const T = scene.tiles;   // big playfields come as 1024 px tiles (keeps each decoded image small)
  const bgP = T ? Promise.all(Array.from({ length: T.rows * T.cols }, (_, i) =>
    img(`${LOC}tiles/${(i / T.cols) | 0}_${i % T.cols}.${T.ext}`))) : img(LOC + BG);
  if (T) TOTAL = 6 + T.rows * T.cols;
  // live street: the witness and the street people are painted sprites too
  // background townsfolk: painted cut-outs who idle in place and say a line when clicked (no game time)
  const TOWNS = window.BMC_TOWNS = !LIVE ? [] : STATION ? [['patrolman', 380, 610, 1, 'Patrolman Keane', ["They've got the shooter in the back cells. Sergeant Doyle does the talking here, not me.", "Funny thing: the prisoner wouldn't let go of his coat till we hung it up. Something sewn in the lining, I'd bet.", "Forty years on Broadway and I never saw a crowd like tonight's. They wanted a rope for him.", "Mind the step. Half the reporters in Milwaukee have tripped on it since nine."]]]
    : PACKING ? [['packing_worker', 930, 700, 0, 'A packing-house hand', ["Ten hours on the killing floor for a dollar seventy-five. Stamp or no stamp, I wouldn't feed my kids what comes off that line.", "Somebody tucks Socialist handbills behind the time clock every payday. The foreman tears them down; they're back by morning.", "The inspector comes by twice a shift now. Before the meat law, nobody came at all.", "Half the men on this floor came over from Poland and Lithuania. The foreman yells in English and we guess."]]]
    : DEPOT ? [['pullman_porter', 900, 810, 0, 'A Pullman porter', ["Chicago run, sir. A porter sees everything and says nothing; that's how a man keeps his job.", "The Colonel's people came through this afternoon, sir, pins on every lapel. Somebody dropped one by the benches; I've been sweeping round it.", "Every passenger calls me George, sir, after Mr. Pullman. That isn't my name.", "Mr. Baer hasn't rung for anything since supper. Lamp's been burning all night, though."]]]
    : NEWS ? [['typesetter', 1330, 690, 1, 'Gus, the Linotype man', ["Give me copy by four and I'll have it set in hot lead before the presses turn. Eight years at that keyboard.", "Ask Nora what's on her spike sometime. Half the wild stories in this town end up stuck on that nail.", "Ninety keys, and every line comes out a bar of hot lead. Spell a name wrong and it's wrong in ten thousand papers.", "The Wire's men across the street set their banner an hour ago. Same size type as for a war."]]]
    : PFISTER ? [] : LOBBY ? [['bellhop', 520, 700, 0, 'A bellhop', ["Busiest night since the Colonel checked in, sir. Half the lobby's reporters and the other half's police.", "The Colonel's man left a little red book on the table by the chairs, sir. Speeches, I think. I daren't touch it.", "I carried the Colonel's bags myself this afternoon. Heavy as rocks. Books, he said.", "Mr. Baum says no tips from the newspapermen tonight. They'd only want to know which room."]]]
    : [['newsboy', 2740, 1320, 1, 'A newsboy', ["Extra! Colonel shot and still speakin'! Paper's a penny, mister.", "Seen the toy bears in Pfeiffer's window, down by the big corner? Named for the Colonel himself, they are.", "I sell more papers tonight than all of last week. My ma'll think I robbed somebody.", "Bull Moose or Taft, mister? Don't matter to me, long as they buy the paper."]],
       ['patrolman', 2300, 960, 0, 'A patrolman on his beat', ["Move along, now. The chief wants this street clear till the Colonel's train has gone.", "A Forest Service fellow went up to the Pfister tonight, carrying green books for the Bull Moose men. Left one on a sofa, the bellman said.", "Some fellow in a grey coat's been hanging round all night. Newspaperman, I'd wager.", "If you're looking for the motorman who saw it, he's by the curb. Hasn't stopped talking since."]]];
  const KINDS = [...new Set(TOWNS.map(t => t[0]))].concat(STATION ? ['sergeant', 'schrank', 'greycoat'] : PACKING ? ['armour', 'greycoat'] : PFISTER ? ['morgan', 'taft', 'greycoat'] : DEPOT ? ['baer', 'greycoat'] : NEWS ? ['editor', 'operator', 'greycoat'] : LOBBY ? ['clerk', 'greycoat'] : LIVE ? ['otto', 'police', 'worker', 'gent', 'woman', 'greycoat'] : []);
  TOTAL += KINDS.length * 2 + (LIVE ? 3 : 0);
  const extraP = Promise.all(KINDS.map(k => Promise.all([json(SPR + k + '.json'), img(SPR + k + '.png')]).then(([m, i]) => [k, m, i])))
    .then(list => Object.fromEntries(list.map(([k, m, i]) => [k, { meta: m, img: i }])));
  if (LIVE) ['neutral', 'worried', 'point'].forEach(f => img(PORTRAITS + SPEAKER + '_' + f + '.png'));   // warm the cache
  return Promise.all([scene, bgP, img(LOC + 'walkmask.png'), img(LOC + 'depth16.png'),
    json(SPR + 'detective.json'), img(SPR + 'detective.png'), LIVE ? null : img(SPR + 'bystander.png'), extraP, scene.light ? img(LOC + 'light.png') : null, scene.nav ? img(LOC + 'nav.png') : null]);
}).then(start).catch(e => { $('loadMsg').textContent = ez('Could not load ' + e.message); });

// ---------------------------------------------------------------- game
function start([scene, beauty, mask, depthImg, dMeta, dSheet, npcImg, extra, lightImg, navImg]) {
  const towns = [];   // background townsfolk (see BMC_TOWNS)
  const dpx = pixels(depthImg), depth16 = new Uint16Array(W * H);
  for (let i = 0; i < W * H; i++) depth16[i] = dpx[i * 4] * 256 + dpx[i * 4 + 1];
  const PPM = scene.pixels_per_metre, NEAR = scene.depth_near_m, FAR = scene.depth_far_m;
  const K = (FAR - NEAR) / 65535;
  const depthAt = (x, y) => FAR - depth16[(y | 0) * W + (x | 0)] * K;
  // vertical screen pixels -> metres: ground is foreshortened by cos(rot_x)
  const tilt = scene.rot_x * Math.PI / 180;
  const GROUND_Y = 1 / Math.cos(tilt);            // 2.0 at 60 deg
  const UP_DEPTH = Math.cos(tilt) / Math.sin(tilt); // depth change per metre of screen-up on a vertical body (0.577)
  const FLOOR_DEPTH = Math.sin(tilt) / Math.cos(tilt); // depth change per metre of screen on the floor (1.732)

  // ---- background: whole image, or tiles; plus a quarter-size copy for floor brightness
  const tiles = Array.isArray(beauty) ? beauty : null, TS = scene.tiles ? scene.tiles.size : 0;
  function drawBg(cx, cy) {
    bg.setTransform(1, 0, 0, 1, 0, 0); bg.globalAlpha = 1; bg.globalCompositeOperation = 'source-over'; bg.filter = 'none';
    bg.fillStyle = '#05070a'; bg.fillRect(0, 0, VW, VH);
    if (!tiles) { bg.drawImage(beauty, -cx, -cy); return; }
    const T = scene.tiles;
    for (let r = 0; r < T.rows; r++) for (let c = 0; c < T.cols; c++) {
      const x = c * TS - cx, y = r * TS - cy;
      if (x > VW || y > VH || x + TS < 0 || y + TS < 0) continue;
      bg.drawImage(tiles[r * T.cols + c], x, y);
    }
  }
  const LW = Math.ceil(W / 4), LH = Math.ceil(H / 4);
  const bgPx = (() => { const c = document.createElement('canvas'); c.width = LW; c.height = LH;
    const x = c.getContext('2d', { willReadFrequently: true });
    if (tiles) tiles.forEach((t, i) => x.drawImage(t, (i % scene.tiles.cols) * TS / 4, ((i / scene.tiles.cols) | 0) * TS / 4, t.width / 4, t.height / 4));
    else x.drawImage(beauty, 0, 0, LW, LH);
    const d = x.getImageData(0, 0, LW, LH).data; c.width = c.height = 0; return d; })();
  const maskPx = pixels(mask);
  // ---- floors: every cell of the plan can hold more than one floor (under a gallery, and on it). A node is one place to stand.
  // nav.png is measured from the 3D room itself: R * 256 + G = height in cm + 10000. Screen y = plan y - height * UPX.
  const UPX = PPM * Math.sin(tilt), P0 = Object.values(scene.points)[0];
  const D0 = P0.depth_m + P0.world[2] * Math.cos(tilt) + (P0.y + P0.world[2] * UPX) / PPM * FLOOR_DEPTH;
  const footDepth = (y, z) => D0 - (y + z * UPX) / PPM * FLOOR_DEPTH - z * Math.cos(tilt);   // camera depth of a foot at screen y, height z
  const NL = scene.nav ? scene.nav.layers : 1, NP = GW * GH, NC = NP * NL, NONE = -99;
  const hz = new Float32Array(NC).fill(NONE), walk = new Uint8Array(NC), hid = new Uint8Array(NC);
  if (navImg) { const n = pixels(navImg); for (let i = 0; i < NC; i++) { const v = n[i * 4] * 256 + n[i * 4 + 1]; if (v) { hz[i] = (v - 10000) / 100; walk[i] = 1; } } }
  else {   // older test scenes: one flat floor from the walk mask, pulled in by a body's width
    const w0 = new Uint8Array(NP); for (let gy = 0; gy < GH; gy++) for (let gx = 0; gx < GW; gx++) w0[gy * GW + gx] = maskPx[(Math.min(H - 1, gy * FCY + 2) * W + gx * FCX + 4) * 4] > 128 ? 1 : 0;
    for (let gy = 2; gy < GH - 2; gy++) for (let gx = 2; gx < GW - 2; gx++) { let g = 1; for (let dy = -2; dy <= 2 && g; dy++) for (let dx = -2; dx <= 2; dx++) if (!w0[(gy + dy) * GW + gx + dx]) { g = 0; break; } if (g) { hz[gy * GW + gx] = 0; walk[gy * GW + gx] = 1; } } }
  const nodeXY = i => { const q = i % NP; return [(q % GW) * FCX + FCX / 2, ((q / GW) | 0) * FCY + FCY / 2 - hz[i] * UPX]; };
  for (let i = 0; i < NC; i++) if (walk[i]) { const [x, y] = nodeXY(i); hid[i] = x < 0 || y < 0 || x >= W || y >= H || depthAt(x, y) < footDepth(y, hz[i]) - 0.45 ? 1 : 0; }   // floor the camera cannot see
  // light.png: the room with everything painted white, so only the lamps show. Blurred over the open floor once, then read smoothly,
  // so a character warms and brightens as they walk into a pool of light, with no flicker.
  const LIT = lightImg ? (() => {
    const c = document.createElement('canvas'); c.width = LW; c.height = LH; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(lightImg, 0, 0, LW, LH);
    const d = x.getImageData(0, 0, LW, LH).data; c.width = c.height = 0;
    let f = [0, 1, 2, 3].map(() => new Float32Array(LW * LH));   // r, g, b, weight
    const seenF = new Uint8Array(LW * LH); for (let i = 0; i < NC; i++) if (walk[i] && !hid[i]) { const [nx, ny] = nodeXY(i), k = (ny >> 2) * LW + (nx >> 2); seenF[k] = 1; if (k) seenF[k - 1] = 1; }
    for (let y = 0; y < LH; y++) for (let X = 0; X < LW; X++) { const i = y * LW + X, w = seenF[i] ? 1 : 0.01;
      for (let k = 0; k < 3; k++) f[k][i] = Math.pow(d[i * 4 + k] / 255, 2.2) * w; f[3][i] = w; }
    const blur = (a, n, m, st, ln, R) => { const o = new Float32Array(a.length); for (let j = 0; j < m; j++) { let s = 0; for (let i = -R; i <= R; i++) s += a[j * ln + Math.min(n - 1, Math.max(0, i)) * st];
      for (let i = 0; i < n; i++) { o[j * ln + i * st] = s; s += a[j * ln + Math.min(n - 1, i + R + 1) * st] - a[j * ln + Math.max(0, i - R) * st]; } } return o; };
    for (let pass = 0; pass < 2; pass++) f = f.map(a => blur(blur(a, LW, LH, 1, LW, 7), LH, LW, LW, 1, 4));
    const lum = []; for (let i = 0; i < LW * LH; i += 7) if (f[3][i] > 400) lum.push((f[0][i] * 0.3 + f[1][i] * 0.59 + f[2][i] * 0.11) / f[3][i]);
    lum.sort((a, b) => a - b); return { f, mid: lum[lum.length >> 1] || 0.2 }; })() : null;
  function litAt(x, y) {   // [brightness, r, g, b]: the tint is half the lamp's own colour, so faces keep theirs
    const fx = Math.min(LW - 1.01, Math.max(0, x / 4 - 0.5)), fy = Math.min(LH - 1.01, Math.max(0, y / 4 - 0.5)), X = fx | 0, Y = fy | 0, u = fx - X, v = fy - Y, i = Y * LW + X;
    const g = LIT.f.map(a => (a[i] * (1 - u) + a[i + 1] * u) * (1 - v) + (a[i + LW] * (1 - u) + a[i + LW + 1] * u) * v), w = Math.max(1e-6, g[3]);
    const c = [g[0] / w, g[1] / w, g[2] / w], L = c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11 + 1e-6;
    return [Math.min(1.1, Math.max(0.6, 0.86 * Math.pow(L / LIT.mid, 0.3))), ...c.map(q => 1 + Math.max(-0.3, Math.min(0.3, 0.4 * (q / L - 1))))]; }
  const sheetPx = inkSheet(pixels(dSheet), dSheet.width), sheetW = dSheet.width;
  // F3 switch: the cast as painted 3D models (default) or as hand-painted 2D frames. Same sheet layout, pixels swapped in place.
  // assets/ink_2d_test/index.json lists the characters whose 2D set is finished; everyone else stays 3D.
  let cast2d = false, castPx = null;
  DBG.swapCast = async btn => {
    if (!castPx) {
      const list = (await (await fetch('assets/ink_2d_test/index.json', { cache: 'no-store' })).json()).done, got = [];
      for (const k of list) {
        const px = k === 'detective' ? sheetPx : SHEETS[k] && SHEETS[k].px; if (!px) continue;   // not in this scene
        const im = new Image(); im.src = 'assets/ink_2d_test/' + k + '.png'; await im.decode();
        const q = inkSheet(pixels(im), im.width); if (q.length !== px.length) { console.warn('2D sheet size differs: ' + k); continue; }
        got.push({ px, d3: px.slice(), d2: q });
      }
      castPx = got; castPx.total = list.length;
    }
    cast2d = !cast2d; for (const c of castPx) c.px.set(cast2d ? c.d2 : c.d3);
    HEADS.clear(); SPRC.clear(); btn.textContent = 'All characters: ' + (cast2d ? '2D painted (' + castPx.total + ' ready)' : '3D paint'); };
  const npcPx = npcImg ? inkSheet(pixels(npcImg), npcImg.width) : null, npcW = npcImg ? npcImg.width : 0;
  const SHEETS = {};
  for (const k in extra) SHEETS[k] = { meta: extra[k].meta, px: inkSheet(pixels(extra[k].img), extra[k].img.width), w: extra[k].img.width };
  const ANIMS = dMeta.anims || null;   // painted sheet: one block of 8 direction rows per animation

  // ---- finding a place to stand
  const cellAt = i => { const [x, y] = nodeXY(i), c = [x, y]; c.n = i; c.x = x; c.y = y; c.z = hz[i]; c.hidden = !!hid[i]; return c; };
  // the floor under plan point (X, G), starting from height z: the closest floor within one step, or -1
  function floorAt(X, G, z, reach = STEP) {
    const gx = X / FCX | 0, gy = G / FCY | 0; if (X < 0 || G < 0 || gx >= GW || gy >= GH) return -1;
    let best = -1, bd = reach + 1e-4; for (let i = gy * GW + gx; i < NC; i += NP) if (walk[i]) { const d = Math.abs(hz[i] - z); if (d <= bd) { bd = d; best = i; } } return best; }
  let dirty = true;
  // take the floor under a standing person out of use (only on the level they stand on)
  const block = (x, y, rx, ry, z = 0) => { const G = y + z * UPX; dirty = true;
    for (let gy = Math.max(0, Math.floor((G - ry) / FCY)); gy <= Math.min(GH - 1, (G + ry) / FCY); gy++) for (let gx = Math.max(0, Math.floor((x - rx) / FCX)); gx <= Math.min(GW - 1, (x + rx) / FCX); gx++) {
      if (((gx * FCX + FCX / 2 - x) / rx) ** 2 + ((gy * FCY + FCY / 2 - G) / ry) ** 2 > 1.1) continue;
      for (let i = gy * GW + gx; i < NC; i += NP) if (walk[i] && Math.abs(hz[i] - z) < 0.6) walk[i] = 0; } };
  // nodes indexed by where they appear on screen, for clicks
  const SH = GH + 8, head = new Int32Array(GW * SH).fill(-1), nextN = new Int32Array(NC).fill(-1);
  for (let i = 0; i < NC; i++) if (walk[i]) { const [x, y] = nodeXY(i), sy = y / FCY | 0; if (y < 0 || sy >= SH) continue; const k = sy * GW + (x / FCX | 0); nextN[i] = head[k]; head[k] = i; }
  // nearest place to stand to a screen point. With a height: the one on that level. Without: what the eye sees there (a floor hidden
  // behind something counts as 70 px further away)
  function nearestWalkable(x, y, z) {
    const cx = Math.max(0, Math.min(GW - 1, x / FCX | 0)), cy = Math.max(0, Math.min(SH - 1, y / FCY | 0)); let best = -1, bd = 1e9;
    for (let r = 0; r < 130; r++) {
      if (best >= 0 && (r - 1) * FCX > bd) break;
      for (let dy = -r; dy <= r; dy++) { const sy = cy + dy; if (sy < 0 || sy >= SH) continue; const edge = Math.abs(dy) === r;
        for (let dx = -r; dx <= r; dx += edge ? 1 : 2 * r || 1) { const sx = cx + dx; if (sx < 0 || sx >= GW) continue;
          for (let i = head[sy * GW + sx]; i >= 0; i = nextN[i]) { if (!walk[i]) continue;
            const pen = z == null ? (hid[i] ? 70 : 0) : Math.abs(hz[i] - z) > 0.45 ? 600 : 0, d = Math.hypot(dx * FCX, dy * FCX) + pen; if (d < bd) { bd = d; best = i; } } } } }
    return best < 0 ? null : cellAt(best);
  }

  // ---- A* over the floors, costs in ground metres. Neighbours must be within one step of each other in height, so a ledge, a rail or
  // a landing overhead is a wall, and the only way up is the stairs.
  const hx = FCX / PPM, hy = FCY * GROUND_Y / PPM, hd = Math.hypot(hx, hy);
  const N8 = [[1,0,hx],[-1,0,hx],[0,1,hy],[0,-1,hy],[1,1,hd],[1,-1,hd],[-1,1,hd],[-1,-1,hd]];
  const link = (i, dx, dy) => { const q = i % NP, x = q % GW + dx, y = ((q / GW) | 0) + dy; if (x < 0 || y < 0 || x >= GW || y >= GH) return -1;
    let best = -1, bd = STEP + 1e-4; for (let j = y * GW + x; j < NC; j += NP) if (walk[j]) { const d = Math.abs(hz[j] - hz[i]); if (d <= bd) { bd = d; best = j; } } return best; };
  // Float64 scores: a Float32 store rounds, and a path can then "improve"
  // a node by a rounding error forever.  Closed set + typed binary heap.
  const gScore = new Float64Array(NC), parent = new Int32Array(NC), stamp = new Uint32Array(NC), closed = new Uint32Array(NC);
  const hf = new Float64Array(NC * 4), hi = new Int32Array(NC * 4);
  let gen = 0;
  // clearance: how many cells to the nearest wall, ledge or furniture (capped at 3), so routes keep off the edges
  const clr = new Uint8Array(NC), cq = new Int32Array(NC), D4 = [[1,0],[-1,0],[0,1],[0,-1]];
  function clearance() {
    if (!dirty) return; dirty = false; let qh = 0, qt = 0;
    for (let i = 0; i < NC; i++) { clr[i] = walk[i] ? 9 : 0; if (walk[i] && D4.some(([a, b]) => link(i, a, b) < 0)) { clr[i] = 1; cq[qt++] = i; } }
    while (qh < qt) { const i = cq[qh++], d = clr[i] + 1; if (d > 3) continue; for (const [a, b] of D4) { const j = link(i, a, b); if (j >= 0 && clr[j] > d) { clr[j] = d; cq[qt++] = j; } } }
  }
  const EDGE_COST = [0, 0.9, 0.35, 0.1, 0, 0, 0, 0, 0, 0];   // extra cost per step for hugging an edge
  function astar(A, B) {   // between two places to stand; returns plan points [X, G, height]
    if (!A || !B) return null; gen++; clearance();
    let n = 0;
    const push = (f, i) => { let k = n++; while (k > 0) { const p = (k - 1) >> 1; if (hf[p] <= f) break; hf[k] = hf[p]; hi[k] = hi[p]; k = p; } hf[k] = f; hi[k] = i; };
    const pop = () => { const top = hi[0]; n--; const f = hf[n], i = hi[n]; let k = 0;
      for (;;) { let c = 2 * k + 1; if (c >= n) break; if (c + 1 < n && hf[c + 1] < hf[c]) c++; if (hf[c] >= f) break; hf[k] = hf[c]; hi[k] = hi[c]; k = c; }
      hf[k] = f; hi[k] = i; return top; };
    const s = A.n, t = B.n, tx = (t % NP) % GW, ty = ((t % NP) / GW) | 0, h = i => { const q = i % NP; return Math.hypot((q % GW - tx) * hx, (((q / GW) | 0) - ty) * hy); };
    stamp[s] = gen; gScore[s] = 0; parent[s] = -1; push(h(s), s);
    while (n > 0 && n < hf.length - 8) {
      const i = pop();
      if (closed[i] === gen) continue;
      closed[i] = gen;
      if (i === t) break;
      for (let q = 0; q < 8; q++) {
        const dx = N8[q][0], dy = N8[q][1], j = link(i, dx, dy);
        if (j < 0 || closed[j] === gen || (dx && dy && (link(i, dx, 0) < 0 || link(i, 0, dy) < 0))) continue;
        const g = gScore[i] + N8[q][2] * (1 + EDGE_COST[clr[j]]);
        if (stamp[j] === gen && g >= gScore[j]) continue;
        stamp[j] = gen; gScore[j] = g; parent[j] = i; push(g + h(j), j);
      }
    }
    if (closed[t] !== gen) return null;
    const cells = []; for (let i = t; i !== -1; i = parent[i]) { const q = i % NP; cells.push([(q % GW) * FCX + FCX / 2, ((q / GW) | 0) * FCY + FCY / 2, hz[i]]); }
    return cells.reverse();
  }
  // walk a straight line over the floors from a to b, going up and down steps on the way: the height at the far end, or null if blocked
  const trace = (a, b, room) => { const n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], (b[1] - a[1]) * GROUND_Y) / 5)); let z = a[2];
    for (let k = 1; k <= n; k++) { const i = floorAt(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, z); if (i < 0) return null; z = hz[i];
      if (room && clr[i] < 2 && k / n * (n * 5) > 24 && (1 - k / n) * (n * 5) > 24) return null; } return z; };
  const same = (z, w) => z !== null && Math.abs(z - w) < 0.02;
  function pull(p) {   // string-pulling so paths run straight across open floor, without shaving furniture corners
    if (!p || p.length < 3) return p; const out = [p[0]]; let a = 0;
    while (a < p.length - 1) { let b = p.length - 1; while (b > a + 1 && !same(trace(p[a], p[b], true), p[b][2])) b -= b - a > 60 ? 6 : 1; b = Math.max(b, a + 1); out.push(p[b]); a = b; }
    return out;
  }
  function smooth(p) {   // then round each corner with a Catmull-Rom curve, if the curve stays on the floor. Returns screen points [x, y, height]
    p = pull(p); if (!p) return p;
    let out = [p[0]];
    if (p.length < 3) out = p; else for (let i = 0; i < p.length - 1; i++) {
      const p0 = p[Math.max(0, i - 1)], p1 = p[i], p2 = p[i + 1], p3 = p[Math.min(p.length - 1, i + 2)];
      const seg = [], n = Math.max(2, Math.min(8, Math.round(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 40)));
      for (let k = 1; k <= n; k++) { const t = k / n, t2 = t * t, t3 = t2 * t;
        seg.push([0, 1].map(j => 0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3))); }
      let good = true, prev = out[out.length - 1];
      for (const q of seg) { const z = trace(prev, q); if (z === null) { good = false; break; } q[2] = z; prev = q; }
      if (good && same(prev[2], p2[2])) out.push(...seg); else out.push(p2);
    }
    return out.map(q => [q[0], q[1] - q[2] * UPX, q[2]]);
  }
  // walk someone along their path by `budget` metres of ground. The feet follow the real floor, so they rise one tread at a time
  function walkAlong(a, budget, dt) {
    while (budget > 0 && a.path.length) {
      const [tx, ty, tz] = a.path[0], X = a.x, G = a.y + a.z * UPX, dx = tx - X, dy = ty + tz * UPX - G, len = Math.hypot(dx, dy * GROUND_Y) / PPM;
      if (len > 1e-4) a.dir = dirOf(dx, dy);
      const f = len <= budget ? 1 : budget / len, nx = X + dx * f, ng = G + dy * f;
      let i = floorAt(nx, ng, a.fz ?? a.z, STEP + 0.02); if (i < 0) i = floorAt(nx, ng, tz);
      if (i >= 0) a.fz = hz[i]; else if (f === 1) a.fz = tz;
      a.x = nx; a.y = ng - a.z * UPX;
      if (f === 1) { a.path.shift(); budget -= len; a.walked += len; } else { a.walked += budget; budget = 0; }
    }
    settle(a, dt);
  }
  const settle = (a, dt) => { if (a.fz == null || a.z === a.fz) return; const G = a.y + a.z * UPX, d = a.fz - a.z;   // the foot comes up onto the tread in about a tenth of a second
    a.climb = 0.25; a.z = Math.abs(d) < 0.004 ? a.fz : a.z + d * (1 - Math.exp(-dt * 16)); a.y = G - a.z * UPX; };
  const put = (a, c) => { a.x = c.x; a.y = c.y; a.z = a.fz = c.z; };
  const level = a => Math.abs((a.z || 0) - det.z) < 1.3;   // near enough in height to talk
  const feet = a => scene.nav ? footDepth(a.y, a.z || 0) : depthAt(Math.max(0, Math.min(W - 1, a.x | 0)), Math.max(0, Math.min(H - 1, a.y | 0)));

  // ---- sprites with per-pixel depth test
  const FP = dMeta.frame, SPR_S = LIVE ? 1.18 : 1, FPS = Math.round(FP * SPR_S), AX = Math.round(dMeta.anchor[0] * SPR_S), AY = Math.round(dMeta.anchor[1] * SPR_S);   // people drawn ~18% larger so faces read
  let scratch = document.createElement('canvas'); scratch.width = scratch.height = FPS;
  let sx2 = scratch.getContext('2d'); const out = sx2.createImageData(FPS, FPS); const od = out.data;
  const SRCX = new Int32Array(FPS).map((_, i) => Math.min(FP - 1, (i / SPR_S) | 0));
  function lightAt(x, y) {      // how lit the floor is around the feet (0..1)
    let s = 0, n = 0;
    for (let dy = -24; dy <= 24; dy += 12) for (let dx = -36; dx <= 36; dx += 12) {
      const X = Math.round(x + dx), Y = Math.round(y + dy); if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
      const k = ((Y >> 2) * LW + (X >> 2)) * 4; s += (bgPx[k] * 0.3 + bgPx[k + 1] * 0.55 + bgPx[k + 2] * 0.15) / 255; n++;
    }
    return n ? s / n : 0.3;
  }
  // the 2D paintings have their own colours and hats: there the dye only leans the coat toward its shade, and no hat is drawn on top
  // crowd variants: curVar = { ws, hs, tint:[r,g,b] } stretches the body and dyes the coat (rows below the head)
  const MAPS = new Map();
  const mapFor = (ws, hs) => { const k = ws + ':' + hs; let m = MAPS.get(k); if (m) return m;
    const ax0 = dMeta.anchor[0], ay0 = dMeta.anchor[1];
    m = { cx: new Int32Array(FPS).map((_, i) => { const v = Math.round(ax0 + (i - AX) / (SPR_S * ws)); return v < 0 || v >= FP ? -1 : v; }),
          cy: new Int32Array(FPS).map((_, i) => { const v = Math.round(ay0 + (i - AY) / (SPR_S * hs)); return v < 0 || v >= FP ? -1 : v; }) };
    MAPS.set(k, m); return m; };
  function headOf(src, srcW, col, row) {   // where the head is, measured once per frame of the sheet, from the sheet itself
    const key = srcW + ':' + col + ':' + row; let hb = HEADS.get(key); if (hb) return hb;
    const sx0 = col * FP, sy0 = row * FP; let top = -1;
    for (let y = 3; y < FP && top < 0; y++) for (let x = 0; x < FP; x++) if (src[((sy0 + y) * srcW + sx0 + x) * 4 + 3] > 40) { top = y; break; }
    const fh = Math.max(1, dMeta.anchor[1] - top), band = (f0, f1) => { let sx = 0, n = 0;
      for (let y = Math.max(3, Math.round(top + f0 * fh)); y < Math.min(FP, Math.round(top + f1 * fh)); y++) for (let x = 0; x < FP; x++) if (src[((sy0 + y) * srcW + sx0 + x) * 4 + 3] > 40) { sx += x; n++; }
      return n ? sx / n : FP / 2; };
    hb = { top, fh, hx: band(0, 0.07), face: band(0.06, 0.12), faceLow: band(0.16, 0.23), body: band(0.3, 0.5) }; HEADS.set(key, hb); return hb;
  }
  function drawSprite(src, srcW, col, row, fx, fy, light, footAt, ghost) {
    const ox = Math.round(fx) - AX, oy = Math.round(fy) - AY, V = curVar; curVar = null;
    const footD = footAt || depthAt(Math.min(W - 1, Math.max(0, Math.round(fx))), Math.min(H - 1, Math.max(0, Math.round(fy))));
    const t = Math.min(0.98, Math.max(0.38, 0.26 + light * 1.6)), warm = Math.min(1, light * 2.5);
    let mr = t * (1 + 0.1 * warm), mg = t * 0.97, mb = t * (1.05 - 0.25 * warm);
    if (LIT && src !== npcPx) { const q = litAt(fx, fy); mr = q[0] * q[1]; mg = q[0] * q[2]; mb = q[0] * q[3]; }
    const sx0 = col * FP, sy0 = row * FP;
    const ws = V ? V.ws : 1, hs = V ? V.hs : 1, M = V ? mapFor(ws, hs) : null, CX = M ? M.cx : SRCX, CY = M ? M.cy : SRCX;
    const hb = (V || wantBox) ? headOf(src, srcW, col, row) : null, dyeFrom = V && V.tint && hb ? hb.top + hb.fh * 0.16 : 1e9;
    const tr = V && V.tint ? V.tint[0] : 1, tg = V && V.tint ? V.tint[1] : 1, tb = V && V.tint ? V.tint[2] : 1;
    const dyeK = cast2d ? 0.5 : 1, dyeL = cast2d ? 3 / (tr + tg + tb) : 1.05;
    const gA0 = ghost ? ghost.a : 0;
    // off screen: nothing to draw (the head box is not needed there either)
    if (ox > cam.drawnX + VW || ox + FPS < cam.drawnX || oy > cam.drawnY + VH || oy + FPS < cam.drawnY) { onStep = false; if (hb) lastBox = null; return; }
    // the same frame at the same spot as last time (people standing about): reuse the finished pixels
    let sid = SRCID.get(src); if (!sid) { sid = ++srcN; SRCID.set(src, sid); }
    const key = sid + ',' + col + ',' + row + ',' + ox + ',' + oy + ',' + (V ? V.ws + ':' + V.hs + ':' + V.tint : '') + ',' + Math.round(mr * 200) + ',' + Math.round(mg * 200) + ',' + Math.round(mb * 200) + ',' + Math.round(footD * 100) + ',' + (onStep ? 1 : 0) + ',' + (gA0 > 0.02 ? Math.round(gA0 * 20) : 0);
    const hit = SPRC.get(key);
    if (hit) { onStep = false; fg.drawImage(hit.cv, ox, oy); if (ghost) ghost.a += ((hit.ratio < 0.45 ? 1 : 0) - ghost.a) * 0.12;
      if (hb) { const ax0 = dMeta.anchor[0], ay0 = dMeta.anchor[1], X = v => ox + AX + (v - ax0) * SPR_S * ws, Yy = v => oy + AY + (v - ay0) * SPR_S * hs;
        lastBox = hb.top < 0 ? null : { hx: X(hb.hx), face: X(hb.face), faceLow: X(hb.faceLow), body: X(hb.body), top: Yy(hb.top), fy, H: fy - Yy(hb.top), ox, oy, ws }; }
      return; }
    let shown = 0, all = 0; const slack = onStep ? 0.36 : BIAS, gA = gA0; onStep = false;
    for (let y = 0; y < FPS; y++) {
      const Y = oy + y, rowOut = y * FPS * 4;
      const inY = Y >= 0 && Y < H, dy = (fy - Y) / PPM;
      // camera depth of the character at this sprite row: above the feet the
      // body is vertical (nearer by UP_DEPTH per screen metre); below the feet
      // treat it like the floor so the ground never hides the shoes
      const cd = (dy >= 0 ? footD - dy * UP_DEPTH : footD + dy * FLOOR_DEPTH) - (dy < 0.3 ? slack : BIAS);
      const sy = CY[y], edge = sy < 3;   // the ink outline of the frame above bleeds 2 rows in: skip them
      const rowSrc = (sy0 + Math.max(0, sy)) * srcW + sx0, dye = sy >= dyeFrom;
      for (let x = 0; x < FPS; x++) {
        const sxx = CX[x];
        if (sxx < 0 || edge) { od[rowOut + x * 4 + 3] = 0; continue; }
        const si = (rowSrc + sxx) * 4, o = rowOut + x * 4, a = src[si + 3];
        const X = ox + x;
        if (!a || !inY || X < 0 || X >= W) { od[o + 3] = 0; continue; }
        all++;
        if (depthAt(X, Y) < cd) {   // behind something. When the detective is mostly out of sight, his shape shows through faintly
          if (gA > 0.02) { od[o] = 240; od[o + 1] = 205; od[o + 2] = 140; od[o + 3] = a * gA * ((x + y) & 1 ? 0.5 : 0.3); } else od[o + 3] = 0; continue; }
        shown++;
        if (dye) { const r = src[si], g = src[si + 1], b = src[si + 2], l = (r + g + b) / 3;   // dye the darker cloth, leave hands and shirt fronts alone
          const k = (l < 150 ? 1 : Math.max(0, 1 - (l - 150) / 60)) * dyeK, L = l * dyeL;
          od[o] = (r + (L * tr - r) * k) * mr; od[o + 1] = (g + (L * tg - g) * k) * mg; od[o + 2] = (b + (L * tb - b) * k) * mb; }
        else { od[o] = src[si] * mr; od[o + 1] = src[si + 1] * mg; od[o + 2] = src[si + 2] * mb; }
        od[o + 3] = a;
      }
    }
    if (ghost) ghost.a += ((all && shown / all < 0.45 ? 1 : 0) - ghost.a) * 0.12;
    if (ctxLost(sx2)) { scratch = document.createElement('canvas'); scratch.width = scratch.height = FPS; sx2 = scratch.getContext('2d'); }
    sx2.putImageData(out, 0, 0);
    fg.drawImage(scratch, ox, oy);
    { let e = SPRC.size >= 96 ? SPRC.keys().next().value : null, cv; if (e != null) { cv = SPRC.get(e).cv; SPRC.delete(e); } else { cv = document.createElement('canvas'); cv.width = cv.height = FPS; }
      const cx = cv.getContext('2d'); cx.clearRect(0, 0, FPS, FPS); cx.drawImage(scratch, 0, 0); SPRC.set(key, { cv, ratio: all ? shown / all : 1 }); }
    if (hb) {
      const ax0 = dMeta.anchor[0], ay0 = dMeta.anchor[1], X = v => ox + AX + (v - ax0) * SPR_S * ws, Yy = v => oy + AY + (v - ay0) * SPR_S * hs;
      lastBox = hb.top < 0 ? null : { hx: X(hb.hx), face: X(hb.face), faceLow: X(hb.faceLow), body: X(hb.body), top: Yy(hb.top), fy, H: fy - Yy(hb.top), ox, oy, ws };
    }
  }
  let onStep = false;   // on a stair the next tread may cut a shoe: allow the feet more slack
  let wantBox = false, lastBox = null, curVar = null; const HEADS = new Map();
  const SPRC = new Map(), SRCID = new WeakMap(); let srcN = 0;   // finished sprite frames, reused while a figure stands still
  // ---- signature idles for the four bosses: Morgan's cigar, Taft's waistcoat, Baer's lump of coal, Armour's hat
  const GEST_KINDS = new Set(['morgan', 'taft', 'baer', 'armour']), gParts = [];
  const sideOf = d => (d === 0 || d === 1 || d === 7) ? -1 : (d === 3 || d === 4 || d === 5) ? 1 : 0;
  const faceUs = d => d >= 5 || d === 0 || d === 4;   // the face (and the hands in front) can be seen
  function gesture(a, B, now) {
    if (!B) return; if (window.__gestDbg) { const T = fg.getTransform(); window.__gestDbg[a.kind] = Object.assign({ dir: a.dir, ga: fg.globalAlpha, gco: fg.globalCompositeOperation, T: [T.a, T.e, T.f], cv: fg.canvas.id || fg.canvas.width }, B); } const H = B.H, side = sideOf(a.dir % 8), t = (now + (a.t0 || 0)) / 1000, low = window.BMC_LOW;
    const ink = '#120c08';
    if (a.kind === 'morgan') {
      const cyc = t % 7, puff = cyc < 1.2 ? Math.sin(cyc / 1.2 * Math.PI) : 0;
      const lean = B.faceLow - B.body, sd = Math.abs(lean) > H * 0.012 ? Math.sign(lean) : 0.6;   // which way his face points
      const mx = B.faceLow + sd * H * 0.03, my = B.top + H * 0.205;   // below the top hat
      if (faceUs(a.dir % 8)) {   // the cigar, and its ember brightening as he draws on it
        fg.save(); fg.strokeStyle = '#7a5434'; fg.lineWidth = Math.max(2, H * 0.016); fg.lineCap = 'round';
        fg.beginPath(); fg.moveTo(mx, my); fg.lineTo(mx + sd * H * 0.05, my + H * 0.006); fg.stroke();
        const ex = mx + sd * H * 0.052, ey = my + H * 0.006, er = H * (0.009 + 0.008 * puff);
        const g = fg.createRadialGradient(ex, ey, 0, ex, ey, er * 3.2); g.addColorStop(0, `rgba(255,190,90,${0.85})`); g.addColorStop(0.35, `rgba(255,110,40,${0.45 + 0.4 * puff})`); g.addColorStop(1, 'rgba(255,90,30,0)');
        fg.fillStyle = g; fg.beginPath(); fg.arc(ex, ey, er * 3.2, 0, 7); fg.fill(); fg.restore();
      }
      if (!low && (Math.random() < (cyc > 1.2 && cyc < 3.2 ? 0.5 : 0.06))) gParts.push({ x: mx + sd * H * 0.05, y: my, vx: sd * 6 + (Math.random() - 0.5) * 5, vy: -9 - Math.random() * 8, r: H * 0.012, t: 0, life: 3.2 });
    } else if (a.kind === 'taft') {   // every so often he tugs his waistcoat down over the belly and settles
      const cyc = t % 9; if (cyc < 1.4) {
        const k = Math.sin(cyc / 1.4 * Math.PI), y0 = Math.round(B.top + H * 0.40 - B.oy), hh = Math.round(H * 0.2), d = Math.round(k * Math.max(3, H * 0.038));   // big enough to read on a projector
        fg.drawImage(scratch, 0, y0, FPS, hh, B.ox, B.oy + y0 + d, FPS, hh);   // the waistcoat band, pulled down
      }
    } else if (a.kind === 'baer') {   // turns a lump of anthracite over in his fingers
      if (!faceUs(a.dir % 8)) return;
      const ln = B.face - B.body, sdb = Math.abs(ln) > H * 0.012 ? Math.sign(ln) : 1, hx = B.body + sdb * H * 0.1, hy = B.top + H * 0.5 + Math.sin(t * 1.3) * H * 0.008, r = H * 0.028, rot = t * 1.1;
      fg.save(); fg.translate(hx, hy); fg.rotate(rot); fg.fillStyle = '#16120f'; fg.strokeStyle = ink; fg.lineWidth = 1;
      fg.beginPath(); [[1, 0.1], [0.5, 0.9], [-0.6, 0.8], [-1, -0.1], [-0.3, -0.9], [0.6, -0.7]].forEach(([x, y], i) => fg[i ? 'lineTo' : 'moveTo'](x * r, y * r)); fg.closePath(); fg.fill(); fg.stroke();
      const gl = 0.5 + 0.5 * Math.sin(t * 2.2); fg.fillStyle = `rgba(190,200,215,${0.35 + 0.45 * gl})`; fg.beginPath(); fg.moveTo(0.1 * r, -0.6 * r); fg.lineTo(0.55 * r, -0.5 * r); fg.lineTo(0.3 * r, 0.05 * r); fg.closePath(); fg.fill();
      fg.restore();
    } else if (a.kind === 'armour' && !cast2d) {   // (his 2D painting already wears it) a black bowler (as in his boss art), tipped now and then
      const cyc = t % 10, k = cyc < 1.6 ? Math.sin(cyc / 1.6 * Math.PI) : 0, w = H * 0.095, hx = B.hx, hy = B.top + H * 0.058;
      const ln = B.face - B.body, sda = Math.abs(ln) > H * 0.012 ? Math.sign(ln) : 1;
      fg.save(); fg.translate(hx + sda * w * 0.35, hy - k * H * 0.035); fg.rotate(-sda * k * 0.32); fg.translate(-sda * w * 0.35, 0);
      fg.fillStyle = '#18171a'; fg.strokeStyle = ink; fg.lineWidth = 1.2;
      fg.beginPath(); fg.ellipse(0, 0, w * 0.82, w * 0.19, 0, 0, 7); fg.fill(); fg.stroke();   // brim
      fg.beginPath(); fg.moveTo(-w * 0.52, 0); fg.bezierCurveTo(-w * 0.6, -w * 0.92, w * 0.6, -w * 0.92, w * 0.52, 0); fg.closePath(); fg.fill(); fg.stroke();   // round crown
      fg.fillStyle = '#050405'; fg.fillRect(-w * 0.53, -w * 0.16, w * 1.06, w * 0.12);   // band
      fg.fillStyle = 'rgba(255,230,190,.18)'; fg.beginPath(); fg.ellipse(-w * 0.2, -w * 0.45, w * 0.2, w * 0.08, -0.3, 0, 7); fg.fill();
      fg.restore();
    }
  }
  // ---- street crowd kit: four body builds x coat dyes x hats, mixed so no two neighbours match
  const BUILDS = [{ ws: 0.9, hs: 1.04 }, { ws: 1, hs: 1 }, { ws: 1.13, hs: 0.98 }, { ws: 1.26, hs: 0.96 }];
  const DYES = [null, [0.78, 0.66, 0.52], [0.55, 0.62, 0.8], [0.68, 0.72, 0.52], [0.86, 0.84, 0.82], [0.7, 0.5, 0.45]];   // as painted, brown, navy, olive, grey, oxblood
  const HATS = { gent: [null, 'homburg', 'top', 'bowler'], worker: [null, 'cap', 'bowler'], woman: [null], police: [null] };   // null: the hat he was painted with
  const HATC = ['#222124', '#3a2c22', '#2c2f36', '#4a4036'];
  function crowdKit() {
    if (!LIVE) return; let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const crowd = actors.filter(a => a !== otto && !a.town && !a.footAt && HATS[a.kind]).sort((p, q) => p.x - q.x || p.y - q.y);
    const near = (a, b) => Math.hypot(a.x - b.x, (a.y - b.y) * 1.6) < 340;
    for (const a of crowd) {
      const nb = crowd.filter(b => b !== a && b.v && near(a, b)); let best = null, bs = -1;
      for (let k = 0; k < 24; k++) {
        const v = { b: Math.floor(rnd() * 4), d: Math.floor(rnd() * DYES.length), h: Math.floor(rnd() * HATS[a.kind].length), c: Math.floor(rnd() * HATC.length) };
        if (a.kind === 'police') { v.d = 0; v.b = Math.min(v.b, 2); }
        const sc = nb.reduce((m, b) => Math.min(m, (b.v.k.b !== v.b) + (b.v.k.d !== v.d) + (b.kind !== a.kind || b.v.k.h !== v.h)), 3) + rnd() * 0.1;
        if (sc > bs) { bs = sc; best = v; } }
      a.v = Object.assign({ k: best, tint: DYES[best.d], hat: HATS[a.kind][best.h], hatC: HATC[best.c] }, BUILDS[best.b]);
    }
  }
  function hat(kind, B, col) {
    const H = B.H, w = H * 0.085 * Math.min(1.15, B.ws || 1), x = B.hx, y = B.top + H * 0.064, ink = '#120c08';
    fg.save(); fg.translate(x, y); fg.fillStyle = col; fg.strokeStyle = ink; fg.lineWidth = 1.1; fg.beginPath();
    if (kind === 'cap') { fg.moveTo(-w * 0.62, 0); fg.bezierCurveTo(-w * 0.6, -w * 0.62, w * 0.55, -w * 0.62, w * 0.62, -w * 0.02); fg.lineTo(w * 0.95, w * 0.1); fg.lineTo(w * 0.5, w * 0.12); fg.closePath(); }
    else if (kind === 'top') { fg.ellipse(0, 0, w * 0.8, w * 0.16, 0, 0, 7); fg.fill(); fg.stroke(); fg.beginPath(); fg.rect(-w * 0.48, -w * 1.15, w * 0.96, w * 1.12); }
    else { fg.ellipse(0, 0, w * (kind === 'homburg' ? 0.9 : 0.8), w * 0.18, 0, 0, 7); fg.fill(); fg.stroke(); fg.beginPath();
      if (kind === 'homburg') { fg.moveTo(-w * 0.52, 0); fg.lineTo(-w * 0.5, -w * 0.6); fg.quadraticCurveTo(0, -w * 0.45, w * 0.5, -w * 0.6); fg.lineTo(w * 0.52, 0); fg.closePath(); }
      else { fg.moveTo(-w * 0.52, 0); fg.bezierCurveTo(-w * 0.58, -w * 0.82, w * 0.58, -w * 0.82, w * 0.52, 0); fg.closePath(); } }
    fg.fill(); fg.stroke();
    if (kind !== 'cap') { fg.fillStyle = 'rgba(0,0,0,.35)'; fg.fillRect(-w * 0.5, -w * 0.2, w, w * 0.13); }
    fg.fillStyle = 'rgba(255,235,200,.14)'; fg.beginPath(); fg.ellipse(-w * 0.18, -w * 0.42, w * 0.18, w * 0.07, -0.3, 0, 7); fg.fill();
    fg.restore();
  }
  function drawGParts(dt) {
    for (let i = gParts.length - 1; i >= 0; i--) { const p = gParts[i]; p.t += dt; if (p.t > p.life) { gParts.splice(i, 1); continue; }
      p.x += p.vx * dt + Math.sin(p.t * 2.3 + i) * 0.25; p.y += p.vy * dt; p.vy *= 0.995; const f = p.t / p.life;
      fg.fillStyle = `rgba(200,195,185,${0.28 * (1 - f) * Math.min(1, p.t * 4)})`; fg.beginPath(); fg.arc(p.x, p.y, Math.max(0, p.r * (1 + f * 3)), 0, 7); fg.fill(); }
  }
  function shadow(x, y, s = 1, d = 0) {
    if (d && depthAt(Math.max(0, Math.min(W - 1, x | 0)), Math.max(0, Math.min(H - 1, y | 0))) < d - 0.45) return;   // the feet are out of sight
    const g = fg.createRadialGradient(x, y, 2, x, y, 30 * s);
    g.addColorStop(0, 'rgba(0,0,0,.42)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    fg.save(); fg.translate(x, y); fg.scale(1, 0.5); fg.translate(-x, -y);
    fg.fillStyle = g; fg.beginPath(); fg.arc(x, y, 30 * s, 0, 7); fg.fill(); fg.restore();
    if (LIT) {   // a soft cast shadow falling away from the room's brightest lamp nearby, so every figure agrees with the painted light
      let gx = 0, gy = 0, sum = 0; for (let a = 0; a < 8; a++) { const c = Math.cos(a * Math.PI / 4), n = Math.sin(a * Math.PI / 4), v = litAt(Math.max(0, Math.min(W - 1, x + c * 120)), Math.max(0, Math.min(H - 1, y + n * 60)))[0]; gx += c * v; gy += n * v; sum += v; }
      const m = Math.hypot(gx, gy), k = sum > 0 ? Math.min(1, m / sum * 4) : 0;
      if (k > 0.08) { const ux = -gx / m, uy = -gy / m, len = 34 * s * (0.6 + k);
        const cx = x + ux * len * 0.55, cy = y + uy * len * 0.28, sh = fg.createRadialGradient(cx, cy, 2, cx, cy, len);
        sh.addColorStop(0, `rgba(0,0,0,${0.22 * k})`); sh.addColorStop(1, 'rgba(0,0,0,0)');
        fg.save(); fg.translate(cx, cy); fg.rotate(Math.atan2(uy * 0.5, ux)); fg.scale(1, 0.32); fg.translate(-cx, -cy);
        fg.fillStyle = sh; fg.beginPath(); fg.arc(cx, cy, len, 0, 7); fg.fill(); fg.restore(); }
    }
  }

  // ---- story content
  const P = scene.points;
  // the lobby reuses the street's point names: start inside the door, the clerk stands in for the witness
  if (PACKING || DEPOT) P.register_stand = P.letter_stand;
  // (people's spots, and the spot for the passer-by and the curiosity in each room, are set in the room's own scene file)
  for (const k in P) P[k].z = P[k].world[2];
  if (NEWS) P.register_stand = P.baer_stand;
  if (LOBBY) Object.assign(P, { detective_start: P.lobby_start, npc_bystander: P.clerk, clue_case: P.register_stand, clue_newsstand: P.stairs, door: P.lobby_exit });
  else if (QS.get('from') && P.door) P.detective_start = { x: P.door.x - 40, y: P.door.y + 60, z: P.door.z };
  // fade in when arriving through a door, fade out when leaving through one
  if (QS.get('from') || LOBBY) { document.body.style.opacity = 0; requestAnimationFrame(() => { document.body.style.transition = 'opacity .3s'; document.body.style.opacity = 1; }); }
  const goScene = (scene, from) => { sound('paper'); if (window.BMCAudio) BMCAudio.setIndoor(!!scene); document.body.style.transition = 'opacity .3s'; document.body.style.opacity = 0;
    setTimeout(() => { const u = new URL(location.href); scene ? u.searchParams.set('scene', scene) : u.searchParams.delete('scene'); u.searchParams.set('from', from); location.href = u; }, 320); };
  const EXITS = new Set(['door', 'exit', 'kitchen']);
  const dirOf = (dx, dy) => { const a = Math.atan2(-dy * GROUND_Y, dx); return ((Math.round(a / (Math.PI / 4)) % 8) + 8) % 8; };
  const det = { x: P.detective_start.x, y: P.detective_start.y, z: 0, ghost: { a: 0 }, dir: 6, walked: 0, path: [], goal: null };
  put(det, nearestWalkable(det.x, det.y, scene.nav ? P.detective_start.z : null));
  const npc = { x: P.npc_bystander.x, y: P.npc_bystander.y, z: P.npc_bystander.z || 0 };
  // live street: Otto waits on his own at the curb by his streetcar, lit by the lamp, a few steps from the start
  if (LIVE && !LOBBY) { const c = nearestWalkable(det.x - 330, det.y + 70); if (c) put(npc, c); }
  const cam = { x: 0, y: 0, drawnX: null, drawnY: null, lead: null };
  block(npc.x, npc.y, 30, 15, npc.z);
  const hotspots = [
    { id: 'case', obj: 'o-case', x: P.clue_case.x, y: P.clue_case.y, r: 34, label: 'Spectacle case', stand: [P.clue_case.x - 30, P.clue_case.y + 26],
      kicker: 'Evidence · sidewalk by the motor car', title: 'A steel spectacle case',
      body: '<p>Dented deep at one end, as if struck hard enough to fold the metal. The lenses inside are whole.</p><p>The Colonel carried a case like this in his breast pocket, beside the folded pages of tonight\'s speech.</p><p class="note">Who dropped it here, and when?</p>' },
    { id: 'news', obj: 'o-news', x: P.clue_newsstand.x, y: P.clue_newsstand.y, r: 44, label: 'Newsstand', stand: [P.clue_newsstand.x - 60, P.clue_newsstand.y + 70],
      kicker: 'Evidence · corner newsstand', title: 'The evening paper',
      body: '<p>A stack of the evening edition, still bundled. The front page announces that Colonel Roosevelt will speak tonight at the Auditorium.</p><p>Anyone who bought a copy knew where he was staying and when he would leave.</p><p class="note">The route was no secret.</p>' },
  ];
  if (LOBBY) {   // the lobby: the register on the desk, and the street door
    hotspots.length = 0;
    const u = $('o-case').parentNode;
    if (PFISTER) {
      $('obj').querySelector('p').textContent = 'The Pfister Hotel, the grandest house in Milwaukee. Two famous guests are still up.';
      u.innerHTML = '<li id="o-npc">Talk to the old banker by the fire</li><li id="o-taft">Talk to the big man by the lounge chairs</li><li id="o-menu">The program on the side table</li><li id="o-cert">The paper on the low table by the fire</li><li id="o-exit">Back to Third Street <small>(the street door)</small></li>';
      hotspots.push({ id: 'program', obj: 'o-menu', x: P.clue_menu.x, y: P.clue_menu.y, r: 32, label: 'Banquet program', stand: [P.menu_stand.x, P.menu_stand.y] },
                    { id: 'certificate', obj: 'o-cert', x: P.clue_cert.x, y: P.clue_cert.y, r: 32, label: 'Share certificate', stand: [P.cert_stand.x, P.cert_stand.y] },
                    { id: 'npc2', obj: 'o-taft', x: P.taft.x, y: P.taft.y - 90, r: 46, label: 'William Howard Taft, President of the United States', stand: [P.taft_stand.x, P.taft_stand.y] });
    } else if (NEWS) {
      $('obj').querySelector('p').textContent = 'The newsroom of an evening paper. The wires have not stopped since eight o\'clock.';
      u.innerHTML = '<li id="o-npc">Talk to the night editor</li><li id="o-op">Talk to the telegraph operator</li><li id="o-telegram">The telegram on the wire desk</li><li id="o-clip0">The clippings wall</li><li id="o-notes">A reporter\'s notes</li><li id="o-baer">The letter on a reporter\'s desk</li><li id="o-exit">Back to Third Street <small>(the street door)</small></li>';
      const hs = (id, label, k) => hotspots.push({ id, obj: 'o-' + k, x: P['clue_' + k].x, y: P['clue_' + k].y, r: 30, label, stand: [P[k + '_stand'].x, P[k + '_stand'].y] });
      hs('telegram', 'Telegram', 'telegram'); { // the four clippings are one board: one click, the pages inside (each still its own clue)
        const ks = ['clip0', 'clip1', 'clip2', 'clip3'], cx = ks.reduce((t, k) => t + P['clue_' + k].x, 0) / 4, cy = ks.reduce((t, k) => t + P['clue_' + k].y, 0) / 4;
        hotspots.push({ id: 'clip_board', obj: 'o-clip0', x: cx, y: cy, r: 44, label: 'The clippings wall (4 clippings)', stand: [P.clip1_stand.x, P.clip1_stand.y], board: ['clip_northern', 'clip_steel', 'clip_rat', 'clip_pinchot'] }); } hs('trust_notes', 'Reporter\'s notes', 'notes'); hs('baer_copy', 'Letter on the desk', 'baer');
      hotspots.push({ id: 'npc2', obj: 'o-op', x: P.operator.x, y: P.operator.y - 90, r: 46, label: 'Nora Brennan, telegraph operator', stand: [P.operator_stand.x, P.operator_stand.y] });
      if (window.Stakes) { hotspots.push({ id: 'wire_proof', obj: 'o-proof', x: P.clue_telegram.x - 170, y: P.clue_telegram.y + 40, r: 30, label: 'A wet proof sheet', stand: [P.telegram_stand.x - 150, P.telegram_stand.y + 30] });
        const li = document.createElement('li'); li.id = 'o-proof'; li.textContent = 'The proof sheet from the Evening Wire'; u.appendChild(li); }
    } else if (DEPOT) {
      $('obj').querySelector('p').textContent = 'Union Depot. A private railroad car waits on the siding, lamps lit.';
      u.innerHTML = '<li id="o-npc">Talk to the man in the private car</li><li id="o-letter">The letter on his desk</li><li id="o-coal">The book on the cabinet</li><li id="o-ledger">The ledger on the table</li><li id="o-order">The bundle on the baggage cart</li><li id="o-exit">Back to Third Street <small>(the street door)</small></li>';
      const hs = (id, label, k) => hotspots.push({ id, obj: 'o-' + k, x: P['clue_' + k].x, y: P['clue_' + k].y, r: 32, label, stand: [P[k + '_stand'].x, P[k + '_stand'].y] });
      hs('baer_letter', 'Letter on the desk', 'letter'); hs('porter_log', 'Book on the cabinet', 'coal'); hs('coal_ledger', 'Ledger on the table', 'ledger'); hs('coal_handbill', 'Bundle on the baggage cart', 'order');
    } else if (PACKING) {
      $('obj').querySelector('p').textContent = 'A packing house in the Menomonee Valley. The night shift is still at work.';
      u.innerHTML = '<li id="o-npc">Talk to the man by the office stairs</li><li id="o-log">The inspector\'s desk by the door</li><li id="o-ledger">The time clock wall: rules and pay ledger</li><li id="o-rail">The catwalk rail</li><li id="o-jungle">The clipping in the office</li><li id="o-letter">The letter on the office desk</li><li id="o-exit">Back to Third Street <small>(the street door)</small></li>';
      const hs = (id, label, k) => hotspots.push({ id, obj: 'o-' + k, x: P['clue_' + k].x, y: P['clue_' + k].y, r: 32, label, stand: [P[k + '_stand'].x, P[k + '_stand'].y] });
      { // Pass 3: two boards keep every card but cut the clicks (stamp + logbook; rules + pay ledger)
        const mid = (a, b) => [(P['clue_' + a].x + P['clue_' + b].x) / 2, (P['clue_' + a].y + P['clue_' + b].y) / 2];
        const [dx, dy] = mid('stamp', 'log');
        hotspots.push({ id: 'insp_board', obj: 'o-log', x: dx, y: dy, r: 52, label: 'Inspector\'s desk (2 things)', stand: [P.log_stand.x, P.log_stand.y], board: ['stamp', 'inspector_log'],
          boardTitle: 'The inspector\'s desk', boardIntro: 'The meat inspector\'s desk by the door. Look at both.' });
        hotspots.push({ id: 'clock_board', obj: 'o-ledger', x: P.clue_ledger.x, y: P.clue_ledger.y, r: 40, label: 'Time clock wall (2 things)', stand: [P.ledger_stand.x, P.ledger_stand.y], board: ['rules', 'child_ledger'],
          boardTitle: 'The time clock wall', boardIntro: 'The rules posted by the time clock, and the pay ledger on the shelf under it. Read both.' }); }
 hs('rail', 'Broken catwalk rail', 'rail'); hs('jungle', 'Newspaper clipping', 'jungle'); hs('company_letter', 'Letter on the desk', 'letter');
    } else if (STATION) {
      $('obj').querySelector('p').textContent = 'Central Police Station, North Broadway. They brought the shooter here.';
      u.innerHTML = '<li id="o-register">The booking ledger on the sergeant\'s desk</li><li id="o-npc">Talk to the desk sergeant</li><li id="o-prisoner">The man in the cell</li><li id="o-notes">The papers on the table</li><li id="o-exit">Back to Third Street <small>(the street door)</small></li>';
      hotspots.push({ id: 'notes', obj: 'o-notes', x: P.clue_notes.x, y: P.clue_notes.y, r: 34, label: 'Papers on the table', stand: [P.notes_stand.x, P.notes_stand.y] },
                    { id: 'blotter', obj: 'o-register', x: P.clue_register.x, y: P.clue_register.y, r: 34, label: 'Booking ledger', stand: [P.register_stand.x, P.register_stand.y] },
                    { id: 'prisoner', obj: 'o-prisoner', x: P.prisoner.x, y: P.prisoner.y - 90, r: 46, label: 'The prisoner', stand: [P.prisoner_stand.x, P.prisoner_stand.y] });
    } else {
      $('obj').querySelector('p').textContent = 'Inside the Hotel Gilpatrick, where they dragged the shooter.';
      u.innerHTML = '<li id="o-register">The hotel register on the front desk</li><li id="o-npc">Talk to the night clerk</li><li id="o-kitchen">Follow where they took him <small>(the kitchen door)</small></li><li id="o-exit">Back out to Third Street <small>(the street door)</small></li>';
      hotspots.push({ id: 'register', obj: 'o-register', x: P.clue_register.x, y: P.clue_register.y, r: 34, label: 'Hotel register', stand: [P.register_stand.x, P.register_stand.y] },
                    { id: 'kitchen', obj: 'o-kitchen', x: P.kitchen_door.x, y: P.kitchen_door.y - 100, r: 50, label: 'Kitchen passage: follow him', stand: [P.kitchen_door.x - 10, P.kitchen_door.y + 70] });
    }
    hotspots.push({ id: 'exit', obj: 'o-exit', x: P.lobby_exit.x + 20, y: P.lobby_exit.y - 110, r: 90, label: 'To Third Street', stand: [P.lobby_start.x + 30, P.lobby_start.y + 10] });
    if (PFISTER && QS.get('from') === 'street') setTimeout(() => toast('The Pfister Hotel, Wisconsin Avenue. Past eleven.'), 900);
    if (NEWS && QS.get('from') === 'street') setTimeout(() => toast('The newspaper office. The presses are waiting on the news from the hospital.'), 900);
    if (DEPOT && QS.get('from') === 'street') setTimeout(() => toast('Union Depot, by cab. Past eleven; the last train has gone.'), 900);
    if (PACKING && QS.get('from') === 'street') setTimeout(() => toast('The Menomonee Valley, by streetcar. Past eleven, and the packing house never sleeps.'), 900);
    if (STATION && QS.get('from') === 'lobby') setTimeout(() => toast('Central Police Station, North Broadway. A quarter of an hour later.'), 900);
  } else if (LIVE && window.CASE) {
    if (P.door) hotspots.push({ id: 'door', obj: 'o-door', x: P.door.x, y: P.door.y - 90, r: 90, label: 'Hotel Gilpatrick: go inside', stand: [P.door.x - 40, P.door.y + 40] });
    const near = (x, y) => { const c = nearestWalkable(x, y); return c ? [c.x, c.y] : [x, y]; };
    const [bx, by] = near(P.detective_start.x - 120, P.detective_start.y + 190), [nx, ny] = near(P.door.x - 70, P.door.y + 40);
    hotspots.push({ id: 'bill', obj: 'o-bill', x: bx, y: by, r: 30, label: 'Trampled paper', stand: [bx - 40, by + 24] },
                  { id: 'note', obj: 'o-note', x: nx, y: ny, r: 30, label: 'Scrap of paper', stand: [nx - 40, ny + 30] });
  } else { $('o-bill').remove(); $('o-note').remove(); }
  if (LIVE && !LOBBY) {   // the map: by streetcar to the packing house in the Menomonee Valley
    const li = document.createElement('li'); li.id = 'go-packing'; li.className = 'maplink';
    li.innerHTML = 'Menomonee Valley packing house <small>(take the streetcar: click here)</small>';
    li.style.cursor = 'pointer'; li.style.pointerEvents = 'auto'; li.onclick = e => { e.stopPropagation(); goScene('packing', 'street'); };
    $('o-case').parentNode.appendChild(li);
    const ld = document.createElement('li'); ld.id = 'go-depot'; ld.className = 'maplink';
    ld.innerHTML = 'Union Depot <small>(a cab to the rail yards: click here)</small>';
    ld.style.cursor = 'pointer'; ld.style.pointerEvents = 'auto'; ld.onclick = e => { e.stopPropagation(); goScene('depot', 'street'); };
    $('o-case').parentNode.appendChild(ld);
    const ln = document.createElement('li'); ln.id = 'go-news'; ln.className = 'maplink';
    ln.innerHTML = 'The newspaper office <small>(around the corner: click here)</small>';
    ln.style.cursor = 'pointer'; ln.style.pointerEvents = 'auto'; ln.onclick = e => { e.stopPropagation(); goScene('news', 'street'); };
    $('o-case').parentNode.appendChild(ln);
    const lp = document.createElement('li'); lp.id = 'go-pfister'; lp.className = 'maplink';
    lp.innerHTML = 'The Pfister Hotel <small>(a cab up Wisconsin Avenue: click here)</small>';
    lp.style.cursor = 'pointer'; lp.style.pointerEvents = 'auto'; lp.onclick = e => { e.stopPropagation(); goScene('pfister', 'street'); };
    $('o-case').parentNode.appendChild(lp);
  }
  if (window.Easy && Easy.on) document.querySelectorAll('#obj p, #obj li').forEach(e => { e.innerHTML = ezh(e.innerHTML); });
  const npcSpot = { id: 'npc', obj: 'o-npc', x: npc.x, y: npc.y - 90, r: 46, label: 'Bystander', stand: PFISTER || STATION ? [P.register_stand.x, P.register_stand.y, P.register_stand.z] : NEWS ? [npc.x - 85, npc.y + 45, npc.z] : LOBBY ? [npc.x + 90, npc.y + 40, npc.z] : [npc.x + 60, npc.y + 30] };
  const BUSTS = {};
  const bustOf = kind => { if (!(kind in BUSTS)) { const i = new Image(); i.src = PORTRAITS + kind + '_neutral.png'; BUSTS[kind] = i; } return BUSTS[kind]; };
  const NPC_LINE = 'I was right by the motor car. A man pushed close, there was a bang, and the crowd had him down. The Colonel stood up and told them not to hurt him!';
  // hidden curiosities (score.js): no glow, no marker, no Tab name; a faint sparkle now and then, and a name only under the pointer
  if (LIVE && window.Score) {
    const E = P.egg || { x: 0, y: 0 }, ES = P.egg_stand || {};
    const EGG_AT = STATION ? [['dream', 'A paper tucked on the coat stand', E.x, E.y]] : PACKING ? [['seidel', 'A handbill by the time clock', E.x, E.y]]
      : PFISTER ? [['pinchot', 'A pamphlet on the lounge table', E.x, E.y, ES.x, ES.y]] : DEPOT ? [['pin', 'Something under the bench', E.x, E.y]]
      : NEWS ? [['spike', 'A spike of killed wires', E.x, E.y]] : LOBBY ? [['faith', 'A pamphlet on the side table', E.x, E.y]] : [['bear', 'A toy in the shop window', 2870, 1080]];
    // sizes in scene px (1920 wide): 34 is the floor, about 24 px on a 1366x768 screen
    const SZ = { pin: 34, faith: 48, pinchot: 48, dream: 36, seidel: 42, bear: 42, spike: 48 };
    for (const [egg, label, x, y, stx, sty] of EGG_AT) { const img = new Image(); img.src = 'assets/eggs/' + egg + '_prop.png';
      hotspots.push({ id: 'egg_' + egg, egg, obj: null, x, y, r: Math.max(26, (SZ[egg] || 42) * 0.62), label, stand: [stx ?? x, sty ?? y + 40], img, sz: SZ[egg] || 42 }); }
  }
  // a piece of real history on the street wall: not a clue, not counted, takes no time (Dec 14)
  if (LIVE && !LOBBY && !STATION && !PACKING && !PFISTER && !DEPOT && !NEWS) {
    const st = nearestWalkable(1040, 560) || { x: 1040, y: 560 };
    hotspots.push({ id: 'poster', info: true, obj: null, x: 1120, y: 300, r: 40, label: 'Rally handbill on the wall', stand: [st.x, st.y],
      kicker: 'Real history · on the wall', title: 'Roosevelt speaks tonight',
      body: '<p>In 1912, for the first time, voters in about a dozen states picked their party\'s candidate in primary elections. Roosevelt won nine of them.</p>'
        + '<p>Party bosses still chose Taft, so Roosevelt formed a new party.</p><p class="note">Primaries were a Progressive idea: let the voters decide, not the bosses.</p>' });
  }
  // the height to stand at comes with the room's own marker, if the spot was placed from one
  const standZ = h => { if (h.stand[2] != null) return h.stand[2]; if (!scene.nav) return null; let b = null, bd = 60;
    for (const k in P) if (/^(?!clue_).*(stand|start|egg)$/.test(k)) { const d = Math.hypot(P[k].x - h.stand[0], P[k].y - h.stand[1]); if (d < bd) { bd = d; b = k === 'egg' ? null : P[k].z; } } return b; };
  for (const h of [...hotspots, npcSpot]) h.standCell = nearestWalkable(h.stand[0], h.stand[1], standZ(h));

  // ---- live street: Otto the witness, onlookers by the car, people chatting and walking past
  let seed = DAY ? 77 : 1912;
  const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
  const actors = [];
  let otto = null, grey = null;
  if (LIVE) {
    npcSpot.label = STATION ? 'Sgt. Patrick Doyle, desk sergeant' : PACKING ? 'J. Ogden Armour, meat packer' : PFISTER ? 'J. P. Morgan, banker' : DEPOT ? 'George F. Baer, railroad president' : NEWS ? 'Walt Kessler, night editor' : LOBBY ? 'Henry Baum, night clerk' : 'Otto Kessler, motorman';
    if (!LOBBY) $('o-npc').innerHTML = ezh('Talk to the motorman who saw it <small>(Otto Kessler, by the curb: look for the speech bubble)</small>');
    const spot = (x, y) => { const c = nearestWalkable(x, y); return c ? [c.x, c.y] : [x, y]; };
    const add = (kind, x, y, o) => { const a = Object.assign({ kind, x, y, dir: 6, walked: 0, path: [], t0: rnd() * 5000, speed: 0.8 + rnd() * 0.35 }, o); if (a.z == null) { const c = nearestWalkable(x, y); a.z = c ? c.z : 0; } a.fz = a.z; actors.push(a); return a; };
    const clearOf = (x, y) => [...hotspots, npcSpot].every(h => Math.hypot(x - h.stand[0], (y - h.stand[1]) * 1.6) > 120 && Math.hypot(x - h.x, (y - h.y) * 1.6) > 90) && itemClear(x, y, 90) && laneClear(x, y)
      && Math.hypot(x - det.x, (y - det.y) * 1.6) > 110 && Math.hypot(x - npc.x, (y - npc.y) * 1.6) > 200 && actors.every(a => Math.hypot(x - a.x, (y - a.y) * 1.6) > 64);
    otto = add(STATION ? 'sergeant' : PACKING ? 'armour' : PFISTER ? 'morgan' : DEPOT ? 'baer' : NEWS ? 'editor' : LOBBY ? 'clerk' : 'otto', npc.x, npc.y, { z: npc.z, dir: DEPOT ? 6 : dirOf(det.x - npc.x, det.y - npc.y) });
    // nobody stands on top of a clue: 48 screen px clear of every item's box (or the nearest walkable spot that is)
    // Pass 3: keep a clear walking lane from where you arrive to the hotel door
    const laneClear = (x, y) => { if (LOBBY || !P.door) return true; const ax = det.x, ay = det.y, bx = P.door.x, by = P.door.y + 60;
      const t = Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)));
      return Math.hypot(x - (ax + t * (bx - ax)), (y - (ay + t * (by - ay))) * 1.6) > 110; };
    const itemClear = (x, y, m = 68) => hotspots.every(h => h.actor || !(Math.abs(h.x - x) < 40 + m + h.r && h.y > y - FPS * 0.88 - m - h.r && h.y < y + 16 + m + h.r));
    const clearSpot = (x, y) => { if (itemClear(x, y)) return [x, y];
      for (let r = 40; r <= 420; r += 20) for (let k = 0; k < 16; k++) { const c = nearestWalkable(x + Math.cos(k * Math.PI / 8) * r, y + Math.sin(k * Math.PI / 8) * r * 0.5); if (c && itemClear(c.x, c.y)) return [c.x, c.y]; }
      return [x, y]; };
    if (P.town && window.BMC_TOWNS[0]) { window.BMC_TOWNS[0][1] = P.town.x; window.BMC_TOWNS[0][2] = P.town.y; }
    for (const [kind, x, y, dir, label, line] of window.BMC_TOWNS || []) towns.push({ id: 'town', label, line, actor: add(kind, ...clearSpot(...spot(x, y)), { dir, town: true }) });
    window.__clearOf = itemClear;
    const car = [P.clue_case.x + 40, P.clue_case.y - 60];
    // onlookers gathered round the motor car (night only: by day the street has moved on)
    if (PFISTER) { const h2 = hotspots.find(h => h.id === 'npc2'); h2.actor = add('taft', P.taft.x, P.taft.y, { dir: 5, z: P.taft.z }); block(P.taft.x, P.taft.y, 30, 15, P.taft.z); }
    if (NEWS) { const h2 = hotspots.find(h => h.id === 'npc2'); h2.actor = add('operator', P.operator.x, P.operator.y, { dir: 3, z: P.operator.z }); block(P.operator.x, P.operator.y, 30, 15, P.operator.z); }
    if (STATION) hotspots.find(h => h.id === 'prisoner').actor = add('schrank', P.prisoner.x, P.prisoner.y, { dir: 5, z: P.prisoner.z });   // John Schrank, in the far cell
    for (const kind of DAY || LOBBY ? [] : ['worker', 'gent', 'woman', 'police', 'gent']) {   // Pass 3: five onlookers, not nine
      for (let k = 0; k < 60; k++) {
        const an = rnd() * Math.PI * 2, r = 235 + rnd() * 240;
        const x = car[0] + Math.cos(an) * r, y = car[1] + Math.sin(an) * r * 0.55, [sx, sy] = spot(x, y);
        if (Math.hypot(sx - x, sy - y) < 40 && clearOf(sx, sy)) { add(kind, sx, sy, { dir: dirOf(car[0] - sx, car[1] - sy) }); block(sx, sy, 24, 12, actors[actors.length - 1].z); break; }
      }
    }
    // two pairs talking among themselves
    for (const [k1, k2] of LOBBY ? [] : [['woman', 'gent'], ['worker', 'worker']]) {
      for (let k = 0; k < 80; k++) {
        const [x1, y1] = spot(det.x + (rnd() - 0.5) * 1500, det.y + (rnd() - 0.5) * 700), [x2, y2] = spot(x1 + 64, y1 + 26);
        if (clearOf(x1, y1) && clearOf(x2, y2) && Math.hypot(x2 - x1 - 64, y2 - y1 - 26) < 20) {
          add(k1, x1, y1, { dir: dirOf(x2 - x1, y2 - y1), chat: 0 }); add(k2, x2, y2, { dir: dirOf(x1 - x2, y1 - y2), chat: 1 });
          for (const b of actors.slice(-2)) block(b.x, b.y, 24, 12, b.z); break;
        }
      }
    }
    // people walking past on loops between two far-apart points (one is a policeman on his beat)
    for (const kind of LOBBY ? [] : DAY ? ['gent', 'woman', 'worker', 'police', 'woman', 'worker', 'gent'] : ['worker', 'woman', 'police', 'gent']) {
      for (let k = 0; k < 40; k++) {
        const A = nearestWalkable(W * (0.12 + rnd() * 0.76), H * (0.22 + rnd() * 0.62)), B = nearestWalkable(W * (0.12 + rnd() * 0.76), H * (0.22 + rnd() * 0.62));
        if (!A || !B || Math.hypot(A.x - B.x, (A.y - B.y) * 2) < 700) continue;
        const p = astar(A, B); if (!p || p.length < 2) continue;
        const a = add(kind, A.x, A.y, { walker: true, z: A.z, a: A, b: B, toB: false, path: smooth(p), wait: 0 });
        a.path.shift(); break;
      }
    }
    crowdKit();
    // the man in the grey coat: glimpsed at the edge of every scene; caught in the newsroom after three sightings
    if (window.Intrigue && SHEETS.greycoat) {
      const catchable = NEWS && Intrigue.sightings() >= 3 && !Intrigue.caught;
      if (catchable || !Intrigue.caught) {
        let best = null, bd = -1;
        for (let k = 0; k < 200; k++) {
          const c = nearestWalkable(Math.max(0, Math.min(W - 1, det.x + (rnd() - 0.5) * 1700)), Math.max(0, Math.min(H - 1, det.y + (rnd() - 0.65) * 900))); if (!c || c.hidden) continue;   // within the first view, away from the player
          const x = c.x, y = c.y, dDet = Math.hypot(x - det.x, (y - det.y) * GROUND_Y);
          const dH = Math.min(...[...hotspots, npcSpot].map(h => Math.hypot(x - h.stand[0], (y - h.stand[1]) * GROUND_Y)), ...actors.map(a => Math.hypot(x - a.x, (y - a.y) * GROUND_Y)));
          if (!window.__clearOf(x, y) || dDet < 560 || dH < 150 || x - det.x > 860 || x - det.x < -380 || Math.abs(y - det.y) > 480) continue;   // not under the case panel at top left
          const sc = Math.min(dDet, 1300) + dH * 0.6; if (sc > bd) { bd = sc; best = [x, y]; }
        }
        if (best) {
          grey = add('greycoat', best[0], best[1], { grey: true, alpha: 1, catch: catchable, dir: dirOf(det.x - best[0], det.y - best[1]) });
          if (catchable) hotspots.push({ id: 'grey', obj: null, x: grey.x, y: grey.y - 90, r: 46, label: 'The man in the grey coat', stand: [grey.x + 50, grey.y + 30], actor: grey, standCell: nearestWalkable(grey.x + 50, grey.y + 30) });
        }
      }
    }
  }
  function updateActors(dt, now) {
    for (const a of actors) {
      if (a.walker) {
        walkAlong(a, SPEED * a.speed * dt * (a.climb > 0 ? 0.75 : 1), dt); a.climb = Math.max(0, (a.climb || 0) - dt);
        if (!a.path.length) {
          a.wait -= dt;
          if (a.wait <= 0) {
            const G = a.toB ? a.b : a.a; a.toB = !a.toB;
            const st = nearestWalkable(a.x, a.y, a.z), p = st && astar(st, G);
            if (p) { a.path = smooth(p); a.path.shift(); }
            a.wait = 1.5 + rnd() * 4;
          }
        }
      }
    }
    if (grey && !grey.gone && !document.body.classList.contains('opHide')) {   // not while the start screen or the opening is up
      const d = Math.hypot(det.x - grey.x, (det.y - grey.y) * GROUND_Y);
      if (!grey.seen && grey.x > cam.x + 40 && grey.x < cam.x + VW - 40 && grey.y > cam.y + 60 && grey.y < cam.y + VH) { grey.seen = true; setTimeout(() => Intrigue.sight(SCENE || 'street'), 1200); }
      if (grey.catch) grey.dir = dirOf(det.x - grey.x, det.y - grey.y);
      else if (grey.fading || d < 520) { grey.fading = true; grey.alpha -= dt * 1.2; if (grey.alpha <= 0) { grey.gone = true; actors.splice(actors.indexOf(grey), 1); } }
    }
    if (otto && (dlgOpen || Math.hypot(det.x - otto.x, (det.y - otto.y) * GROUND_Y) < 320)) otto.dir = dirOf(det.x - otto.x, det.y - otto.y);
    if (dlgOpen && talkTo && talkTo !== otto) talkTo.dir = dirOf(det.x - talkTo.x, det.y - talkTo.y);
  }
  function actorFrame(a, now) {
    const S = SHEETS[a.kind], M = S.meta;
    const moving = a.walker && a.path.length > 0;
    let name = moving ? 'walk' : 'idle';
    if (typing && a === (dlgOpen && talkTo || otto) && M.anims.talk) name = 'talk';
    if (a.chat !== undefined && Math.floor((now + 1500 * a.chat) / 3000) % 2 === 0) name = 'talk';
    const A = M.anims[name], fps = (M.fps && M.fps[name]) || 6;
    const col = name === 'walk' ? Math.floor(a.walked / (STRIDE / A.frames)) % A.frames : Math.floor((now + a.t0) / 1000 * fps) % A.frames;
    return [S, col, A.row + a.dir];
  }

  // ---- clock: 8 PM to 6 AM over 300 degrees
  let hours = window.Intrigue ? Intrigue.mins / 60 : 0;
  const ticks = $('ticks'), CX = 100, CY = 100;
  const ang = h => (-150 + 30 * h) * Math.PI / 180;
  ticks.innerHTML = Array.from({ length: 11 }, (_, h) => { const a = ang(h), r1 = h % 2 ? 72 : 66, r2 = 80;
    return `<line x1="${CX + Math.sin(a) * r1}" y1="${CY - Math.cos(a) * r1}" x2="${CX + Math.sin(a) * r2}" y2="${CY - Math.cos(a) * r2}" stroke="#d8c7a2" stroke-width="${h % 2 ? 2 : 3.5}" stroke-linecap="round"/>`; }).join('')
    + [[0, '8'], [4, '12'], [10, '6']].map(([h, t]) => { const a = ang(h); return `<text x="${CX + Math.sin(a) * 50}" y="${CY - Math.cos(a) * 50 + 7}" text-anchor="middle" font-family="IM Fell English, Georgia, serif" font-size="20" fill="#d8c7a2">${t}</text>`; }).join('');
  function setClock() {
    $('hand').style.transform = `rotate(${-150 + 30 * hours}deg)`;
    const h = (20 + hours) % 24, hh = h % 12 || 12;
    $('timeLabel').textContent = window.Intrigue ? Intrigue.timeStr(Intrigue.mins) : `${hh}:00 ${h >= 12 ? 'PM' : 'AM'}`;
    const a0 = ang(0), a1 = ang(Math.max(hours, 0.0001)), large = hours * 30 > 180 ? 1 : 0;
    $('night').setAttribute('d', `M${CX + Math.sin(a0) * 88} ${CY - Math.cos(a0) * 88} A88 88 0 ${large} 1 ${CX + Math.sin(a1) * 88} ${CY - Math.cos(a1) * 88}`);
  }
  setClock();

  // ---- UI
  const seen = new Set();
  let cardOpen = false, bubbleUntil = 0;
  function openBoard(h) {   // a pinned-up board: pick a clipping, read it, come back to the board
    const C2 = window.CASE.clues, read = id => (window.Score && Score.examined || []).includes(id) || seen.has(id);
    const o = document.createElement('div'); o.id = 'clipBoard';
    o.style.cssText = 'position:fixed;inset:0;z-index:70;display:flex;align-items:center;justify-content:center;background:rgba(10,7,4,.55)';
    o.innerHTML = ezh(`<div style="background:#efe2c2;border:3px solid #b5874a;border-radius:6px;padding:18px 22px;max-width:900px;font-family:Georgia,serif;color:#2a1f14;box-shadow:0 10px 40px rgba(0,0,0,.6)">
      <div style="font-family:'IM Fell English SC',Georgia,serif;font-size:28px">${h.boardTitle || 'The clippings wall'}</div><p style="margin:4px 0 12px;font-style:italic">${h.boardIntro || 'Four clippings pinned up by the night desk. Read each one.'}</p>
      <div style="display:flex;gap:14px">${h.board.map(id => `<button data-id="${id}" style="flex:1;background:#f8f0dc;color:#2a1f14;border:2px solid ${read(id) ? '#5a7a3a' : '#b8a072'};border-radius:6px;padding:8px;cursor:pointer;font:inherit;text-align:center">
        <img src="${C2[id].image || ''}" alt="" style="width:150px;height:110px;object-fit:cover;display:block;margin:0 auto 6px"><span style="font-size:14px">${C2[id].title}</span>${read(id) ? '<div style="color:#3d6a2a;font-size:14px">&#10003; read</div>' : ''}</button>`).join('')}</div>
      <div style="text-align:right;margin-top:12px"><button class="cbDone" style="font:inherit;padding:6px 16px;background:#2a1f14;color:#efe4c8;border:0;border-radius:4px;cursor:pointer">Back to the room</button></div></div>`);
    document.body.appendChild(o); cardOpen = true;
    const close = () => { o.remove(); cardOpen = false; };
    o.querySelector('.cbDone').onclick = close; o.onclick = e => { if (e.target === o) close(); };
    o.querySelectorAll('[data-id]').forEach(b => b.onclick = () => {
      const id = b.dataset.id; o.remove(); Casebook.examine(id);
      if (!seen.has(id)) { seen.add(id); advance(id); sound('chime'); }
      if (h.board.every(read) && !seen.has(h.id)) { seen.add(h.id); $(h.obj).classList.add('done'); }
      const wait = setInterval(() => { if (!document.querySelector('#examine.on')) { clearInterval(wait); if (!h.board.every(read)) openBoard(h); else cardOpen = false; } }, 250);
    });
  }
  function openCard(h) {
    if (h.info) {   // history on the wall: a plain card, no clock, no clue count
      $('cardKicker').textContent = ez(h.kicker); $('cardTitle').textContent = ez(h.title); $('cardBody').innerHTML = ezh(h.body);
      $('card').classList.add('on'); cardOpen = true; $('cardClose').focus(); seen.add(h.id); return; }
    if (h.board && window.Casebook) return openBoard(h);
    if (h.egg && window.Score) { cardOpen = true; seen.add(h.id); Score.egg.onClose = () => { cardOpen = false; }; Score.egg(h.egg); return; }
    if (LIVE && window.Casebook) {
      if (window.Intrigue && Intrigue.puzzle(h.id, () => openCard(h))) return;
      cardOpen = true; Casebook.examine(h.id);
      if (!seen.has(h.id)) { seen.add(h.id); $(h.obj).classList.add('done'); advance(h.id); sound('chime'); }
      return;
    }
    $('cardKicker').textContent = ez(h.kicker); $('cardTitle').textContent = ez(h.title); $('cardBody').innerHTML = ezh(h.body);
    $('card').classList.add('on'); cardOpen = true; $('cardClose').focus();
    if (!seen.has(h.id)) { seen.add(h.id); $(h.obj).classList.add('done'); advance(h.id); }
  }
  function advance(id) {   // the night moves on: a quarter hour for each new thing looked at or person questioned
    if (window.Intrigue) { if (Intrigue.first(id)) Intrigue.add(15); }
    else { hours = Math.min(10, hours + 1); setClock(); }
  }
  const closeCard = () => { $('card').classList.remove('on'); cardOpen = false; };
  $('cardClose').addEventListener('click', closeCard);
  addEventListener('keydown', e => { if (e.key === 'Escape') closeCard(); if (e.key === 'f' || e.key === 'F') fpsOn = !fpsOn; });
  function talk() {
    $('bubbleText').textContent = ez(NPC_LINE);
    const b = $('bubble'); placeBubble();
    b.classList.add('on'); bubbleUntil = last + 7000;
    if (!seen.has('npc')) { seen.add('npc'); $('o-npc').classList.add('done'); }
  }

  const sound = (n, ...a) => window.BMCAudio && window.BMCAudio[n](...a);
  if (window.Casebook) Casebook.init({ onClose() { cardOpen = false; }, toast: t => toast(t), present: (id, who) => presented(id) });
  if (window.Intrigue && LIVE) {
    Intrigue.init({ toast: t => toast(t), onTime() { hours = Intrigue.mins / 60; setClock(); }, jot: (id, text, tags) => { if (Casebook.jot(id, text, tags)) toast('Jotted in your notepad'); },
      examine: id => { cardOpen = true; Casebook.examine(id); } });
    if (PUZ_LINK) {   // debug link: open that puzzle at once, nothing saved, no time spent
      Intrigue.puzzle(PUZ_LINK[1], () => { cardOpen = true; Casebook.examine(PUZ_LINK[1]); }, { miss: +QS.get('pzmiss') || 0 });
    } else if (QS.get('intro')) Intrigue.coldOpen();
    else if (window.Opening && !QS.get('scene') && !QS.get('from') && !QS.get('nostart')) Opening.boot();
    else if (!LOBBY && !QS.get('from') && !Intrigue.coldDone) Intrigue.coldOpen();
  }
  { // speaker toggle: sound starts on the first click anywhere (browsers need a click first)
    const b = $('sndBtn'), show = () => { const on = !BMCAudio.muted; b.setAttribute('aria-pressed', on); $('sndWaves').style.display = on ? '' : 'none'; $('sndX').style.display = on ? 'none' : ''; };
    if (window.BMCAudio) { BMCAudio.setNight(!DAY); BMCAudio.setIndoor(LOBBY); show(); b.onclick = e => { e.stopPropagation(); BMCAudio.start(); BMCAudio.setMute(!BMCAudio.muted); show(); }; }
    addEventListener('pointerdown', () => window.BMCAudio && BMCAudio.start(), { once: true });
  }

  // ---- dialogue screen (Otto Kessler, an invented witness; the events he describes are the record of Oct 14, 1912)
  const DLG = {
    name: 'Otto Kessler', role: 'Motorman, Third Street line',
    labels: { saw: 'What did you see?', alone: 'Was anyone with the shooter?', colonel: 'What did the Colonel do?', bye: 'That will be all. Thank you.' },
    nodes: {
      start: { face: 'neutral', text: 'Evening, Detective. Otto Kessler, motorman on the Third Street line. I had my car stopped right there when it happened.' },
      saw: { face: 'point', text: 'The Colonel came out of the hotel and stood up in his auto to wave his hat. A fellow pushed up close, not six feet off, and fired. A big man jumped him, and the crowd would have torn him apart.' },
      alone: { face: 'worried', text: 'That is the queer part. I saw him by the hotel door a good while before, standing by himself. Nobody spoke to him, and he spoke to nobody. When they grabbed him, not a soul tried to help him.', clue: 'Noted: the shooter waited alone. No one came to his aid.' },
      colonel: { face: 'point', text: 'Stood right up and called out, "Don\'t hurt him. Bring him here." Looked the man in the face, he did. Then off he went to make his speech, if you can believe it.' },
      bye: { face: 'neutral', text: 'Mind the rails, Detective.', end: true },
    },
  };
  if (LOBBY) Object.assign(DLG, {   // an invented night clerk; the Colonel's supper here and the man held inside are the record
    name: 'Henry Baum', role: 'Night clerk, Hotel Gilpatrick',
    labels: { taken: 'Where did they take the man?', guest: 'Was he a guest here?', colonel: 'Why was the Colonel here tonight?', bye: 'That will be all. Thank you.' },
    nodes: {
      start: { face: 'neutral', text: 'Evening, Detective. Henry Baum, night clerk. I have had two policemen and half the newspapers in Milwaukee at this desk in the last hour.' },
      taken: { face: 'point', text: 'In through that door and straight back past the desk, toward the kitchen. They kept him back there, away from the crowd, until the police came to take him to Central Station.' },
      guest: { face: 'neutral', text: 'No, sir. He never came to this desk, and I never saw him in this lobby until they dragged him in. Look at the register yourself if you like.' },
      colonel: { face: 'neutral', text: 'He took his supper upstairs with his party before the speech. Then out the front door to his auto, and that is when it happened.' },
      bye: { face: 'neutral', text: 'Mind the step on your way out, Detective.', end: true },
    },
  });
  const DLGS = {   // the Pfister: Morgan by the fire, Taft by the lounge chairs (their being here is the game's fiction)
    morgan: { name: 'J. P. Morgan', role: 'Banker, of New York', needs: { ns: 'certificate' },
      labels: { where: 'Where were you at eight o\'clock?', tr: 'Have you any dealings with Roosevelt\'s people?', ns: 'Tell me about Northern Securities.', bye: 'Good night, Mr. Morgan.' },
      nodes: {
        start: { face: 'neutral', text: 'Sit, if you must. I don\'t speak to policemen. I speak to their employers.' },
        where: { face: 'neutral', text: 'Here. Cigars and cards. Ask the clerk.' },
        tr: { face: 'neutral', text: 'I have nothing to do with Roosevelt\'s people anymore. Nothing.' },
        ns: { face: 'point', text: 'He called it trust-busting. I called it a man in a hurry who doesn\'t understand railroads. The Supreme Court agreed with him, five to four. Five to four! Hardly a crusade.' },
        bye: { face: 'neutral', text: 'Good night. Do not trouble the President for long; he keeps early hours.', end: true },
      } },
    taft: { name: 'William Howard Taft', role: 'President of the United States',
      labels: { where: 'Where were you at eight o\'clock?', tr: 'What is Roosevelt to you now?', race: 'How is the race going?', bye: 'Thank you, Mr. President.' },
      nodes: {
        start: { face: 'worried', text: 'Detective. I\'ve just heard. Is he... is the Colonel alive?' },
        where: { face: 'neutral', text: 'At that head table, in front of three hundred people, giving a very dull toast.' },
        tr: { face: 'neutral', text: 'Roosevelt and I are still friends.' },
        race: { face: 'neutral', text: 'Between ourselves, I expect to lose. With Theodore splitting the Republicans, Wilson will likely win.' },
        bye: { face: 'neutral', text: 'Good night, Detective. Find who did this, if anyone did.', end: true },
      } },
  };
  DLGS.editor = { name: 'Walt Kessler', role: 'Night editor (invented)', needs: {},
    labels: { tonight: 'What have you heard tonight?', trusts: 'Who busted more trusts, Roosevelt or Taft?', rat: 'Why did Taft and Roosevelt fall out?', bye: 'Thanks. I\'ll let you get back to it.' },
    nodes: {
      start: { face: 'neutral', text: 'Detective? Make it fast, I have a front page to hold. Every wire in the country wants Milwaukee tonight.' },
      tonight: { face: 'neutral', text: 'Shot outside the Gilpatrick at eight, and then he went on and gave the speech anyway, ninety minutes with a bullet in him. They\'ve taken him to the hospital. That\'s our banner.' },
      trusts: { face: 'point', text: 'Here\'s the joke of it. Roosevelt is the trust-buster, but Taft brought more suits: about ninety in four years to Roosevelt\'s forty-odd in seven. It\'s in my reporter\'s notes. Taft even sued U.S. Steel last year, and that one made Roosevelt furious.' },
      rat: { face: 'neutral', text: 'Pinchot, first. Taft fired Roosevelt\'s friend Gifford Pinchot in 1910 over the forests. Then the Steel suit. By the spring Taft was saying even a rat in a corner will fight. Read the wall; it\'s all pinned up there.' },
      bye: { face: 'neutral', text: 'Bring me something I can print, Detective.', end: true },
    } };
  DLGS.operator = { name: 'Nora Brennan', role: 'Telegraph operator (invented)', needs: {},
    labels: { wires: 'What has come over the wire tonight?', perkins: 'Anything about money for the Bull Moose?', bye: 'Thank you, Miss Brennan.' },
    nodes: {
      start: { face: 'neutral', text: 'One moment... there. Sorry, Detective, the sounder hasn\'t stopped since eight.' },
      wires: { face: 'neutral', text: 'Bulletins from the hospital, mostly. Chicago and New York want everything. And the usual traffic for the campaigns: who is coming, who is paying.' },
      perkins: { face: 'point', text: 'Funny you ask. One came through earlier for the Progressive headquarters, about Mr. Perkins and another ten thousand dollars. I copied it out. It\'s on my desk.' },
      bye: { face: 'neutral', text: 'If anything comes in about the Colonel, I\'ll send a boy.', end: true },
    } };
  // "What's your quarrel with Roosevelt?": open from the start for each suspect. What TR did is the record;
  // the wording is the character's own (invented), except the short quotes marked real on the policy cards.
  const QUARREL = {
    morgan: { q2: 'Didn\'t he let you buy a steel company in 1907?',
      a1: { face: 'point', text: 'In 1902 his Justice Department sued my railroad company, Northern Securities. I went to the White House and told him: send your man to my man, and they can fix it up. He would not. He took me to court like a common crook, and in 1904 the Court broke my company apart.' },
      a2: { face: 'neutral', text: 'He did. In the Panic of 1907 I stopped the run on the banks, and he let U.S. Steel buy a Tennessee coal company to help. Now Taft\'s men sue me over that very deal. He says there are good trusts and bad trusts. He called me a bad trust. I saved this country\'s banks in 1907, and he knew it.' } },
    baer: { q2: 'How did the strike end?',
      a1: { face: 'point', text: 'In 1902, a hundred forty-seven thousand coal miners walked off the job. I would not bargain with their union. Then Roosevelt called us to the White House and sat me at the same table as the miners\' man, John Mitchell. No president had ever made an owner do that. He humiliated me.' },
      a2: { face: 'neutral', text: 'Winter was coming, and he said he would send the army to run my mines himself. So we took his commission: a ten percent raise and a nine-hour day. He called it a Square Deal. Then in 1906 he let the government set my railroad\'s rates, too.' } },
    armour: { q2: 'Was The Jungle true?',
      a1: { face: 'neutral', text: 'Quarrel? None, now. But you asked what he did. He sued the big packers for fixing prices, and in 1905 the Supreme Court sided with him. Then he sent inspectors into Chicago. Government men in my plant, stamping my meat. He called it protecting the public. I call it his reporters\' war on business.' },
      a2: { face: 'worried', text: 'His own inspectors said much of it was. Our sales overseas fell through the floor. So Congress passed the Meat Inspection Act, and every carcass gets a "U.S. Inspected" stamp. Mr. Sinclair wanted to help my workers. The public only cared about their sausage.' } },
    taft: { q2: 'Why did he leave the Republican Party?',
      a1: { face: 'neutral', text: 'Quarrel is a strong word, Detective. Theodore picked me to follow him in 1908. Then he decided I had done it all wrong: the tariff, the forests, firing his friend Pinchot, suing U.S. Steel. I busted more trusts than he did. He just made more noise doing it.' },
      a2: { face: 'worried', text: 'He won most of the primaries this spring, but my people ran the convention, and they chose me. So he walked out and made his own Bull Moose Party. I said then that even a rat in a corner will fight. I am not proud of it. But I meant it.' } },
  };
  const addQuarrel = (d, who) => { const q = QUARREL[who];
    d.labels = { quarrel: 'What\'s your quarrel with Roosevelt?', quarrel2: q.q2, ...d.labels };
    d.nodes.quarrel = q.a1; d.nodes.quarrel2 = Object.assign({ policy: true }, q.a2);
    d.after = { quarrel2: 'quarrel' }; return d; };
  addQuarrel(DLGS.morgan, 'morgan'); addQuarrel(DLGS.taft, 'taft');
  if (NEWS) Object.assign(DLG, DLGS.editor);
  if (PFISTER) Object.assign(DLG, DLGS.morgan);
  if (DEPOT) Object.assign(DLG, {   // George F. Baer (SCRIPTS.md draft 2); his being in Milwaukee is the game's fiction
    name: 'George F. Baer', role: 'President, Reading Railroad', needs: { strike: 'coal_handbill', divine: 'baer_letter' },
    labels: { where: 'Where were you at eight o\'clock?', strike: 'You lost the 1902 coal strike to Roosevelt.', divine: 'You wrote that God gave owners control, not unions.', bye: 'Good night, Mr. Baer.' },
    nodes: {
      start: { face: 'neutral', text: 'Detective. I\'m a busy man. Make it quick.' },
      where: { face: 'neutral', text: 'Right here, in my car, reading. I never left my rail car tonight.' },
      strike: { face: 'point', text: 'Lost? He threatened to send soldiers to run my mines. A President taking sides with strikers! The miners got their raise. I got a lecture.' },
      divine: { face: 'neutral', text: 'I wrote what I believe. Property belongs in the hands of those fit to manage it. Roosevelt calls that unfair. I call it order.' },
      bye: { face: 'neutral', text: 'Close the door behind you. The night air is bad for papers.', end: true },
    },
  });
  if (PACKING) Object.assign(DLG, {   // J. Ogden Armour; the plant is unnamed (Armour & Co. was in Chicago)
    name: 'J. Ogden Armour', role: 'Meat packer, of Chicago',
    labels: { why: 'Why are you here tonight?', tr: 'What do you think of Colonel Roosevelt?', jungle: 'Do you remember The Jungle?', bye: 'That will be all, Mr. Armour.' },
    nodes: {
      start: { face: 'neutral', text: 'Armour. Of Chicago. I am in Milwaukee on business, Detective, and I like to see a night shift for myself. A shocking thing, this business with the Colonel.' },
      why: { face: 'neutral', text: 'We buy and sell all over the West. When I am in a town I look at how the other houses run. That is all there is to it.' },
      tr: { face: 'neutral', text: 'I have nothing against the Colonel. Politics is no concern of a packer\'s. We sell meat to Bull Moose men and Democrats alike.' },
      jungle: { face: 'worried', text: 'A novel, Detective. Mr. Sinclair wrote it to make Socialists, and instead people lost their appetites. Congress passed a law. We live with the inspectors now.' },
      bye: { face: 'neutral', text: 'Mind the floor on your way out. It is wet at every hour of the night.', end: true },
    },
  });
  if (STATION) Object.assign(DLG, {   // an invented desk sergeant; what he describes (the revolver, the notes, the ghost) is the record
    name: 'Sgt. Patrick Doyle', role: 'Desk sergeant, Central Station',
    labels: { gun: 'What was he carrying?', said: 'Has he said why he did it?', see: 'Can I talk to him?', bye: 'That will be all, Sergeant.' },
    nodes: {
      start: { face: 'neutral', text: 'You\'re the private detective the Star hired? Doyle, desk sergeant. You\'re not police, so you look and you don\'t touch. We have him in the back. Booked him myself, not an hour ago.' },
      gun: { face: 'point', text: 'A .38 Colt revolver, one shot fired. And his pockets full of papers, all in his own hand. Notes about a third term, and worse. It is all in the book.' },
      said: { face: 'worried', text: 'He says the ghost of President McKinley came to him in a dream and told him to avenge his death. Says no man should have a third term. Calm as you like when he says it.' },
      see: { face: 'neutral', text: 'Not yet. The chief wants him first. Look through the bars if you like, but he will not talk to you tonight.' },
      bye: { face: 'neutral', text: 'Shut the door behind you. The wind comes straight down Broadway.', end: true },
    },
  });
  if (DEPOT) addQuarrel(DLG, 'baer');
  if (PACKING) addQuarrel(DLG, 'armour');
  const heardIds = new Set();   // which lines (speaker.node) the detective has heard this visit
  // optional world topics (no game time): context for the 1912 election, Milwaukee and the trades. The speakers are invented; the facts are the record.
  const addTopics = (d, topics) => { const bye = d.labels.bye; delete d.labels.bye;
    for (const [k, label, node] of topics) { d.labels[k] = label; d.nodes[k] = node; } d.labels.bye = bye; return d; };
  const TOPICS = {
    clerk: [
      ['vote', 'Who will win in November?', { face: 'point', text: 'Four men are running, Detective, and that is a first. Taft for the Republicans, Wilson for the Democrats, the Colonel for his new Progressives, and Eugene Debs for the Socialists. The bets in this lobby say Wilson, because Taft and the Colonel are splitting the Republican vote.' }],
      ['seidel', 'Is it true Milwaukee had a Socialist mayor?', { face: 'neutral', text: 'Emil Seidel, elected in 1910, the first Socialist mayor of a big American city. People called them sewer Socialists: clean water, public parks, honest books at City Hall. The old parties joined forces and beat him this April. Plenty here still vote for Debs.' }],
      ['moose', 'Why do they call it the Bull Moose party?', { face: 'neutral', text: 'The Colonel lost the Republican nomination to Taft in June, walked out, and started his own Progressive Party in August. When reporters asked how he felt, he said as strong as a bull moose. The name stuck, and now his people wear little moose pins on their lapels.' }],
    ],
    sergeant: [
      ['third', 'Why does a third term scare him so?', { face: 'neutral', text: 'George Washington served two terms and went home, and every president since has done the same. The Colonel served most of McKinley\'s term and one of his own, and now he wants another. Schrank\'s notes call that a danger to the republic. Plenty of sane men worry about it too. They just vote.' }],
      ['crowd', 'How did anyone stop him in that crowd?', { face: 'point', text: 'Elbert Martin, one of the Colonel\'s stenographers, a big fellow. He jumped Schrank and got the gun arm before he could fire again. The crowd wanted to hang him on the spot. The Colonel himself told them to stop, and my lads walked him here in one piece.' }],
      ['mckinley', 'What happened to President McKinley?', { face: 'worried', text: 'Shot in Buffalo, September 1901, at the Pan-American Exposition. An anarchist named Leon Czolgosz hid a revolver under a handkerchief and fired twice while the President shook his hand. McKinley died eight days later, and Roosevelt, the youngest president we ever had, took the oath. That is the ghost Schrank says came to him.' }],
    ],
    editor: [
      ['four', 'Who is running for president?', { face: 'neutral', text: 'Four of them. Wilson, a Democrat and a professor, calls his plan the New Freedom: break up the trusts. Roosevelt calls his the New Nationalism: keep big business, but let a strong government watch it. Taft is the Republican. And Debs, the Socialist, says the workers should own the railroads and mines outright.' }],
      ['muck', 'What is a muckraker?', { face: 'point', text: 'A reporter who digs up dirt on the powerful. Ida Tarbell on Standard Oil, Lincoln Steffens on crooked cities, Sinclair in the stockyards. Roosevelt named us that in 1906, and he didn\'t mean it kindly. But half his laws came out of our stories.' }],
      ['yellow', 'What is yellow journalism?', { face: 'point', text: 'Screaming headlines over thin facts, printed before anyone checks. Hearst and Pulitzer made a fortune at it in New York in the nineties; their papers all but shouted us into the war with Spain over the Maine. It sells papers, Detective. It also ruins men who did nothing. Dunne\'s rag across the street would sell its mother for a banner.' }],
    ],
    operator: [
      ['office', 'What does a telegraph office actually do?', { face: 'neutral', text: 'Every message comes down the wire as dots and dashes, and I write it out by hand. Papers pay by the word, so stories come clipped short. Bulletins from the hospital reach New York in minutes. Thirty years ago this would have taken days by mail.' }],
      ['suffrage', 'Will you vote in November?', { face: 'worried', text: 'Not for president. Wisconsin men will vote this fall on whether to let women vote at all. The Colonel\'s Progressives back women\'s suffrage; it\'s in their platform. Most of the men I know say no. So I will spend election night here, sending their results.' }],
      ['platform', 'What do the Progressives actually want?', { face: 'neutral', text: 'I copied their whole platform when it came over in August. Voters choosing senators directly instead of the legislatures. Primaries for president. An eight-hour day, no children in the mills and mines, a minimum wage for working women, insurance for the sick and the old. And votes for women. Half the men in this office think it is a revolution.' }],
    ],
  };
  addTopics(DLGS.editor, TOPICS.editor); addTopics(DLGS.operator, TOPICS.operator);
  if (STATION) addTopics(DLG, TOPICS.sergeant);
  else if (LOBBY && !PFISTER && !NEWS && !DEPOT && !PACKING) addTopics(DLG, TOPICS.clerk);
  let dlgOpen = false, typing = null, typeDone = null, dlgEnd = false;
  const dlgSeen = new Set();
  let talkTo = null;
  function openDialog(who) {
    talkTo = otto;
    { const w = PFISTER ? (who === 'taft' ? 'taft' : 'morgan') : NEWS && who === 'operator' ? 'operator' : SPEAKER; if (w && !MET.has(w)) { MET.add(w); localStorage.setItem('bmcMet1', JSON.stringify([...MET])); } }
    if (PFISTER) {   // two people to talk to here
      SPEAKER = who === 'taft' ? 'taft' : 'morgan'; Object.assign(DLG, DLGS[SPEAKER]);
      if (who === 'taft') { talkTo = hotspots.find(h => h.id === 'npc2').actor; $('o-taft').classList.add('done'); }
    }
    if (NEWS) {   // the night editor and the telegraph operator
      SPEAKER = who === 'operator' ? 'operator' : 'editor'; Object.assign(DLG, DLGS[SPEAKER]);
      if (who === 'operator') { talkTo = hotspots.find(h => h.id === 'npc2').actor; $('o-op').classList.add('done'); }
    }
    if (window.Intrigue && Intrigue.thrownUntil(SPEAKER)) { toast(`${DLG.name} won't see you again until ${Intrigue.timeStr(Intrigue.thrownUntil(SPEAKER))}.`); return; }
    dlgOpen = true; det.path = []; det.goal = null; det.dir = dirOf(talkTo.x - det.x, talkTo.y - det.y);
    if (LOBBY && !STATION) $('dlgPortrait').style.height = 'calc(var(--u)*720)';   // the clerk's portrait is a bust, not a full figure
    $('dlgName').textContent = ez(DLG.name); $('dlgRole').textContent = ez(DLG.role) + ez(patience()); $('dlgPortrait').alt = DLG.name;
    $('dlg').classList.add('on'); document.body.classList.add('talking'); $('hint').style.opacity = 0;
    if (!seen.has('npc')) { seen.add('npc'); }
    advance('talk_' + SPEAKER);
    if (window.Interview && Interview.isSuspect(SPEAKER)) Interview.attach(SPEAKER, { dlg: () => DLG, node: (id, n) => { DLG.nodes[id] = n; }, say, toast, name: () => DLG.name });
    say('start');
  }
  function closeDialog() { if (window.Interview && Interview.active) Interview.detach(); $('dlg').classList.remove('on'); document.body.classList.remove('talking'); dlgOpen = false; clearInterval(typing); typing = null; }
  const patience = () => window.Interview && Interview.active ? '' : window.Intrigue && Intrigue.SUSPECTS.includes(SPEAKER) ? '   \u2022 patience ' + '\u25CF'.repeat(3 - Intrigue.marks(SPEAKER)) + '\u25CB'.repeat(Intrigue.marks(SPEAKER)) : '';
  function presented(itemId) {   // the player shows someone a thing from the bag: a caught lie, or he loses patience
    const hit = (CASE.lieBreakers[SPEAKER] || {})[itemId];
    let text = hit || CASE.noLie[SPEAKER] || CASE.noLie.otto, out = false;
    if (!hit && window.Intrigue) { const w = Intrigue.wrong(SPEAKER); if (w) { text = w.text; out = w.out; } }
    if (hit && window.Intrigue) Intrigue.lie(SPEAKER);
    DLG.nodes._present = { face: hit || out ? 'worried' : 'neutral', text, end: out };
    $('dlgRole').textContent = ez(DLG.role) + ez(out ? '   \u2022 thrown out' : patience());
    say('_present');
    if (hit) { Casebook.stamp(); toast('Contradiction! He kept something back.'); }
    if (window.Interview && Interview.active) Interview.onPresent(itemId, !!hit);
    if (out) toast(`Thrown out! ${DLG.name} won't see you for an hour.`);
  }
  function say(id) {
    const n = DLG.nodes[id];
    $('dlgPortrait').src = PORTRAITS + SPEAKER + '_' + n.face + '.png';
    const el = $('dlgText'), ch = $('dlgChoices'); ch.innerHTML = ''; $('dlgMore').classList.remove('on'); dlgEnd = !!n.end;
    let i = 0; el.textContent = ''; clearInterval(typing);
    typeDone = () => { clearInterval(typing); typing = null; el.textContent = ez(n.text);
      if (window.Casebook) Casebook.heard(SPEAKER + '.' + id);
      heardIds.add(SPEAKER + '.' + id);
      if (n.policy && window.Casebook) Casebook.policy(SPEAKER);
      if (n.clue && !$('o-npc').classList.contains('done')) { $('o-npc').classList.add('done'); toast(n.clue); }
      if (n.end) { $('dlgMore').textContent = ez('click to leave'); $('dlgMore').classList.add('on'); return; }
      const own = typeof n.choices === 'function' ? n.choices() : n.choices;   // a node can bring its own choices (interviews)
      if (own) {
        own.forEach(([label, fn], j) => { const li = document.createElement('li'), b = document.createElement('button');
          b.innerHTML = `<b>${j + 1}</b><span></span>`; b.lastChild.textContent = ez(label);
          b.onclick = e => { e.stopPropagation(); det.act = { name: 'talk', t: last, until: last + 1400 }; fn(); }; li.appendChild(b); ch.appendChild(li); });
        if (n.onShown) n.onShown();
        ch.querySelector('button').focus({ preventScroll: true }); return;
      }
      if (n.onShown) n.onShown();
      Object.entries(DLG.labels).filter(([k]) => !(DLG.needs && DLG.needs[k]) || seen.has(DLG.needs[k]) || (window.Casebook && Casebook.has(DLG.needs[k])))
        .filter(([k]) => !(DLG.after && DLG.after[k]) || heardIds.has(SPEAKER + '.' + DLG.after[k])).forEach(([k, label], j) => {
        const li = document.createElement('li'), b = document.createElement('button');
        b.innerHTML = `<b>${j + 1}</b><span></span>`; b.lastChild.textContent = ez(label); if (dlgSeen.has(k)) b.classList.add('seen');
        b.onclick = e => { e.stopPropagation(); dlgSeen.add(k); det.act = { name: 'talk', t: last, until: last + 1400 }; say(k); };
        li.appendChild(b); ch.appendChild(li);
      });
      if (window.Casebook && Casebook.bag.length) {
        const li = document.createElement('li'), b = document.createElement('button'), j = ch.children.length;
        b.innerHTML = `<b>${j + 1}</b><span>${ez(`Show ${SPEAKER === 'operator' ? 'her' : 'him'} something from your bag\u2026`)}</span>`;
        b.onclick = e => { e.stopPropagation(); Casebook.openBag(DLG.name); };
        li.appendChild(b); ch.insertBefore(li, ch.lastChild);
        [...ch.querySelectorAll('b')].forEach((x, k) => x.textContent = k + 1);
      }
      ch.querySelector('button').focus({ preventScroll: true });
    };
    typing = setInterval(() => { i += 2; el.textContent = ez(n.text).slice(0, i); if (i % 6 === 0) sound('tick'); if (i >= ez(n.text).length) typeDone(); }, window.Opening ? Opening.typeMs : 26);
  }
  $('dlg').addEventListener('click', () => { if (typing) typeDone(); else if (dlgEnd) closeDialog(); });
  addEventListener('keydown', e => {
    if (!dlgOpen) return;
    if (e.key === 'Escape') closeDialog();
    const b = $('dlgChoices').querySelectorAll('button')[+e.key - 1]; if (b) b.click();
    if ((e.key === ' ' || e.key === 'Enter') && typing) { e.preventDefault(); typeDone(); }
  });
  let toastT = 0;
  function toast(t) { const el = $('toast'); el.textContent = ez(t); el.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('on'), 4200); }

  const placeBubble = () => { const b = $('bubble'); b.style.left = ((npc.x - cam.x) / VW * 100) + '%'; b.style.top = ((npc.y - 165 - cam.y) / VH * 100) + '%'; };
  // screen -> world: the follow camera's offset is added back
  // screen -> world: the canvas may be CSS-scaled; the world is drawn at the camera's whole-pixel position
  const toCanvas = e => { const r = fgc.getBoundingClientRect(); return [(e.clientX - r.left) * VW / r.width + (cam.drawnX ?? cam.x), (e.clientY - r.top) * VH / r.height + (cam.drawnY ?? cam.y)]; };
  // people are clicked on their whole figure (head to feet, plus padding), and before anything else
  if (otto) npcSpot.actor = otto;
  const bodyHit = (a, x, y, pad = 24) => Math.abs(x - a.x) < 40 + pad && y > a.y - FPS * 0.88 - pad && y < a.y + 16 + pad;
  // an item's own box: a click squarely on it picks the item, even with a person close by
  const onMark = (h, x, y) => !h.actor && !h.egg && !EXITS.has(h.id) && !seen.has(h.id) && Math.hypot(x - h.x, y - (h.y - h.r - 40)) < 34;   // the magnifier sign floating above a clue counts as the clue
  const itemIn = (h, x, y) => !h.actor && (Math.hypot(x - h.x, (y - h.y) * 1.3) < h.r + 14 || onMark(h, x, y));
  const hit = (x, y) => {
    let best = null, bd = 1e9;
    for (const h of hotspots) if (itemIn(h, x, y)) { const d = Math.min(Math.hypot(x - h.x, (y - h.y) * 1.3), onMark(h, x, y) ? Math.hypot(x - h.x, y - (h.y - h.r - 40)) : 1e9); if (d < bd) { best = h; bd = d; } }
    if (best) return best;
    for (const h of towns) if (bodyHit(h.actor, x, y)) { const d = Math.abs(x - h.actor.x) + Math.abs(y - (h.actor.y - FPS * 0.45)) * 0.5; if (d < bd) { best = h; bd = d; } }
    for (const h of [npcSpot, ...hotspots]) if (h.actor && bodyHit(h.actor, x, y)) { const d = Math.abs(x - h.actor.x) + Math.abs(y - (h.actor.y - FPS * 0.45)) * 0.5; if (d < bd) { best = h; bd = d; } }
    if (best) return best;
    bd = 1e9;
    for (const h of otto ? hotspots : [...hotspots, npcSpot]) { const d = Math.hypot(x - h.x, (y - h.y) * 1.3); if (d < h.r + 34 && d < bd) { best = h; bd = d; } }
    return best;
  };
  const TALK_R = 340;   // talk across a desk or through bars: no need to stand nose to nose
  const inReach = h => { const a = h.actor || h; if (h.actor && !level(a)) return false; return Math.hypot(det.x - a.x, (det.y - a.y) * GROUND_Y) < (h.actor ? TALK_R : 120); };
  // a path to the spot by the target, or failing that to the nearest reachable cell near it
  function pathTo(h) {
    const s0 = nearestWalkable(det.x, det.y, det.z); if (!s0) return null;
    const tries = [h.standCell];
    const ax = (h.actor || h).x, ay = (h.actor || h).y;
    for (let r = 40; r <= 240; r += 40) for (let k = 0; k < 12; k++) { const an = k * Math.PI / 6, c = nearestWalkable(ax + Math.cos(an) * r, ay + Math.sin(an) * r * 0.5, h.actor ? h.actor.z : h.standCell ? h.standCell.z : null); if (c && tries.length < 24) tries.push(c); }
    for (const g of tries) { if (!g) continue; const p = smooth(astar(s0, g)); if (p) { p.shift(); return p; } }
    return null;
  }
  const SPEECH_CURSOR = `url("data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><path d="M4 4h24v16H14l-6 6v-6H4z" fill="#f3e7c9" stroke="#2a1f14" stroke-width="2.5"/><circle cx="11" cy="12" r="2" fill="#2a1f14"/><circle cx="16" cy="12" r="2" fill="#2a1f14"/><circle cx="21" cy="12" r="2" fill="#2a1f14"/></svg>')}") 6 28, pointer`;
  const LOOK_CURSOR = `url("data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><circle cx="13" cy="13" r="9" fill="rgba(243,231,201,.35)" stroke="#2a1f14" stroke-width="5"/><circle cx="13" cy="13" r="9" fill="none" stroke="#e8c47a" stroke-width="2.5"/><path d="M20 20 L29 29" stroke="#2a1f14" stroke-width="7" stroke-linecap="round"/><path d="M20 20 L29 29" stroke="#8a5a2a" stroke-width="3.5" stroke-linecap="round"/></svg>')}") 13 13, pointer`;
  const EXIT_CURSOR = `url("data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><path d="M4 12 H18 V5 L30 16 L18 27 V20 H4 Z" fill="#f3e7c9" stroke="#2a1f14" stroke-width="2.5" stroke-linejoin="round"/></svg>')}") 16 16, pointer`;
  let marker = null, hover = null, spotUntil = 0;
  const MET = new Set(JSON.parse(localStorage.getItem('bmcMet1') || '[]'));   // suspects you have interviewed: their lie-breaking evidence glows a deeper gold
  const isKey = id => Object.entries(CASE.lieBreakers || {}).some(([who, m]) => MET.has(who) && m[id]);
  addEventListener('keydown', e => { if (e.key === 'Tab' && !dlgOpen && !(window.Casebook && Casebook.anyOpen())) { e.preventDefault(); if (!window.Opening || Opening.hints) spotUntil = last + 2000; } });
  if ($('spotBtn')) $('spotBtn').addEventListener('click', () => { spotUntil = last + 2000; });
  fgc.style.touchAction = 'none';
  onFg('pointermove', e => { const [x, y] = toCanvas(e); hover = hit(x, y); fgc.title = hover ? ez(hover.label) : '';
    fgc.style.cursor = hover ? (hover.actor || hover.id === 'npc' ? SPEECH_CURSOR : EXITS.has(hover.id) ? EXIT_CURSOR : LOOK_CURSOR) : ''; });
  onFg('pointerleave', () => { hover = null; fgc.style.cursor = ''; });
  function goTo(h) {   // walk to a hotspot or person; act on arrival (or at once, if already in reach or unreachable)
    if (h.actor && inReach(h)) { det.path = []; det.goal = null; arrive(h); return; }
    const path = pathTo(h);
    if (!path) { if (h.actor) { det.path = []; det.goal = null; arrive(h); } return; }
    det.path = path; det.goal = h;
    const end = path.length ? path[path.length - 1] : [det.x, det.y];
    marker = { x: end[0], y: end[1], t: last }; cam.lead = [end[0], end[1]];
    if (!path.length) { det.goal = null; arrive(h); }
  }
  let lastDown = 0;
  onFg('pointerdown', e => {
    if (window.Casebook && Casebook.anyOpen()) return;
    const dbl = e.timeStamp - lastDown < 350; lastDown = e.timeStamp;
    if (dbl && det.path.length) { det.run = true; return; }   // double-click: run there
    det.run = false;
    if (cardOpen) { closeCard(); return; }
    if (dlgOpen) return;
    e.preventDefault();
    $('hint').style.opacity = 0;
    const [x, y] = toCanvas(e);
    const h = hit(x, y);
    hover = h;
    det.goal = null;                       // a new click always cancels whatever was pending
    if (h && h.id === 'town') {   // a passer-by: a line of talk, no walking and no time spent
      const a = h.actor; det.dir = dirOf(a.x - det.x, a.y - det.y); const L = Array.isArray(h.line) ? h.line : [h.line]; h.n = (h.n || 0); a.say = { text: ez(L[h.n % L.length]), until: last + 5200 }; h.n++; a.dir = (det.x > a.x) ? 0 : 1; return;
    }
    if (h) return goTo(h);
    const goal = nearestWalkable(x, y);
    if (!goal) return;
    const startC = nearestWalkable(det.x, det.y, det.z);
    const path = smooth(astar(startC, goal));
    if (!path) return;
    path.shift();
    det.path = path;
    const end = path.length ? path[path.length - 1] : [det.x, det.y];
    marker = { x: end[0], y: end[1], t: last }; cam.lead = [end[0], end[1]];
  });
  // E or Space: talk to the person in reach (or look at the nearest thing in reach)
  addEventListener('keydown', e => {
    if (dlgOpen || cardOpen || (window.Casebook && Casebook.anyOpen()) || (window.Intrigue && Intrigue.anyOpen())) return;
    if (e.key !== 'e' && e.key !== 'E' && e.key !== ' ') return;
    const near = [npcSpot, ...hotspots].filter(h => (h.actor || h.id !== 'npc') && inReach(h))
      .sort((a, b) => (!!b.actor - !!a.actor) || Math.hypot(det.x - (a.actor || a).x, det.y - (a.actor || a).y) - Math.hypot(det.x - (b.actor || b).x, det.y - (b.actor || b).y));
    if (near.length) { e.preventDefault(); det.path = []; det.goal = null; arrive(near[0]); }
  });
  // suspects get a one-time introduction (boss.js) before their first interview
  const bossFor = h => h.id === 'npc2' ? (PFISTER ? 'taft' : null) : h.id === 'npc' ? (PFISTER ? 'morgan' : DEPOT ? 'baer' : PACKING ? 'armour' : null) : null;
  function bossThen(h) {
    const a = h.actor || otto, who = bossFor(h);
    det.path = []; det.goal = null; if (a) det.dir = dirOf(a.x - det.x, a.y - det.y);
    const fx = a ? (a.x - (cam.drawnX ?? cam.x)) / VW : 0.5, fy = a ? (a.y - FPS * 0.5 - (cam.drawnY ?? cam.y)) / VH : 0.5;
    BossIntro.play(who, [fx, fy], () => arrive(h));
  }
  let bossHold = 0;   // a clue the player just reached gets to open (and be read) before a suspect cuts in
  function bossNear() {   // walking within talking range of a suspect also starts his introduction
    if (last < bossHold) return;
    if (!LIVE || !window.BossIntro || BossIntro.busy || dlgOpen || cardOpen) return;
    if (det.goal && !det.goal.actor && det.goal.id !== 'npc' && det.goal.id !== 'npc2') return;   // let a clue the player clicked open first
    if ((window.Casebook && Casebook.anyOpen()) || (window.Intrigue && Intrigue.anyOpen()) || document.getElementById('clipBoard')) return;
    for (const h of [npcSpot, ...hotspots]) { const who = bossFor(h), a = h.actor || (h.id === 'npc' ? otto : null);
      if (who && a && !BossIntro.has(who) && level(a) && Math.hypot(det.x - a.x, (det.y - a.y) * GROUND_Y) < TALK_R * 0.8) { bossThen(h); return; } }
  }
  function arrive(h) {
    if (!h.actor && h.id !== 'npc' && h.id !== 'npc2') bossHold = last + 2500;
    const tx = h.actor ? h.actor.x : h.x, ty = h.actor ? h.actor.y : h.y + (h.id === 'npc' ? 90 : 0); det.dir = dirOf(tx - det.x, ty - det.y);
    if (h.id === 'door') return goScene('lobby', 'street');
    if (h.id === 'exit') return goScene(null, STATION ? 'station' : PACKING ? 'packing' : PFISTER ? 'pfister' : DEPOT ? 'depot' : NEWS ? 'news' : 'lobby');
    if (h.id === 'kitchen') return goScene('station', 'lobby');
    if (h.id === 'grey') return Intrigue.catchGrey();
    if ((h.id === 'npc2' || h.id === 'npc') && LIVE && bossFor(h) && window.BossIntro && !BossIntro.has(bossFor(h))) return bossThen(h);
    if (h.id === 'npc2' && LIVE) openDialog(NEWS ? 'operator' : 'taft');
    else if (h.id === 'npc' && LIVE) openDialog();
    else if (h.id === 'npc') { det.act = { name: 'talk', t: last, until: last + 3200 }; talk(); }
    else if (ANIMS) { det.act = { name: 'examine', t: last, until: last + 1100 }; setTimeout(() => { if (!det.path.length) openCard(h); }, 1000); }
    else openCard(h);
  }

  // ---- loop
  let last = performance.now(), fpsOn = true, frames = 0, fpsT = last, fpsVal = 0;
  let workSum = 0, workN = 0;
  const panelBox = {};
  // Low graphics: no fog sheets, fewer intro particles. Turns itself on if the frame rate stays under 25 for 8 seconds
  // while the tab is in view; the HUD button (or G) turns it on and off by hand, and a hand choice sticks.
  let lowSlow = 0;
  const lowBtn = document.createElement('button'); lowBtn.id = 'lowBtn'; lowBtn.className = 'hud';
  lowBtn.style.cssText = 'position:absolute;right:calc(var(--u)*28);bottom:calc(var(--u)*92);z-index:30;font:calc(var(--u)*15) "IM Fell English SC",Georgia,serif;padding:calc(var(--u)*4) calc(var(--u)*10);background:rgba(20,14,8,.7);color:#e9dcc0;border:1px solid #8a5f22;border-radius:calc(var(--u)*4);cursor:pointer';
  const lowSet = (on, why) => { window.BMC_LOW = on; lowBtn.textContent = 'Low graphics: ' + (on ? 'on' : 'off'); lowBtn.setAttribute('aria-pressed', on); if (why) { localStorage.setItem('bmcLow', on ? '1' : '0'); } };
  lowSet(localStorage.getItem('bmcLow') === '1');
  lowBtn.addEventListener('pointerdown', e => e.stopPropagation()); lowBtn.onclick = e => { e.stopPropagation(); lowSet(!window.BMC_LOW, 'hand'); };
  ($('stage') || document.body).appendChild(lowBtn);
  addEventListener('keydown', e => { if ((e.key === 'g' || e.key === 'G') && !e.ctrlKey && document.activeElement.tagName !== 'INPUT' && !document.querySelector('#dlg.on')) lowSet(!window.BMC_LOW, 'hand'); });
  function lowWatch(fps) {
    if (window.BMC_LOW || localStorage.getItem('bmcLow') !== null || document.hidden) { lowSlow = 0; return; }
    lowSlow = fps > 2 && fps < 25 ? lowSlow + 1 : 0;   // under 2 fps means a background tab, not a slow machine
    if (lowSlow >= 8) { lowSet(true); toast('The game was running slowly, so Low graphics is on. Press G to turn it off.'); }
  }
  // autumn leaves and a few paper scraps blown along the street (world space, wind from the west)
  const LEAVES = Array.from({ length: 34 }, (_, k) => ({ x: Math.random() * W, y: Math.random() * H, z: Math.random(), a: Math.random() * 6, s: 0.6 + Math.random() * 0.8, k, paper: k % 7 === 0 }));
  const LCOL = ['#8a3b1c', '#b5651d', '#c9902c', '#6e4a22', '#9c2f1a'];
  function drawLeaves(dt, now) {
    const gust = 0.6 + 0.4 * Math.sin(now / 2300) + 0.3 * Math.sin(now / 900);
    for (const L of LEAVES) {
      L.x += (40 + 70 * gust) * L.s * dt; L.y += (8 + 10 * Math.sin(now / 700 + L.k)) * dt;
      L.a += (1.5 + gust * 3) * dt * (L.k % 2 ? 1 : -1);
      if (L.x > cam.drawnX + VW + 40) { L.x = cam.drawnX - 40 - Math.random() * 300; L.y = cam.drawnY + Math.random() * VH; }
      if (L.x < cam.drawnX - 400) L.x = cam.drawnX - 40;
      if (L.y < cam.drawnY - 40 || L.y > cam.drawnY + VH + 40) L.y = cam.drawnY + Math.random() * VH;
      const hop = Math.abs(Math.sin(now / 260 + L.k)) * 8 * gust;
      fg.save(); fg.translate(L.x, L.y - hop); fg.rotate(L.a); fg.scale(1, 0.55 + 0.45 * Math.sin(L.a * 1.7));
      fg.fillStyle = L.paper ? '#d9ccb0' : LCOL[L.k % LCOL.length]; fg.strokeStyle = '#140e0a'; fg.lineWidth = 1.6;
      fg.beginPath();
      if (L.paper) fg.rect(-7, -5, 14, 10); else { fg.moveTo(-7, 0); fg.quadraticCurveTo(0, -6, 7, 0); fg.quadraticCurveTo(0, 6, -7, 0); }
      fg.fill(); fg.stroke(); fg.restore();
    }
  }
  let flickT = 9000, bgDrawnAt = 0;
  const redrawBg = () => { cam.drawnX = null; };
  document.addEventListener('visibilitychange', redrawBg);
  // (never preventDefault on 'contextlost': for a 2D canvas that tells Chrome NOT to restore it, so the street stays black)
  let lostSince = 0, errRun = 0;
  function frame(now, manual) {
    try {
      if (ctxLost(bg) || ctxLost(fg)) {   // wait a moment for Chrome to restore it, then build fresh canvases
        if (!lostSince) { lostSince = now; DBG.lost++; }
        if (now - lostSince > 700) { renewCanvases(); lostSince = 0; cam.drawnX = null; }
      } else if (lostSince) { lostSince = 0; DBG.recovered++; cam.drawnX = null; }
      if (!lostSince) frameBody(now);
      errRun = 0;
    } catch (e) {
      logErr(e); errRun++;
      try { if (fg.reset) fg.reset(); if (bg.reset) bg.reset(); } catch (_) { /* ignore */ }
      cam.drawnX = null;
      if (errRun > 30) { renewCanvases(); errRun = 0; }
    }
    if (DBG.on && DBG.el && (!DBG.t || now - DBG.t > 250)) { DBG.t = now;
      DBG.el.textContent = `F3 debug  ${fpsVal} fps, ${window.__workMs} ms/frame\ncam ${cam.x.toFixed(1)}, ${cam.y.toFixed(1)}  drawn ${cam.drawnX}, ${cam.drawnY}  playfield ${W}x${H}\ndetective ${det.x.toFixed(1)}, ${det.y.toFixed(1)}  path ${det.path.length}\nfg alpha ${fg.globalAlpha} ${fg.globalCompositeOperation} filter ${fg.filter}\nbody opacity ${getComputedStyle(document.body).opacity}  stage ${stage.clientWidth}x${stage.clientHeight}  dpr ${devicePixelRatio}\ncanvas lost ${DBG.lost}x, restored ${DBG.recovered}x, renewed ${DBG.renewed}x  now lost: bg ${ctxLost(bg)} fg ${ctxLost(fg)}\nheap ${performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) + ' MB' : '?'}\nerrors:\n${DBG.errs.join('\n') || '(none)'}`; }
    if (!manual) requestAnimationFrame(frame);
  }
  for (const c of [bgc, fgc]) c.addEventListener('contextrestored', redrawBg);
  // ---- the newsroom's rotary press: idle all night, rolling once the story is filed (or at six)
  const PRESS = NEWS && P.press_a && P.press_b && P.press_web && P.press_out ? (() => {
    // the camera is orthographic, so world -> screen is affine: solve it from the four press points
    const pts = ['press_a', 'press_b', 'press_web', 'press_out'].map(k => P[k]);
    const sub = (a, b) => a.map((v, i) => v - b[i]), w0 = pts[0].world;
    const A = [1, 2, 3].map(i => sub(pts[i].world, w0)), bx = [1, 2, 3].map(i => pts[i].x - pts[0].x), by = [1, 2, 3].map(i => pts[i].y - pts[0].y);
    const det3 = m => m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
    const solve = b => { const D = det3(A); return [0, 1, 2].map(c => det3(A.map((row, r) => row.map((v, k) => k === c ? b[r] : v))) / D); };
    const cx = solve(bx), cy = solve(by), PS = P.press_shift ? P.press_shift.world : [0, 0], Z = -2.6;
    const pr = (x, y, z) => { const d = sub([x + PS[0], y + PS[1], z], w0); return [pts[0].x + cx[0] * d[0] + cx[1] * d[1] + cx[2] * d[2], pts[0].y + cy[0] * d[0] + cy[1] * d[1] + cy[2] * d[2]]; };
    const st = { on: false, t0: 0, puffs: [], sheets: [], ac: null };
    try { st.on = !!(JSON.parse(localStorage.getItem('bmcIntrigue1') || '{}').filed); } catch (e) {}
    function sound() {
      if (window.BMCAudio && BMCAudio.muted) return;
      try {
        const ac = st.ac = new (window.AudioContext || window.webkitAudioContext)(), out = ac.createGain(); out.gain.value = 0; out.connect(ac.destination);
        out.gain.linearRampToValueAtTime(0.5, ac.currentTime + 1.5);
        const nb = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate), d = nb.getChannelData(0); let l = 0; for (let i = 0; i < d.length; i++) { l = 0.97 * l + 0.03 * (Math.random() * 2 - 1); d[i] = l * 6; }
        const n = ac.createBufferSource(); n.buffer = nb; n.loop = true; const lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 160; n.connect(lp); lp.connect(out); n.start();
        // the clatter: a band of noise chopped by a fast square LFO that winds up to speed
        const c = ac.createBufferSource(); c.buffer = nb; c.loop = true; const bp = ac.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 900; bp.Q.value = 1.2;
        const cg = ac.createGain(); cg.gain.value = 0; const lfo = ac.createOscillator(); lfo.type = 'square'; lfo.frequency.value = 2; lfo.frequency.linearRampToValueAtTime(9, ac.currentTime + 3);
        const lg = ac.createGain(); lg.gain.value = 0.12; lfo.connect(lg); lg.connect(cg.gain); c.connect(bp); bp.connect(cg); cg.connect(out); c.start(); lfo.start();
      } catch (e) {}
    }
    function roll(done) {
      if (!st.on) { st.on = true; st.t0 = performance.now(); sound(); toast('The presses roll.'); }
      if (done) setTimeout(done, 4200);
    }
    function draw(now) {
      if (!st.on) return;
      const t = (now - st.t0) / 1000, sp = Math.min(1, t / 3) * 0.8 + 0.2;   // winds up over three seconds
      fg.save();
      // highlights spinning across each cylinder (two decks of seven)
      fg.globalCompositeOperation = 'lighter';
      for (let k = 0; k < 14; k++) {
        const deck = (k / 7) | 0, j = k % 7, y = -4.05 + j * 0.38, z = Z + 1.35 + deck * 1.2 + (j % 2 ? 0.18 : 0), r = j % 2 ? 0.2 : 0.16;
        for (let m = 0; m < 3; m++) {
          const ph = ((now / 1000) * 2.6 * sp + m / 3 + k * 0.13) % 1, a = Math.sin(ph * Math.PI);
          const yy = y + Math.cos(ph * Math.PI) * r * 0.9, zz = z + Math.sin(ph * Math.PI) * r * 0.6;
          const p0 = pr(1.0, yy, zz), p1 = pr(3.8, yy, zz);
          fg.strokeStyle = `rgba(255,230,180,${(0.09 * a * sp).toFixed(3)})`; fg.lineWidth = 2.2; fg.beginPath(); fg.moveTo(...p0); fg.lineTo(...p1); fg.stroke();
        }
      }
      // the paper web racing through: print lines sliding along it
      fg.globalCompositeOperation = 'source-over';
      for (const [deck, ang] of [[0, 12], [1, -14]]) {
        const z0 = Z + 1.2 + deck * 1.2 + 0.45, tilt = Math.tan(ang * Math.PI / 180);
        for (let m = 0; m < 9; m++) {
          const f = ((now / 1000) * 0.9 * sp + m / 9) % 1, y = -4.3 + f * 2.7, z = z0 + (y + 2.95) * tilt * -1;
          const a = pr(1.2, y, z), b = pr(3.6, y, z);
          fg.strokeStyle = 'rgba(40,32,26,0.35)'; fg.lineWidth = 1.4; fg.setLineDash([10, 6]); fg.beginPath(); fg.moveTo(...a); fg.lineTo(...b); fg.stroke();
        }
      }
      fg.setLineDash([]);
      // finished papers shooting out of the folder and onto the stack
      if (Math.random() < 0.12 * sp) st.sheets.push({ t: 0 });
      st.sheets = st.sheets.filter(s => (s.t += 1 / 60) < 0.7);
      for (const s of st.sheets) {
        const f = s.t / 0.7, p = pr(2.45, -1.15 + f * 0.25, Z + 1.1 - f * 0.85);
        fg.fillStyle = `rgba(232,224,204,${(1 - f * 0.3).toFixed(2)})`; fg.fillRect(p[0] - 9, p[1] - 4, 18, 7); fg.fillStyle = 'rgba(40,32,26,.5)'; fg.fillRect(p[0] - 7, p[1] - 3, 14, 1.4);
      }
      // warm vapour off the ink and the hot metal, rising out of the pit
      if (Math.random() < 0.35 * sp) { const p = pr(1 + Math.random() * 3, -4 + Math.random() * 2.4, Z + 3.4); st.puffs.push({ x: p[0], y: p[1], r: 10 + Math.random() * 10, t: 0, vx: (Math.random() - 0.5) * 8 }); }
      st.puffs = st.puffs.filter(q => (q.t += 1 / 60) < 3);
      for (const q of st.puffs) {
        const al = 0.16 * Math.min(1, q.t * 2) * (1 - q.t / 3), g = fg.createRadialGradient(q.x + q.vx * q.t, q.y - q.t * 34, 0, q.x + q.vx * q.t, q.y - q.t * 34, q.r + q.t * 18);
        g.addColorStop(0, `rgba(225,215,200,${al.toFixed(3)})`); g.addColorStop(1, 'rgba(225,215,200,0)'); fg.fillStyle = g; fg.beginPath(); fg.arc(q.x + q.vx * q.t, q.y - q.t * 34, q.r + q.t * 18, 0, 7); fg.fill();
      }
      fg.restore();
    }
    return { roll, draw, pr, get on() { return st.on; } };
  })() : null;
  window.PressRoll = (done) => PRESS ? PRESS.roll(done) : done && done();

  function frameBody(now) {
    const t0 = performance.now();
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    // move along the path at constant ground speed
    let budget = DET_SPEED * (det.run ? 1.7 : 1) * dt;
    if (det.goal && EXITS.has(det.goal.id) && Math.hypot(det.x - det.goal.stand[0], (det.y - det.goal.stand[1]) * GROUND_Y) < 110) { const g = det.goal; det.path = []; det.goal = null; arrive(g); }
    if (det.path.length) {   // stuck guard: no progress for half a second -> re-path from the nearest open cell
      if (!det.prog || Math.hypot(det.x - det.prog.x, det.y - det.prog.y) > 6) det.prog = { x: det.x, y: det.y, t: 0 };
      else if ((det.prog.t += dt) > 0.5) {   // half a second of walking time (not wall time) without progress
        const end = det.path[det.path.length - 1], s1 = nearestWalkable(det.x, det.y, det.z), g1 = nearestWalkable(end[0], end[1], end[2]);
        const np = s1 && g1 && smooth(astar(s1, g1));
        if (np) { put(det, s1); np.shift(); det.path = np.length ? np : [end]; }
        det.prog = { x: det.x, y: det.y, t: 0 };
      }
    } else { det.prog = null; det.run = false; }
    const had = det.path.length; walkAlong(det, budget * (det.climb > 0 ? 0.75 : 1), dt); det.climb = Math.max(0, (det.climb || 0) - dt);   // a little slower on stairs
    if (had && !det.path.length && det.goal) { const g = det.goal; arrive(g); det.goal = null; }
    bossNear();
    const moving = det.path.length > 0;
    if (moving) { const st = Math.floor(det.walked / (DET_STRIDE / 2)); if (st !== det.lastStep) { det.lastStep = st; sound('step', 0.6 + 0.4 * Math.min(1, lightAt(det.x, det.y) * 3)); } }
    else det.lastStep = -1;
    if (window.BMCAudio && LIVE) BMCAudio.listen(det.x, det.y, DAY || LOBBY ? null : [P.clue_case.x + 40, P.clue_case.y - 60], lightAt(det.x | 0, det.y | 0), dlgOpen);
    updateActors(dt, now);
    if (!moving) det.walked = 0;
    if (bubbleUntil && now > bubbleUntil) { $('bubble').classList.remove('on'); bubbleUntil = 0; }
    if (!LIVE && !bubbleUntil && !seen.has('npc') && Math.hypot(det.x - npc.x, (det.y - npc.y) * GROUND_Y) < 150) { det.path = []; det.goal = null; det.dir = dirOf(npc.x - det.x, npc.y - det.y); det.act = { name: 'talk', t: now, until: now + 3200 }; talk(); }

    // ---- follow camera: dead zone, smooth catch-up, a slight lead toward the click, clamped to the playfield
    {
      if (!isFinite(det.x) || !isFinite(det.y)) { [det.x, det.y] = det.safe || [VW / 2, VH / 2]; det.path = []; det.goal = null; } else det.safe = [det.x, det.y];
      if (!isFinite(cam.x) || !isFinite(cam.y)) { cam.x = Math.max(0, Math.min(W - VW, det.x - VW / 2)); cam.y = Math.max(0, Math.min(H - VH, det.y - 60 - VH / 2)); }
      const DZX = 110, DZY = 70, cx = cam.x + VW / 2, cy = cam.y + VH / 2;
      let fx = det.x, fy = det.y - 60;
      if (moving && cam.lead) { fx += Math.max(-220, Math.min(220, (cam.lead[0] - det.x) * 0.3)); fy += Math.max(-140, Math.min(140, (cam.lead[1] - det.y) * 0.3)); }
      let tx = cam.x, ty = cam.y;
      if (fx < cx - DZX) tx = fx + DZX - VW / 2; else if (fx > cx + DZX) tx = fx - DZX - VW / 2;
      if (fy < cy - DZY) ty = fy + DZY - VH / 2; else if (fy > cy + DZY) ty = fy - DZY - VH / 2;
      const k = 1 - Math.exp(-dt * 3.2);
      cam.x = Math.max(0, Math.min(W - VW, cam.x + (tx - cam.x) * k));
      cam.y = Math.max(0, Math.min(H - VH, cam.y + (ty - cam.y) * k));
      for (const id of ['obj', 'clock']) { const el = $(id); if (!el) continue;   // a note the detective walks behind turns see-through
        const r = panelBox[id] && now - panelBox[id].t < 1000 ? panelBox[id] : (panelBox[id] = (b => { const f = fgc.getBoundingClientRect(), q = VW / f.width; return { t: now, r: (b.right - f.left) * q, l: (b.left - f.left) * q, u: (b.top - f.top) * q, d: (b.bottom - f.top) * q }; })(el.getBoundingClientRect()));
        const px = det.x - cam.x, py = det.y - cam.y, u = px > r.l - 45 && px < r.r + 45 && py > r.u && py - 190 < r.d; if (el.classList.contains('under') !== u) el.classList.toggle('under', u); }
      const rx = Math.round(cam.x), ry = Math.round(cam.y);
      // redraw the street when the camera moves, and also every few seconds: Chrome can drop a canvas's pixels
      // when the tab is hidden or memory is short, which would leave the street black behind the people
      if (now - bgDrawnAt > 3000) { cam.drawnX = null; bgDrawnAt = now; }
      if (rx !== cam.drawnX || ry !== cam.drawnY) { drawBg(rx, ry); cam.drawnX = rx; cam.drawnY = ry; if (bubbleUntil) placeBubble(); }
    }
    fg.setTransform(1, 0, 0, 1, 0, 0); fg.globalAlpha = 1; fg.globalCompositeOperation = 'source-over'; fg.filter = 'none';   // clean state every frame
    fg.clearRect(0, 0, VW, VH);
    fg.save(); fg.translate(-cam.drawnX, -cam.drawnY);
    if (PRESS) { if (PRESS.on) { const sh = Math.sin(now / 23) * 0.6; fg.translate(0, sh); } PRESS.draw(now); if (PRESS.on) fg.translate(0, -Math.sin(now / 23) * 0.6); }
    // clue glows
    for (const h of hotspots) {
      if (h.egg) continue;
      const p = 0.55 + 0.45 * Math.sin(now / 420 + h.x), r = h.r * (seen.has(h.id) ? 0.7 : 1) * (0.9 + 0.15 * p);
      const g = fg.createRadialGradient(h.x, h.y, 0, h.x, h.y, r);
      const a = (seen.has(h.id) ? 0.18 : 0.42) * p + (hover === h ? 0.25 : 0);
      g.addColorStop(0, `rgba(255,214,140,${a})`); g.addColorStop(0.45, `rgba(240,170,80,${a * 0.5})`); g.addColorStop(1, 'rgba(240,170,80,0)');
      fg.fillStyle = g; fg.beginPath(); fg.ellipse(h.x, h.y, r, r * 0.75, 0, 0, 7); fg.fill();
    }
    // unexamined things: a bobbing magnifier tag and a twinkle, so the eye finds them
    if (LIVE && !dlgOpen) for (const h of hotspots) {
      if (h.actor || EXITS.has(h.id) || h.id === 'grey' || h.egg) continue;
      if (!seen.has(h.id) && hover !== h && !(now < spotUntil)) {   // (the hover / Tab name label takes its place)
        const bob = Math.sin(now / 340 + h.x * 0.01) * 5, tx = h.x, ty = h.y - h.r - 40 + bob, ph = ((now / 1000 + h.x * 0.003) % 3.2);
        fg.save(); fg.globalAlpha = hover === h ? 1 : 0.9; const sc = hover === h ? 1.65 : 1.4; fg.translate(tx, ty); fg.scale(sc, sc); fg.translate(-tx, -ty);
        fg.fillStyle = 'rgba(28,20,14,.85)'; fg.strokeStyle = '#e9b86a'; fg.lineWidth = 2.5;
        fg.beginPath(); fg.moveTo(tx, ty - 17); fg.lineTo(tx + 15, ty); fg.lineTo(tx, ty + 17); fg.lineTo(tx - 15, ty); fg.closePath(); fg.fill(); fg.stroke();
        fg.strokeStyle = '#f3e7c9'; fg.lineWidth = 2.4; fg.beginPath(); fg.arc(tx - 2, ty - 2, 5.5, 0, 7); fg.stroke();
        fg.beginPath(); fg.moveTo(tx + 2, ty + 2); fg.lineTo(tx + 7, ty + 7); fg.stroke();
        if (ph < 0.6) {   // a four-point twinkle that flashes now and then
          const k = Math.sin(ph / 0.6 * Math.PI), sx = tx + 13, sy = ty - 14, L = 9 * k;
          fg.fillStyle = `rgba(255,240,200,${0.9 * k})`; fg.beginPath();
          fg.moveTo(sx, sy - L); fg.lineTo(sx + L * 0.22, sy - L * 0.22); fg.lineTo(sx + L, sy); fg.lineTo(sx + L * 0.22, sy + L * 0.22);
          fg.lineTo(sx, sy + L); fg.lineTo(sx - L * 0.22, sy + L * 0.22); fg.lineTo(sx - L, sy); fg.lineTo(sx - L * 0.22, sy - L * 0.22); fg.closePath(); fg.fill();
        }
        fg.restore();
      }
    }
    // talk target: pulsing ring at Otto's feet and a bobbing speech bubble over his head until you have talked to him
    if (otto && !dlgOpen) {
      const p = 0.5 + 0.5 * Math.sin(now / 380), fresh = !seen.has('npc');
      fg.strokeStyle = `rgba(255,214,140,${(fresh ? 0.55 : 0.25) + 0.3 * p + (hover === npcSpot ? 0.3 : 0)})`; fg.lineWidth = 3;
      fg.beginPath(); fg.ellipse(otto.x, otto.y, 34 + 6 * p, 17 + 3 * p, 0, 0, 7); fg.stroke();
      if (fresh) {
        const bx = otto.x, by = otto.y - FPS * 0.86 - 10 * Math.abs(Math.sin(now / 300));
        fg.fillStyle = '#f3e7c9'; fg.strokeStyle = '#2a1f14'; fg.lineWidth = 3;
        fg.beginPath(); fg.roundRect(bx - 26, by - 22, 52, 36, 10); fg.moveTo(bx - 6, by + 14); fg.lineTo(bx, by + 26); fg.lineTo(bx + 8, by + 14); fg.fill(); fg.stroke();
        fg.fillStyle = '#2a1f14'; for (const k of [-12, 0, 12]) { fg.beginPath(); fg.arc(bx + k, by - 4, 4, 0, 7); fg.fill(); }
      }
    }
    if (hover && hover.actor && !dlgOpen) {   // nameplate over whoever the pointer is on
      const a = hover.actor, t = ez(hover.label), by = a.y - FPS * 0.86 - (hover === npcSpot && !seen.has('npc') ? 50 : 14);
      fg.font = '600 17px Georgia, serif'; const w = fg.measureText(t).width + 22;
      fg.fillStyle = 'rgba(28,20,14,.86)'; fg.strokeStyle = 'rgba(214,170,92,.9)'; fg.lineWidth = 2;
      fg.beginPath(); fg.roundRect(a.x - w / 2, by - 26, w, 28, 6); fg.fill(); fg.stroke();
      fg.fillStyle = '#f3e7c9'; fg.textAlign = 'center'; fg.fillText(t, a.x, by - 6); fg.textAlign = 'left';
      if (hover !== npcSpot) { fg.strokeStyle = 'rgba(255,214,140,.6)'; fg.lineWidth = 3; fg.beginPath(); fg.ellipse(a.x, a.y, 34, 17, 0, 0, 7); fg.stroke(); }
    }
    if (LIVE && !dlgOpen) for (const h of [npcSpot, ...hotspots]) {   // walk up to someone: their name, and their face for ~2 s
      const a = h.actor; if (!a || h.id === 'grey') continue;
      const d = Math.hypot(det.x - a.x, (det.y - a.y) * 1.6);
      if (d > 430) { h._near = 0; continue; }
      if (d > 300) continue;
      if (!h._near) h._near = now;
      const by = a.y - FPS * 0.86 - 14;
      if (hover !== h) {
        const t = ez(h.label); fg.font = '600 17px Georgia, serif'; const w = fg.measureText(t).width + 22;
        fg.globalAlpha = Math.min(1, (now - h._near) / 300);
        fg.fillStyle = 'rgba(28,20,14,.86)'; fg.strokeStyle = 'rgba(214,170,92,.9)'; fg.lineWidth = 2;
        fg.beginPath(); fg.roundRect(a.x - w / 2, by - 26, w, 28, 6); fg.fill(); fg.stroke();
        fg.fillStyle = '#f3e7c9'; fg.textAlign = 'center'; fg.fillText(t, a.x, by - 6); fg.textAlign = 'left'; fg.globalAlpha = 1;
      }
      const age = QS.has('holdbust') ? 1000 : now - h._near;   // ?holdbust keeps the face up (screenshots)
      if (age < 2600) {
        const im = bustOf(a.kind); if (!im || !im.complete || !im.naturalWidth) continue;
        const r = 46, cx = a.x, cy = by - 40 - r;
        fg.globalAlpha = Math.min(1, age / 300, (2600 - age) / 500);
        fg.save(); fg.beginPath(); fg.arc(cx, cy, r, 0, 7); fg.fillStyle = '#2a2018'; fg.fill(); fg.clip();
        const iw = im.naturalWidth, ih = im.naturalHeight, sw = iw * 0.62, sh = sw;   // the head and shoulders, from the top of the portrait
        fg.drawImage(im, (iw - sw) / 2, ih * 0.02, sw, sh, cx - r * 1.05, cy - r * 0.95, r * 2.1, r * 2.1);
        fg.restore(); fg.strokeStyle = '#d6aa5c'; fg.lineWidth = 3; fg.beginPath(); fg.arc(cx, cy, r, 0, 7); fg.stroke();
        fg.globalAlpha = 1;
      }
    }
    // clues: a steady faint ring and a slow golden glint every ~4 s until examined, then a small check mark.
    // Hold Tab (or the magnifier button) to see every spot in the room with its name.
    const spotAll = now < spotUntil && !dlgOpen;
    for (const h of hotspots) {
      if (h.egg && h.img && h.img.complete && h.img.naturalWidth) {   // the curiosity itself, a small painted prop in the room
        const w = h.sz, hh = w * h.img.naturalHeight / h.img.naturalWidth; fg.save(); fg.globalAlpha = 0.95; fg.drawImage(h.img, h.x - w / 2, h.y - hh / 2, w, hh); fg.restore(); }
      if (h.egg && hover !== h) {   // a curiosity: only a faint sparkle every few seconds
        const per = 10000 + (h.x % 2000), ph = ((now + h.x * 13) % per) / per;
        if (ph < 0.09 && !(window.Score && Score.found.includes(h.egg))) { const k = Math.sin(ph / 0.09 * Math.PI), L = 12 * k;
          const halo = fg.createRadialGradient(h.x, h.y, 0, h.x, h.y, h.sz * 0.7); halo.addColorStop(0, `rgba(255,236,190,${0.22 * k})`); halo.addColorStop(1, 'rgba(255,236,190,0)');
          fg.fillStyle = halo; fg.fillRect(h.x - h.sz, h.y - h.sz, h.sz * 2, h.sz * 2);
          fg.fillStyle = `rgba(255,244,210,${0.5 * k})`; fg.beginPath(); fg.moveTo(h.x, h.y - L); fg.lineTo(h.x + L * 0.2, h.y - L * 0.2); fg.lineTo(h.x + L, h.y); fg.lineTo(h.x + L * 0.2, h.y + L * 0.2);
          fg.lineTo(h.x, h.y + L); fg.lineTo(h.x - L * 0.2, h.y + L * 0.2); fg.lineTo(h.x - L, h.y); fg.lineTo(h.x - L * 0.2, h.y - L * 0.2); fg.closePath(); fg.fill(); }
        continue;
      }
      const person = !!h.actor, exit = EXITS.has(h.id), key = isKey(h.id), done = seen.has(h.id);
      const rx = h.r * 0.9, ry = h.r * 0.5, gold = key ? '255,186,60' : '255,214,140';
      if (!person && !exit && !done) {
        const nud = window.Guide && Guide.nudge;   // Pass 4: after 45 s with nothing found, the rings brighten (steady, no flashing)
        fg.strokeStyle = `rgba(${gold},${nud ? 0.9 : key ? 0.5 : 0.3})`; fg.lineWidth = nud ? 4 : key ? 2.5 : 2;
        fg.beginPath(); fg.ellipse(h.x, h.y, rx, ry, 0, 0, 7); fg.stroke();
        const ph = ((now + h.x * 7.3 + h.y * 3.1) % 4000) / 4000;
        if (ph < 0.25) {   // the glint: a soft streak of light sweeping across, and a little star at its peak
          const t = ph / 0.25, sx = h.x - rx * 1.3 + t * rx * 2.6, a = Math.sin(t * Math.PI);
          fg.save(); fg.beginPath(); fg.ellipse(h.x, h.y - ry * 0.3, rx * 1.1, ry * 1.6, 0, 0, 7); fg.clip();
          const gr = fg.createLinearGradient(sx - 22, 0, sx + 22, 0);
          gr.addColorStop(0, `rgba(${gold},0)`); gr.addColorStop(0.5, `rgba(255,240,200,${0.55 * a})`); gr.addColorStop(1, `rgba(${gold},0)`);
          fg.fillStyle = gr; fg.translate(sx, h.y); fg.transform(1, 0, -0.5, 1, 0, 0); fg.fillRect(-26, -ry * 2.6, 52, ry * 5.2); fg.restore();
          const st = a * (key ? 15 : 11), cx = h.x + rx * 0.25, cy = h.y - ry * 0.9;
          fg.fillStyle = `rgba(255,246,214,${0.9 * a})`; fg.beginPath();
          fg.moveTo(cx, cy - st); fg.quadraticCurveTo(cx, cy, cx + st * 0.75, cy); fg.quadraticCurveTo(cx, cy, cx, cy + st);
          fg.quadraticCurveTo(cx, cy, cx - st * 0.75, cy); fg.quadraticCurveTo(cx, cy, cx, cy - st); fg.fill();
        }
      }
      if (!person && !exit && done) {   // examined: a small check
        const cx = h.x + rx * 0.7, cy = h.y - ry * 1.2;
        fg.fillStyle = 'rgba(28,20,14,.8)'; fg.strokeStyle = 'rgba(214,170,92,.9)'; fg.lineWidth = 1.5;
        fg.beginPath(); fg.arc(cx, cy, 9, 0, 7); fg.fill(); fg.stroke();
        fg.strokeStyle = '#e9d39a'; fg.lineWidth = 2.5; fg.beginPath(); fg.moveTo(cx - 4, cy); fg.lineTo(cx - 1, cy + 3.5); fg.lineTo(cx + 4.5, cy - 4); fg.stroke();
      }
      if ((spotAll || hover === h) && !person) {   // hover or Tab: warm outline and the name
        fg.strokeStyle = 'rgba(255,200,110,.95)'; fg.lineWidth = 3;
        fg.beginPath(); fg.ellipse(h.x, h.y, rx * 1.1, ry * 1.1, 0, 0, 7); fg.stroke();
      }
      if (spotAll || (hover === h && !person)) {
        const a = h.actor, lx = a ? a.x : h.x, ly = a ? a.y - FPS * 0.86 - 14 : h.y - ry - 14;
        const t = (done && !person && !exit ? '\u2713 ' : '') + ez(h.label); fg.font = '600 16px Georgia, serif'; const w = fg.measureText(t).width + 20;
        fg.fillStyle = 'rgba(28,20,14,.86)'; fg.strokeStyle = key && !done ? 'rgba(255,186,60,.95)' : 'rgba(214,170,92,.9)'; fg.lineWidth = 2;
        fg.beginPath(); fg.roundRect(lx - w / 2, ly - 26, w, 26, 6); fg.fill(); fg.stroke();
        fg.fillStyle = '#f3e7c9'; fg.textAlign = 'center'; fg.fillText(t, lx, ly - 8); fg.textAlign = 'left';
      }
    }
    if (spotAll && otto) {
      const t = ez(npcSpot.label); fg.font = '600 16px Georgia, serif'; const w = fg.measureText(t).width + 20, ly = otto.y - FPS * 0.86 - 14;
      fg.fillStyle = 'rgba(28,20,14,.86)'; fg.strokeStyle = 'rgba(214,170,92,.9)'; fg.lineWidth = 2;
      fg.beginPath(); fg.roundRect(otto.x - w / 2, ly - 26, w, 26, 6); fg.fill(); fg.stroke();
      fg.fillStyle = '#f3e7c9'; fg.textAlign = 'center'; fg.fillText(t, otto.x, ly - 8); fg.textAlign = 'left';
    }
    if (DBG.on) {   // F3: every click area (people red, items: green = own box, yellow = near zone)
      fg.save();
      for (let i = 0; i < NC; i++) if (walk[i]) { const [x, y] = nodeXY(i); if (x < cam.drawnX || y < cam.drawnY || x > cam.drawnX + VW || y > cam.drawnY + VH) continue;   // every place to stand, coloured by height; dim = out of sight
        fg.fillStyle = `hsla(${((hz[i] + 3) * 67) % 360},90%,60%,${hid[i] ? 0.16 : 0.5})`; fg.fillRect(x - 2, y - 1, 4, 2); }
      fg.lineWidth = 2; fg.font = '12px Consolas, monospace';
      for (const h of [...towns, npcSpot, ...hotspots]) { const a = h.actor; if (!a) continue;
        fg.strokeStyle = 'rgba(255,70,70,.9)'; fg.strokeRect(a.x - 64, a.y - FPS * 0.88 - 24, 128, FPS * 0.88 + 64); }
      for (const h of hotspots) { if (h.actor) continue;
        fg.strokeStyle = 'rgba(90,255,120,.95)'; fg.beginPath(); fg.ellipse(h.x, h.y, h.r + 14, (h.r + 14) / 1.3, 0, 0, 7); fg.stroke();
        fg.strokeStyle = 'rgba(255,230,80,.6)'; fg.setLineDash([5, 5]); fg.beginPath(); fg.ellipse(h.x, h.y, h.r + 34, (h.r + 34) / 1.3, 0, 0, 7); fg.stroke(); fg.setLineDash([]);
        fg.fillStyle = '#fff'; fg.fillText(h.id, h.x - 20, h.y + 4); }
      fg.restore();
    }
    if (marker && now - marker.t < 700 && now >= marker.t) {
      const k = (now - marker.t) / 700; fg.strokeStyle = `rgba(233,220,192,${1 - k})`; fg.lineWidth = 2.5;
      fg.beginPath(); fg.ellipse(marker.x, marker.y, 10 + 22 * k, (10 + 22 * k) / 2, 0, 0, 7); fg.stroke();
    }
    // wet-ground lamp reflections: soft vertical streaks that shimmer with the flame
    if (LAMP_FX) {
      const t = now / 1000;
      fg.save(); fg.globalCompositeOperation = 'lighter';
      LAMPS.forEach((L, k) => {
        if (L.small) return;
        const f = flick(t, k), len = 240, w = 22;
        for (let s = 0; s < 3; s++) {   // three broken dabs, like painted strokes
          const y = L.fy + 26 + s * len / 3 + 6 * Math.sin(t * 2.3 + s + k), x = L.fx + 5 * Math.sin(t * 1.7 + s * 2 + k);
          const g = fg.createRadialGradient(x, y, 0, x, y, len / 4);
          g.addColorStop(0, `rgba(255,190,90,${0.16 * f * (1 - s * 0.25)})`); g.addColorStop(1, 'rgba(255,170,70,0)');
          fg.fillStyle = g; fg.beginPath(); fg.ellipse(x, y, w * (1 - s * 0.15), len / 5, 0, 0, 7); fg.fill();
        }
      });
      fg.restore();
    }
    // characters, far to near
    const ents = [
      ...(LIVE ? [] : [{ y: npc.y, d: feet(npc), draw() { shadow(npc.x, npc.y); drawSprite(npcPx, npcW, 0, npcImg.height > FP ? dirOf(det.x - npc.x, det.y - npc.y) : 0, npc.x, npc.y, lightAt(npc.x, npc.y)); } }]),
      ...actors.filter(a => a.x > cam.drawnX - 160 && a.x < cam.drawnX + VW + 160 && a.y > cam.drawnY - 40 && a.y < cam.drawnY + VH + 260).map(a => ({ y: a.y, d: feet(a), draw() {
        if (a.grey) { fg.save(); fg.globalAlpha = Math.max(0, Math.min(1, a.alpha)); fg.filter = 'brightness(0.92)'; }
        // a person standing in front of a clue turns see-through while that clue is pointed at (or Tab is held), so it is never hidden
        const covers = h => !h.actor && h.x != null && Math.abs(h.x - a.x) < 40 + h.r && h.y > a.y - FPS * 0.88 - h.r && h.y < a.y + 16;
        const fadeTo = (hover && covers(hover)) || (now < spotUntil && hotspots.some(h => !seen.has(h.id) && covers(h))) ? 0.35 : 1;
        a.fadeA = (a.fadeA ?? 1) + (fadeTo - (a.fadeA ?? 1)) * 0.18; const faded = a.fadeA < 0.985;
        if (faded) { fg.save(); fg.globalAlpha *= a.fadeA; }
        const [S, col, row] = actorFrame(a, now); shadow(a.x, a.y, 1, feet(a)); onStep = a.climb > 0; wantBox = LIVE && GEST_KINDS.has(a.kind); curVar = a.v || null; lastBox = null; drawSprite(S.px, S.w, col, row, a.x, a.y, lightAt(a.x, a.y), feet(a));
        if (wantBox) { wantBox = false; gesture(a, lastBox, now); } else if (a.v && a.v.hat && lastBox && !cast2d) hat(a.v.hat, lastBox, a.v.hatC);
        if (faded) fg.restore();
        if (a.grey) fg.restore(); } })),
      { y: det.y, d: feet(det), draw() {
          let col, row = det.dir;
          if (ANIMS) {   // idle / walk / examine / talk / notes
            const act = det.act && now < det.act.until ? det.act : null;
            const name = moving ? 'walk' : act ? act.name : cardOpen ? 'notes' : 'idle', A = ANIMS[name];
            const fps = (dMeta.fps && dMeta.fps[name]) || 6, t = (now - (act ? act.t : 0)) / 1000;
            if (name === 'walk') col = Math.floor(det.walked / (DET_STRIDE / A.frames)) % A.frames;
            else if (name === 'examine') col = Math.min(A.frames - 1, Math.floor(t * fps));   // crouch and hold
            else col = Math.floor(t * fps) % A.frames;
            row = A.row + det.dir;
          } else col = moving ? 1 + Math.floor(det.walked / (DET_STRIDE / 8)) % 8 : 0;
          shadow(det.x, det.y, 1, feet(det)); onStep = det.climb > 0; drawSprite(sheetPx, sheetW, col, row, det.x, det.y, lightAt(det.x, det.y), feet(det), det.ghost); } },
    ].sort((a, b) => b.d - a.d);
    for (const e of ents) e.draw();
    { const dtG = Math.min(0.1, (now - (window.__gT || now)) / 1000); window.__gT = now; if (gParts.length) drawGParts(dtG); }
    for (const h of towns) { const a = h.actor; if (!a.say || now > a.say.until) continue;   // speech balloon over a passer-by
      const al = Math.min(1, (a.say.until - now) / 400); fg.save(); fg.globalAlpha = al; fg.font = '20px "IM Fell English", Georgia, serif';
      const words = a.say.text.split(' '), lines = [''], maxW = 320; for (const w of words) { const t = lines[lines.length - 1] ? lines[lines.length - 1] + ' ' + w : w; if (fg.measureText(t).width > maxW) lines.push(w); else lines[lines.length - 1] = t; }
      const bw = Math.max(...lines.map(l => fg.measureText(l).width)) + 28, bh = lines.length * 24 + 18, bx = a.x - bw / 2, by = a.y - FPS * 0.95 - bh;
      fg.fillStyle = 'rgba(244,234,210,.96)'; fg.strokeStyle = '#3a2a1c'; fg.lineWidth = 2; fg.beginPath(); fg.roundRect(bx, by, bw, bh, 10); fg.moveTo(a.x - 8, by + bh); fg.lineTo(a.x, by + bh + 12); fg.lineTo(a.x + 8, by + bh); fg.fill(); fg.stroke();
      fg.fillStyle = '#2a1e14'; lines.forEach((l, i) => fg.fillText(l, bx + 14, by + 32 + i * 24 - 6)); fg.restore(); }
    if (LIVE && !LOBBY) drawLeaves(dt, now);
    if (LAMP_FX) {   // flame flicker: a breathing halo on each lamp glass
      const t = now / 1000;
      fg.save(); fg.globalCompositeOperation = 'lighter';
      LAMPS.forEach((L, k) => {
        const f = flick(t, k), r = L.small ? 45 : 80;
        const g = fg.createRadialGradient(L.hx, L.hy, 0, L.hx, L.hy, r);
        g.addColorStop(0, `rgba(255,200,110,${0.22 * f})`); g.addColorStop(0.4, `rgba(255,160,60,${0.08 * f})`); g.addColorStop(1, 'rgba(255,150,60,0)');
        fg.fillStyle = g; fg.beginPath(); fg.arc(L.hx, L.hy, r, 0, 7); fg.fill();
      });
      fg.restore();
    }
    fg.restore();
    if (!window.BMC_LOW && fogImg.complete && fogImg.naturalWidth) {   // two fog sheets drifting at different speeds
      fg.save();
      for (const [sp, a, oy] of LIVE ? [[7, 0.11, 0], [-4, 0.08, 160]] : [[9, 0.26, 0], [-5, 0.18, 140]]) {
        const ox = ((now / 1000 * sp) % W + W) % W;
        fg.globalAlpha = a; fg.drawImage(fogImg, ox - W, oy); fg.drawImage(fogImg, ox, oy);
      }
      fg.restore();
    }
    if (LIVE && !DAY && !LOBBY) {   // now and then the arc lamps sputter and dip for a moment
      if (now > flickT + 260 || flickT - now > 40000) flickT = now + 12000 + Math.random() * 16000;   // always recovers
      const dip = now > flickT ? Math.min(0.07, 0.07 * Math.abs(Math.sin((now - flickT) / 40))) : 0;     // never darker than 7%
      if (dip > 0.001) { fg.save(); fg.setTransform(1, 0, 0, 1, 0, 0); fg.globalAlpha = 1; fg.globalCompositeOperation = 'source-over'; fg.fillStyle = `rgba(6,4,10,${dip})`; fg.fillRect(0, 0, VW, VH); fg.restore(); }
    }
    if (hover && hover.id === 'npc' && !bubbleUntil && !dlgOpen) {
      const hx = (otto ? otto.x : npc.x) - cam.drawnX, hy = (otto ? otto.y : npc.y) - cam.drawnY;
      fg.fillStyle = 'rgba(255,214,140,.5)'; fg.beginPath(); fg.ellipse(hx, hy, 30, 15, 0, 0, 7); fg.fill();
    }

    workSum += performance.now() - t0; workN++;
    if (!isFinite(workSum)) workSum = 0;
    frames++;
    if (now - fpsT > 1000) { window.__workMs = +(workSum / workN).toFixed(2); workSum = 0; workN = 0; fpsVal = Math.round(frames * 1000 / (now - fpsT)); frames = 0; fpsT = now; lowWatch(fpsVal); $('fps').textContent = fpsOn ? fpsVal + ' fps' : ''; window.__fps = fpsVal; }
  }
  cam.x = Math.max(0, Math.min(W - VW, det.x - VW / 2)); cam.y = Math.max(0, Math.min(H - VH, det.y - 60 - VH / 2));
  $('loading').style.opacity = 0; setTimeout(() => $('loading').remove(), 700);
  requestAnimationFrame(frame);
  // test hook: run the game for `secs` of simulated time at 60 fps
  const simulate = secs => { for (let k = 0; k < secs * 60; k++) frame(last + 1000 / 60, true); };
  // ?demo=examine|bag|pad|present: open a screen straight away (for screenshots and quick checks)
  { const demo = new URLSearchParams(location.search).get('demo');
    if (demo && window.Casebook) setTimeout(() => {
      if (demo !== 'examine') { ['case', 'bill', 'note'].forEach(Casebook.pocket); ['case', 'news', 'bill', 'note'].forEach(Casebook.jotClue); ['otto.alone', 'otto.saw'].forEach(Casebook.heard);
        Casebook.place('bill', 'opp'); Casebook.place('note', 'motive'); }
      if (demo === 'examine') Casebook.examine('note');
      if (demo === 'bag') { Casebook.openBag(); document.querySelector('#bagGrid .slot').click(); }
      if (demo === 'pad') Casebook.openPad();
      if (demo === 'present') { window.__keepStamp = true; openDialog(); clearInterval(typing); typing = null; presented('bill'); setTimeout(() => typeDone && typeDone(), 50); }
    }, 300); }
  window.__game = { goTo, renewCanvases, DBG, towns, get grey() { return grey; }, get npcSpot() { return npcSpot; }, FPS, VW, hit, simulate, det, cam, hotspots, npc, astar, nearestWalkable, smooth, footDepth, floorAt, cellAt, hz, UPX, reachFrom: n => { const r = new Uint8Array(NC), q = [n]; r[n] = 1; while (q.length) { const i = q.pop(); for (const [a, b] of D4) { const j = link(i, a, b); if (j >= 0 && !r[j]) { r[j] = 1; q.push(j); } } } return r; }, put, P, depthAt, walk, actors, openDialog, get otto() { return otto; }, get grey() { return grey; }, arrive, presented: id => presented(id) };
}
}
