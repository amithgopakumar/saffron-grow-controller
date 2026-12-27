#!/usr/bin/env python3
"""Check the exported fabrication files, not the editor: test netlist, drill files, placement list.   python3 check_fab.py"""
import csv, io, json, math, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..'); sys.dont_write_bytecode = True
import netlist as N
F = HERE + '/fab/Saffron_Grow_Controller_v2_'; L = json.load(open(HERE + '/layout.json')); R = json.load(open(HERE + '/board.json')); M = .0254; bad = []
def res(ok, t): print('PASS' if ok else 'FAIL', t); ok or bad.append(t)


# test netlist (IPC-D-356A): which pad is on which net, read by position-free name
alias = {}; got = {}
for line in open(F + 'ipc356.ipc'):
    m = re.match(r'C\s+(\S+) replaces (.+)', line)
    if m: alias[m[1]] = m[2].strip()
    if line[:3] in ('317', '327'):
        net, ref, pin = line[3:17].strip(), line[20:26].strip(), line[27:31].strip()
        if ref and ref != 'VIA': got.setdefault((ref, alias.get(pin, pin)), set()).add(alias.get(net, net))
want = {(r, str(n)): x for r, p in N.PARTS.items() for n, x in p['pins'].items()}
miss = sorted(k for k in want if k not in got); a, b = {}, {}
for k, x in want.items():
    if k in got and x != N.NC:
        for g in got[k]: a.setdefault(x, set()).add(g); b.setdefault(g, set()).add(x)
split = [(k, v) for k, v in a.items() if len(v) > 1]; joined = [(k, v) for k, v in b.items() if len(v) > 1]
res(not miss and not split and not joined, f'test netlist: {len([k for k in want if k in got])} of {len(want)} pins, {len(a)} nets, same as netlist.py {miss[:8]} {split[:3]} {joined[:3]}')

# drills
z = zipfile.ZipFile(F + 'gerber.zip')
def drill(name):
    tools, t, out = {}, None, []
    for l in z.read(name).decode().splitlines():
        if m := re.match(r'T(\d+)C([\d.]+)', l): tools[m[1]] = float(m[2])
        elif m := re.match(r'T(\d+)$', l): t = tools[m[1]]
        elif m := re.match(r'X([-\d.]+)Y([-\d.]+)(?:G85X([-\d.]+)Y([-\d.]+))?', l): out.append((float(m[1]), float(m[2]), t, (float(m[3]), float(m[4])) if m[3] else None))
    return out
pth, npth = drill('Drill_PTH_Through.DRL'), drill('Drill_NPTH_Through.DRL'); holes = [(p[2], p[3]) for ps in L['pads'].values() for p in ps if p[7]] + [(v[1] * M, v[2] * M) for v in R['vias']]
lost = [h for h in holes if not any(math.hypot(h[0] - (p[0] + (p[3] or p)[0]) / 2, h[1] - (p[1] + (p[3] or p)[1]) / 2) < .05 for p in pth)]
res(len(pth) == len(holes) and not lost, f'plated holes: {len(pth)} drilled, {len(holes)} on the board, {sum(1 for p in pth if p[3])} slots; sizes {sorted({round(p[2], 2) for p in pth})}')
res(len(npth) == 4, f'unplated holes: {[(round(x, 1), round(y, 1), d) for x, y, d, _ in npth]} (two pegs each for the USB and memory card sockets)')
near = (9, '')
for x, y, d, _ in npth:
    for n, l, x0, y0, x1, y1, w, i in R['lines']:
        if not n: continue
        ax, ay, bx, by = x0 * M, y0 * M, x1 * M, y1 * M; q = (bx - ax) ** 2 + (by - ay) ** 2; u = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / q)) if q else 0
        near = min(near, (math.hypot(ax + u * (bx - ax) - x, ay + u * (by - ay) - y) - w * M / 2 - d / 2, 'track ' + n))
    for n, vx, vy, h, dd, i in R['vias']: near = min(near, (math.hypot(vx * M - x, vy * M - y) - dd * M / 2 - d / 2, 'via ' + n))
res(near[0] >= .2, f'copper to unplated holes: nearest {near[0]:.2f} mm ({near[1]}), limit 0.2')
names = set(z.namelist()); need = ['GTL', 'G1', 'G2', 'GBL', 'GTS', 'GBS', 'GTO', 'GTP', 'GKO']; res(all(any(n.endswith('.' + e) for n in names) for e in need), f'Gerber layers: {" ".join(need)}')

# placement list
rows = list(csv.DictReader(io.StringIO(open(F + 'pick_and_place.csv', encoding='utf-16').read()), delimiter='\t')); pos = {r['Designator']: r for r in rows}
off = [r for r, p in L['parts'].items() if r not in pos or math.hypot(float(pos[r]['Mid X'][:-2]) - p['x'], float(pos[r]['Mid Y'][:-2]) - p['y']) > 3 or (float(pos[r]['Rotation']) - p['r']) % 360]
res(set(pos) == set(N.PARTS) and not off, f'placement list: {len(pos)} parts, all on the top side: {all(r["Layer"] == "T" for r in rows)} {off[:9]}')
print(f'{len(bad)} FAILED' if bad else 'all checks passed'); sys.exit(bool(bad))
