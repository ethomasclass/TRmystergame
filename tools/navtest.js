window.navtest = function () {
  const g = __game, D = g.det, out = { }, start = { x: D.x, y: D.y, z: D.z };
  const home = () => { g.put(D, g.nearestWalkable(start.x, start.y, start.z)); D.path = []; D.goal = null; D.climb = 0; };
  const sc = g.PPM || 0;
  // all nodes grouped in levels
  const N = g.walk.length, lv = {};
  const reach = g.reachFrom(g.nearestWalkable(start.x, start.y, start.z).n);
  let cut = 0; for (let i = 0; i < N; i++) if (g.walk[i]) { if (!reach[i]) { cut++; continue; } const k = (Math.round(g.hz[i] * 5) / 5).toFixed(1); (lv[k] ||= []).push(i); }
  out.unreachable = cut; out.levels = {};
  const walkTo = c => { // walk for real; returns report
    const s = g.nearestWalkable(D.x, D.y, D.z), p = g.smooth(g.astar(s, c)); if (!p) return { ok: false, why: 'no path' };
    D.path = p.slice(1); D.goal = null; let maxStep = 0, lz = D.z, zmin = 9, zmax = -9, off = 0, t = 0, lx = D.x, ly = D.y, jump = 0;
    while (D.path.length && t < 60) { g.simulate(1 / 60); t += 1 / 60; maxStep = Math.max(maxStep, Math.abs(D.z - lz)); lz = D.z; zmin = Math.min(zmin, D.z); zmax = Math.max(zmax, D.z);
      jump = Math.max(jump, Math.hypot(D.x - lx, D.y - ly)); lx = D.x; ly = D.y; const n = g.floorAt(D.x, D.y + D.z * g.UPX, D.fz); if (n < 0) off++; }
    g.simulate(0.4);
    const e = Math.hypot(D.x - c.x, D.y - c.y); return { ok: e < 3 && Math.abs(D.z - c.z) < 0.02, t: +t.toFixed(1), end: +e.toFixed(1), dz: +maxStep.toFixed(3), jump: +jump.toFixed(1), off, z: [+zmin.toFixed(2), +zmax.toFixed(2)] }; };
  out.things = {};
  for (const h of [...g.hotspots, g.npcSpot]) { home(); const c = h.standCell; out.things[h.id] = c ? Object.assign(walkTo(c), { px: Math.round(Math.hypot(c.x - h.stand[0], c.y - h.stand[1])), hidden: c.hidden, dist: Math.round(Math.hypot(h.x - c.x, h.y - c.y)) }) : 'NO STAND'; }
  for (const k in lv) if (lv[k].length > 15) { home(); const a = lv[k], far = a[(a.length * 0.6) | 0]; const up = walkTo(g.cellAt(far)); const down = walkTo(g.nearestWalkable(start.x, start.y, start.z)); out.levels[k] = { n: a.length, up, down: { ok: down.ok, dz: down.dz, off: down.off } }; }
  home(); return out;
};
window.hov=(w,k)=>{const g=__game,L=[]; for(let i=0;i<g.walk.length;i++) if(g.walk[i]&&Math.abs(g.hz[i]-w)<0.12) L.push(i); const i=L[(L.length*k)|0]; g.put(g.det,g.cellAt(i)); g.det.path=[]; g.simulate(2); return [g.det.x,g.det.y|0,g.det.z,g.cellAt(i).hidden]};
window.stand=id=>{const g=__game,h=id==='npc'?g.npcSpot:g.hotspots.find(h=>h.id===id); g.put(g.det,h.standCell); g.det.path=[]; g.det.dir=2; g.simulate(1.5); return id};
if(window.BossIntro) BossIntro.has=()=>true;
// clicks: does a click on a visible piece of floor choose that piece? do click boxes reach their own target, and how far apart are they?
window.clicktest = function () {
  const g = __game, N = g.walk.length, out = { floors: {}, boxes: [], pairs: [] };
  for (let i = 0; i < N; i += 7) { if (!g.walk[i]) continue; const c = g.cellAt(i); if (c.hidden) continue; const k = c.z.toFixed(0), o = out.floors[k] ||= [0, 0]; o[1]++; const r = g.nearestWalkable(c.x, c.y); if (r && Math.abs(r.z - c.z) < 0.35) o[0]++; }
  const all = [...g.hotspots, g.npcSpot];
  for (const h of all) { const a = h.actor, x = a ? a.x : h.x, y = a ? a.y - g.FPS * 0.45 : h.y, r = g.hit(x, y); out.boxes.push([h.id, r ? r.id : null, r === h || (r && r.actor && r.actor === a)]); }
  const scale = 1366 / 1920;
  for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) { const p = all[i], q = all[j], P = h => h.actor ? [h.actor.x, h.actor.y - g.FPS * 0.45] : [h.x, h.y], a = P(p), b = P(q), d = Math.hypot(a[0] - b[0], a[1] - b[1]) * scale; if (d < 60) out.pairs.push([p.id, q.id, Math.round(d)]); }
  return out;
};
window.marktest = () => { const g = __game; return g.hotspots.filter(h => !h.actor && !h.egg && !/exit|door|kitchen/.test(h.id)).map(h => { const r = g.hit(h.x, h.y - h.r - 40); return [h.id, r && r.id]; }).filter(a => a[0] !== a[1]); };
