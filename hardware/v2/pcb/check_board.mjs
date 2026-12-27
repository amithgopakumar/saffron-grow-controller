#!/usr/bin/env node
// Independent check of the finished board, made from the copper EasyEDA stored (board.json) and not from its own rule check.
//   node check_board.mjs [--quick]  pins against ../netlist.py, one connected piece per net, gaps, holes, antenna area, 12 V copper
import fs from 'fs'; import os from 'os'; import { execFileSync, execFile } from 'child_process'; import path from 'path'; import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), rd = f => JSON.parse(fs.readFileSync(path.join(HERE, f)));
const R = rd('board.json'), L = rd('layout.json'), MIL = .0254, say = (...a) => { if (process.argv[2] !== '--solve' || /copper loss/.test(a.join(' '))) console.log(...a); }; let fails = 0; const res = (ok, t) => { if (process.argv[2] === '--solve' && !/copper loss/.test(t)) return; if (!ok) fails++; say(ok ? 'PASS' : 'FAIL', t); };
const WANT = JSON.parse(execFileSync('python3', ['-c', 'import json,sys; sys.path.insert(0,sys.argv[1]); import netlist as N; print(json.dumps({r:{str(k):v for k,v in p["pins"].items()} for r,p in N.PARTS.items()}))', path.join(HERE, '..')]));

// ---- 1. pins
{ const m = {}, back = {}; let n = 0, bad = [];
  for (const [r, ps] of Object.entries(R.pads)) for (const [num, net] of ps) { n++; let w = WANT[r]?.[num]; if (w === 'NC') w = ''; if (w === undefined) { bad.push(`${r}.${num} is not in the netlist`); continue; }
    const g = net || ''; (m[w] ??= new Set()).add(g); (back[g] ??= new Set()).add(w); }
  for (const [w, s] of Object.entries(m)) if (s.size > 1) bad.push(`${w} is split into ${[...s]}`); for (const [g, s] of Object.entries(back)) if (s.size > 1) bad.push(`${g} joins ${[...s]}`);
  for (const r of Object.keys(WANT)) if (!R.pads[r]) bad.push(`${r} is missing`); else for (const k of Object.keys(WANT[r])) if (!R.pads[r].some(p => String(p[0]) === k)) bad.push(`${r}.${k} has no pad`);
  res(!bad.length, `pins: ${n} pads on ${Object.keys(R.pads).length} parts, ${Object.keys(m).length - 1} nets, same as netlist.py ${bad.slice(0, 10).join('; ')}`); }

// ---- shapes: {name, net, layers, r, loops:[[x,y]..], solid, hole}
const ALL = [1, 15, 16, 2], items = [];
function loop(a, k) { const p = [[a[0] * k, a[1] * k]]; let i = 2, mode = 'L';
  while (i < a.length) { if (typeof a[i] === 'string') { mode = a[i++]; continue; }
    if (mode === 'L') { p.push([a[i] * k, a[i + 1] * k]); i += 2; }
    else if (mode === 'ARC' || mode === 'CARC') { const an = a[i] * Math.PI / 180, x = a[i + 1] * k, y = a[i + 2] * k, [x0, y0] = p.at(-1), dx = x - x0, dy = y - y0, c = Math.hypot(dx, dy); i += 3;
      if (c > 1e-6) { const h = 1 / Math.tan(an / 2) / 2, cx = (x0 + x) / 2 - dy * h, cy = (y0 + y) / 2 + dx * h, rr = Math.hypot(x0 - cx, y0 - cy), s = Math.atan2(y0 - cy, x0 - cx), n = Math.max(2, Math.ceil(Math.abs(an) / .2)); for (let j = 1; j <= n; j++) p.push([cx + rr * Math.cos(s + an * j / n), cy + rr * Math.sin(s + an * j / n)]); } }
    else throw new Error('unknown outline code ' + mode); }
  return p; }
const add = o => { const p = o.loops.flat(); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of p) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); } o.bb = [x0 - o.r, y0 - o.r, x1 + o.r, y1 + o.r]; o.id = items.length; items.push(o); return o; };
const NET = {}; for (const [r, ps] of Object.entries(R.pads)) for (const [n, net] of ps) NET[r + '.' + n] = net;
let moved = 0;
for (const [r, ps] of Object.entries(L.pads)) { const live = (R.pads[r] || []).slice();
  for (const [n, , x, y, w, h, k, hole] of ps) { const i = live.findIndex(q => String(q[0]) === String(n) && Math.hypot(q[2] * MIL - x, q[3] * MIL - y) < .02); if (r[0] !== 'H' || i >= 0) { if (i < 0) { moved++; continue; } live.splice(i, 1); }
    const hw = w / 2, hh = h / 2, round = k === 'ELLIPSE', e = k === 'OVAL' ? Math.min(hw, hh) : 0; add({ kind: 'pad', name: r + '.' + n, net: NET[r + '.' + n] || (r[0] === 'H' && r !== 'H' ? 'GND' : ''), layers: hole ? ALL : [1], r: round ? hw : e, solid: !round && !e, loops: [round ? [[x, y]] : e ? [[x - hw + e, y - hh + e], [x + hw - e, y + hh - e]] : [[x - hw, y - hh], [x + hw, y - hh], [x + hw, y + hh], [x - hw, y + hh]]], hole: hole ? [x, y, hole] : null, slot: e && hole ? [[x - hw + e, y], [x + hw - e, y]] : null, w, h }); } }
for (const [n, [net, x, y]] of Object.entries(L.testpads)) add({ kind: 'pad', name: n, net, layers: [1], r: .75, solid: false, loops: [[[x, y]]] });
for (const [net, l, x0, y0, x1, y1, w] of R.lines) if (net || ALL.includes(l)) add({ kind: 'track', name: `track ${net}`, net, layers: [l], r: w * MIL / 2, loops: [[[x0 * MIL, y0 * MIL], [x1 * MIL, y1 * MIL]]] });
for (const [net, x, y, h, d] of R.vias) add({ kind: 'via', name: `via ${net}`, net, layers: ALL, r: d * MIL / 2, loops: [[[x * MIL, y * MIL]]], hole: [x * MIL, y * MIL, h * MIL] });
for (const [net, l, src] of R.fills) add({ kind: 'fill', name: `fill ${net}`, net, layers: [l], r: 0, solid: true, loops: (Array.isArray(src[0]) ? src : [src]).map(s => loop(s, MIL)) });
for (const p of R.poured) for (const f of p.PourFills) add({ kind: f.fill ? 'pour' : 'spoke', name: `${p.Net} area on layer ${p.Layer}`, net: p.Net, layers: [p.Layer], r: f.lineWidth * .254 / 2, solid: f.fill, loops: f.path.complexPolygon.map(s => loop(s, .254)) });
res(!moved, `pads are where the layout puts them (${moved} elsewhere)`);

const CHILD = process.argv[2] === '--solve'; if (CHILD) items.quiet = true;
// ---- distances with a grid of edges
const edges = [], G = 1; for (const o of items) for (const lp of o.loops) { const n = lp.length; if (n === 1) edges.push([o, lp[0], lp[0]]); else for (let i = 0; i < (o.solid ? n : n - 1); i++) edges.push([o, lp[i], lp[(i + 1) % n]]); }
const ptSeg = (p, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy, u = l ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l)) : 0; return Math.hypot(a[0] + u * dx - p[0], a[1] + u * dy - p[1]); };
const cr = (o, p, q) => (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0]);
const segSeg = (a, b, c, d) => (a !== b && c !== d && cr(a, b, c) * cr(a, b, d) < 0 && cr(c, d, a) * cr(c, d, b) < 0) ? 0 : Math.min(ptSeg(a, c, d), ptSeg(b, c, d), ptSeg(c, a, b), ptSeg(d, a, b));
const inside = (p, o) => { let c = false; for (const lp of o.loops) for (let i = 0, j = lp.length - 1; i < lp.length; j = i++) { const a = lp[i], b = lp[j]; if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; };
const grid = new Map(), REACH = .3; edges.forEach((e, k) => { const o = e[0], m = o.r + REACH / 2; const x0 = Math.floor((Math.min(e[1][0], e[2][0]) - m) / G), x1 = Math.floor((Math.max(e[1][0], e[2][0]) + m) / G), y0 = Math.floor((Math.min(e[1][1], e[2][1]) - m) / G), y1 = Math.floor((Math.max(e[1][1], e[2][1]) + m) / G);
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (const l of o.layers) { const key = l * 1e6 + (x + 50) * 1000 + y + 50; let g = grid.get(key); if (!g) grid.set(key, g = []); g.push(k); } });
const best = new Map(); const pk = (a, b) => a.id < b.id ? a.id * 1e5 + b.id : b.id * 1e5 + a.id;
if (!CHILD) for (const g of grid.values()) for (let i = 0; i < g.length; i++) for (let j = 0; j < i; j++) { const A = edges[g[i]], B = edges[g[j]]; if (A[0] === B[0]) continue; const d = segSeg(A[1], A[2], B[1], B[2]) - A[0].r - B[0].r; if (d > REACH) continue; const k = pk(A[0], B[0]); if (!(best.get(k) <= d)) best.set(k, d); }
const solids = items.filter(o => o.solid); if (!CHILD) for (const s of solids) for (const o of items) { if (o === s || !o.layers.some(l => s.layers.includes(l))) continue; const p = o.loops[0][0]; if (p[0] < s.bb[0] || p[0] > s.bb[2] || p[1] < s.bb[1] || p[1] > s.bb[3]) continue; if (inside(p, s)) best.set(pk(o, s), -1); }

// ---- 2. one piece per net, no loose copper
const par = items.map((_, i) => i), root = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; };
const gaps = {}; const close = [];
for (const [k, d] of best) { const a = items[Math.floor(k / 1e5)], b = items[k % 1e5]; if (a.net && a.net === b.net) { if (d <= 1e-4) par[root(a.id)] = root(b.id); } else { if (a.kind === 'pad' && b.kind === 'pad' && a.name.split('.')[0] === b.name.split('.')[0]) continue; const t = [a.kind, b.kind].sort().join(' to '); if (!(gaps[t]?.[0] <= d)) gaps[t] = [d, a, b]; if (d < .1775) close.push([d.toFixed(3), a.name, b.name, a.loops[0][0].map(v => +v.toFixed(2)).join(',')]); } }
{ const g = {}; for (const o of items) if (o.kind === 'pad' && o.net) ((g[o.net] ??= {})[root(o.id)] ??= []).push(o.name); const open = Object.entries(g).filter(([, v]) => Object.keys(v).length > 1);
  res(!open.length, `connections: ${Object.keys(g).length} nets, each one connected piece of copper ${open.map(([n, v]) => n + ': ' + Object.values(v).map(q => q.slice(0, 4).join('+')).join(' | ')).slice(0, 6).join('; ')}`);
  const used = new Set(items.filter(o => o.kind === 'pad').map(o => root(o.id))); const loose = items.filter(o => !used.has(root(o.id))); res(!loose.length, `loose copper joined to no pad: ${loose.length} ${loose.slice(0, 8).map(o => o.name + '@' + o.loops[0][0].map(v => v.toFixed(1))).join('; ')}`); }

// ---- 3. gaps, edge, antenna, holes
res(!close.length, `gaps between nets: smallest ${Math.min(...Object.values(gaps).map(g => g[0])).toFixed(3)} mm, limit 0.178 ${close.slice(0, 8).map(c => c.join(' ')).join('; ')}`); for (const [t, [d]] of Object.entries(gaps).sort((a, b) => a[1][0] - b[1][0])) say(`       ${t}: ${d.toFixed(3)} mm`);
{ const W = L.W, H = L.H, RR = 2, out = []; let m = 9; const toEdge = (x, y) => { const dx = Math.max(RR - x, x - W + RR, 0), dy = Math.max(RR - y, y - H + RR, 0); return dx && dy ? RR - Math.hypot(dx, dy) : Math.min(x, y, W - x, H - y); };
  for (const o of items) { if (/^(J2|J8|J10|U3)\./.test(o.name)) continue; for (const lp of o.loops) for (const [x, y] of lp) { const d = toEdge(x, y) - o.r; if (d < m) m = d; if (d < .295) out.push(o.name); } } res(!out.length, `copper to board edge: smallest ${m.toFixed(2)} mm, limit 0.3 ${[...new Set(out)].slice(0, 5)}`);
  const K = L.keepout, zone = { loops: [[[K[0], K[1]], [K[2], K[1]], [K[2], K[3]], [K[0], K[3]]]] }, z = zone.loops[0]; let near = 9; const hit = [];
  for (const o of items) { if (o.name.startsWith('U3.')) continue; let d = inside(o.loops[0][0], zone) || o.solid && inside([(K[0] + K[2]) / 2, (K[1] + K[3]) / 2], o) ? -1 : 9; for (const lp of o.loops) for (let i = 0; i < Math.max(1, o.solid ? lp.length : lp.length - 1); i++) for (let j = 0; j < 4; j++) d = Math.min(d, segSeg(lp[i], lp.length === 1 ? lp[0] : lp[(i + 1) % lp.length], z[j], z[(j + 1) % 4]) - o.r); near = Math.min(near, d); if (d < 0) hit.push(o.name); }
  res(!hit.length, `antenna area x ${K[0]}-${K[2]}, y above ${K[1]}: no copper on any layer, nearest ${near.toFixed(2)} mm ${hit.slice(0, 5)}`); }
{ const h = items.filter(o => o.hole).map(o => [...o.hole, o]), at = q => q[3].slot || [[q[0], q[1]], [q[0], q[1]]]; let m = 9, bad = []; for (let i = 0; i < h.length; i++) for (let j = 0; j < i; j++) { if (Math.hypot(h[i][0] - h[j][0], h[i][1] - h[j][1]) > 6) continue; const d = segSeg(...at(h[i]), ...at(h[j])) - (h[i][2] + h[j][2]) / 2; if (d < m) m = d; if (d < .3) bad.push(h[i][3].name + ' / ' + h[j][3].name); } res(!bad.length, `holes: ${h.length}, smallest wall between two ${m.toFixed(2)} mm, limit 0.3 ${bad.slice(0, 5)}`);
  const smd = items.filter(o => o.kind === 'pad' && !o.hole); const inpad = {}; for (const v of items.filter(o => o.kind === 'via')) for (const p of smd) if ((best.get(pk(v, p)) ?? 9) < 0) (inpad[p.name] = (inpad[p.name] || 0) + 1); say('note  vias inside solder pads:', JSON.stringify(inpad)); }

// ---- 4. the 12 V copper: solve the real shapes for voltage drop
const P = .25, NX = Math.round(L.W / P), NY = Math.round(L.H / P), RHO = 1.72e-5 * 1.2, TH = { 1: .035, 2: .035, 15: .0152, 16: .0152 };     // ohm mm at about 75 C; 1 oz outside, 0.5 oz (15.2 um) inside
const cells = {}; function raster(net) { if (cells[net]) return cells[net]; const M = ALL.map(() => new Uint8Array(NX * NY));
  for (const o of items) { if (o.net !== net) continue; const x0 = Math.max(0, Math.floor(o.bb[0] / P - .5)), x1 = Math.min(NX - 1, Math.ceil(o.bb[2] / P)), y0 = Math.max(0, Math.floor(o.bb[1] / P - .5)), y1 = Math.min(NY - 1, Math.ceil(o.bb[3] / P));
    for (let y = y0; y <= y1; y++) { const cy = (y + .5) * P; if (o.solid) { const xs = []; for (const lp of o.loops) for (let i = 0, j = lp.length - 1; i < lp.length; j = i++) { const a = lp[i], b = lp[j]; if ((a[1] > cy) !== (b[1] > cy)) xs.push((b[0] - a[0]) * (cy - a[1]) / (b[1] - a[1]) + a[0]); } xs.sort((a, b) => a - b); for (let i = 0; i + 1 < xs.length; i += 2) for (let x = Math.max(0, Math.ceil(xs[i] / P - .5)); x < NX && (x + .5) * P < xs[i + 1]; x++) for (const l of o.layers) M[ALL.indexOf(l)][y * NX + x] = 1; }
      else for (let x = x0; x <= x1; x++) { const c = [(x + .5) * P, cy]; for (const lp of o.loops) { let hit = lp.length === 1 && Math.hypot(c[0] - lp[0][0], c[1] - lp[0][1]) <= o.r; for (let i = 0; !hit && i + 1 < lp.length; i++) hit = ptSeg(c, lp[i], lp[i + 1]) <= o.r; if (hit) for (const l of o.layers) M[ALL.indexOf(l)][y * NX + x] = 1; } } } }
  return cells[net] = M; }
function solve(title, net, feed, loads, limit) { const M = raster(net), id = new Int32Array(4 * NX * NY).fill(-1), node = []; for (let l = 0; l < 4; l++) for (let i = 0; i < NX * NY; i++) if (M[l][i]) { id[l * NX * NY + i] = node.length; node.push(l * NX * NY + i); }
  const n = node.length, ea = [], eb = [], eg = [], tag = []; const link = (a, b, g, t) => { ea.push(a); eb.push(b); eg.push(g); tag.push(t); };
  for (let k = 0; k < n; k++) { const l = Math.floor(node[k] / (NX * NY)), i = node[k] % (NX * NY), g = TH[ALL[l]] / RHO; if (i % NX < NX - 1 && id[node[k] + 1] >= 0) link(k, id[node[k] + 1], g, 0); if (i < NX * (NY - 1) && id[node[k] + NX] >= 0) link(k, id[node[k] + NX], g, 0); }
  const DZ = [.21, 1.07, .21]; const V = items.filter(o => o.net === net && o.hole);           // 4-layer 1.6 mm build-up: 0.21 / 1.07 / 0.21 mm between layers
  V.forEach((o, vi) => { const i = Math.floor(o.hole[1] / P) * NX + Math.floor(o.hole[0] / P), wall = Math.PI * o.hole[2] * .02; for (let l = 0; l < 3; l++) { const a = id[l * NX * NY + i], b = id[(l + 1) * NX * NY + i]; if (a >= 0 && b >= 0) link(a, b, wall / (RHO * DZ[l]), vi + 1); } });
  const f = new Float64Array(n), padCells = nm => { const c = []; for (const o of items) if (o.kind === 'pad' && o.name === nm && o.net === net) for (const ly of o.layers) { const l = ALL.indexOf(ly); for (let y = Math.floor(o.bb[1] / P); y <= o.bb[3] / P; y++) for (let x = Math.floor(o.bb[0] / P); x <= o.bb[2] / P; x++) { const q = id[l * NX * NY + y * NX + x]; if (q >= 0 && (o.solid || Math.hypot((x + .5) * P - o.loops[0][0][0], (y + .5) * P - o.loops[0][0][1]) <= o.r)) c.push(q); } } if (!c.length) throw new Error('no copper at ' + nm); return c; };
  const gnd = new Uint8Array(n); for (const nm of feed) for (const c of padCells(nm)) gnd[c] = 1; let tot = 0; const at = loads.map(([nm, I]) => { const c = nm.split('+').flatMap(padCells); tot += I; for (const q of c) f[q] += I / c.length; return [nm, I, c]; });
  const m = ea.length, A = Int32Array.from(ea), B = Int32Array.from(eb), Gv = Float64Array.from(eg), D = new Float64Array(n); for (let e = 0; e < m; e++) { D[A[e]] += Gv[e]; D[B[e]] += Gv[e]; } for (let i = 0; i < n; i++) if (!D[i]) D[i] = 1;
  const x = new Float64Array(n), r = new Float64Array(n), z = new Float64Array(n), p = new Float64Array(n), q = new Float64Array(n); let rz = 0, r0; for (let i = 0; i < n; i++) if (!gnd[i]) { r[i] = f[i]; z[i] = r[i] / D[i]; p[i] = z[i]; rz += r[i] * z[i]; } r0 = rz; let it = 0;
  for (; it < 6000 && rz > r0 * 1e-12; it++) { q.fill(0); for (let e = 0; e < m; e++) { const c = Gv[e] * (p[A[e]] - p[B[e]]); q[A[e]] += c; q[B[e]] -= c; } let pq = 0; for (let i = 0; i < n; i++) { if (gnd[i]) q[i] = 0; pq += p[i] * q[i]; } const al = rz / pq; let nz = 0; for (let i = 0; i < n; i++) if (!gnd[i]) { x[i] += al * p[i]; r[i] -= al * q[i]; z[i] = r[i] / D[i]; nz += r[i] * z[i]; } const be = nz / rz; rz = nz; for (let i = 0; i < n; i++) if (!gnd[i]) p[i] = z[i] + be * p[i]; }
  let W = 0, vm = 0, dens = []; const viaI = new Float64Array(V.length + 1); for (let e = 0; e < m; e++) { const I = Gv[e] * (x[A[e]] - x[B[e]]); W += I * I / Gv[e]; if (tag[e]) { if (V[tag[e] - 1].kind === 'via') vm = Math.max(vm, Math.abs(I)); } else if (node[A[e]] < NX * NY || node[A[e]] >= 3 * NX * NY) dens.push(Math.abs(I) / P); }
  const drop = at.map(([nm, I, c]) => [nm, I, c.reduce((s, k) => s + x[k], 0) / c.length * 1000]); const worst = Math.max(...drop.map(d => d[2])); dens.sort((a, b) => a - b);
  res(worst <= limit, `${title}: ${drop.map(d => `${d[0].split('+')[0]} ${d[1]} A ${d[2].toFixed(1)} mV`).join(', ')}; copper loss ${W.toFixed(2)} W, busiest via ${vm.toFixed(2)} A, outer copper ${(dens[Math.floor(dens.length * .999)] || 0).toFixed(1)} A per mm at the tightest 0.1 %`); return x; }
const JOB = process.argv[2] === '--solve' ? +process.argv[3] : -1, jobs = [], solveLater = (...a) => jobs.push(a);
const nets = r => R.pads[r].map(p => [p[0], p[1]]), pins = (r, net) => [...new Set(nets(r).filter(p => p[1] === net).map(p => `${r}.${p[0]}`))];
say('\n12 V copper, 1 oz outside and 0.5 oz inside, copper at about 75 C (calculated, not measured)');
solveLater('input terminal to main fuse', 'VIN_RAW', pins('J1', 'VIN_RAW'), [[pins('F1', 'VIN_RAW').join('+'), 10]], 60);
solveLater('main fuse to reverse-polarity MOSFET', 'VIN_FUSED', pins('F1', 'VIN_FUSED'), [[pins('Q7', 'VIN_FUSED').join('+'), 10]], 60);
solveLater('12 V bus, 5 A each to the heater and light fuses', 'V12', pins('Q7', 'V12'), [[pins('F2', 'V12').join('+'), 5], [pins('F5', 'V12').join('+'), 5]], 60);
solveLater('heater fuse to cut-out terminal', 'HEAT_FUSED', pins('F2', 'HEAT_FUSED'), [[pins('J17', 'HEAT_FUSED').join('+'), 5]], 60);
solveLater('cut-out terminal to heater terminal', 'V12_HEAT', pins('J17', 'V12_HEAT'), [[pins('J11', 'V12_HEAT').join('+'), 5]], 60);
['HEAT', 'FAN', 'MIST', 'LIGHT'].forEach((c, i) => { if (i) solveLater(`${c.toLowerCase()} fuse to terminal`, 'V12_' + c, pins('F' + (i + 2), 'V12_' + c), [[pins('J1' + (i + 1), 'V12_' + c).join('+'), 5]], 60); solveLater(`${c.toLowerCase()} terminal to MOSFET`, `OUT${i + 1}`, pins('J1' + (i + 1), `OUT${i + 1}`), [[pins('Q' + (i + 1), `OUT${i + 1}`).join('+'), 5]], 60); });
solveLater('ground return, 5 A each from the heater and light MOSFETs', 'GND', pins('J1', 'GND'), [[pins('Q1', 'GND').join('+'), 5], [pins('Q4', 'GND').join('+'), 5]], 60);
solveLater('ground return, 2.5 A from each output', 'GND', pins('J1', 'GND'), [1, 2, 3, 4].map(i => [pins('Q' + i, 'GND').join('+'), 2.5]), 60);
solveLater('charger output to 3.3 V regulator and display supply', 'VSYS', pins('U5', 'VSYS'), [[pins('U2', 'VSYS').join('+'), .8], [pins('L2', 'VSYS').join('+'), 1]], 60);
solveLater('5 V to charger and relay connector', '5V_IN', pins('D7', '5V_IN'), [[pins('U5', '5V_IN').join('+'), 1.5], [pins('J15', '5V_IN').join('+'), .3]], 60);
solveLater('USB power', 'VBUS', pins('J2', 'VBUS'), [[pins('Q8', 'VBUS').join('+'), 1.5]], 100);
if (process.argv[2] === '--quick') jobs.length = 0;                                                // everything but the voltage-drop part
if (JOB >= 0) { fails = 0; solve(...jobs[JOB]); process.exit(fails ? 1 : 0); }
{ let next = 0; const out = []; await Promise.all(Array.from({ length: Math.max(2, Math.min(6, os.cpus().length - 2)) }, async () => { while (next < jobs.length) { const j = next++; await new Promise(ok => execFile(process.execPath, [fileURLToPath(import.meta.url), '--solve', j], (e, so) => { out[j] = so.trim(); if (e) fails++; ok(); })); } })); out.forEach(t => say(t)); }
say(fails ? `\n${fails} FAILED` : '\nall checks passed'); process.exit(fails ? 1 : 0);
