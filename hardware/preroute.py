#!/usr/bin/env python3
"""Draw the high-current tracks before the autorouter runs (top layer), as wide as the space allows.

The EasyEDA ultra-fast router lays every track at the default 10 mil whatever the net rules say,
so the 12 V input, the 12 V bus to the four output terminals, the switched outputs and the
buck converter loop are routed here with a small grid A* search, then stitched to the
ground plane with vias. Units: mil. Reads pads.json (pad shapes read back from EasyEDA) and
usb_fanout.json; writes pre.json: lines [net, layer, x1, y1, x2, y2, w], vias [net, x, y, hole, dia].
"""
import json, math, heapq

PADS = json.load(open('pads.json'))
L = json.load(open('layout.json'))
FAN = json.load(open('usb_fanout.json'))
W, H = L['W'], L['H']
S = 5                      # grid step
CLR = 7.0                  # copper-to-copper gap kept (the board rule is 6)
LV = [60, 50, 40, 32, 24, 20, 16, 12, 10]
VIA_D, VIA_HOLE = 24, 12

pads = []
for ref, ps in PADS.items():
    for num, net, x, y, rot, layer, shape, hole in ps:
        kind = shape[0]
        if kind == 'POLYGON':
            nums = [v for v in shape[1] if isinstance(v, (int, float))]
            xs, ys = nums[0::2], nums[1::2]
            w, h, x, y, a = max(xs) - min(xs), max(ys) - min(ys), (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, 0
        else:
            w, h, a = shape[1], shape[2], math.radians(rot or 0)
        pads.append(dict(id=f'{ref}.{num}', net=net, x=x, y=y, w=w, h=h, a=a, round=kind == 'ELLIPSE', top=layer in (1, 12)))

# the USB-C fan-out ends in vias: give the router a pad-like target at each one
for i, (net, x, y, hole, dia) in enumerate(FAN['vias']):
    pads.append(dict(id=f'FANV{i}', net=net, x=x, y=y, w=dia, h=dia, a=0, round=True, top=True))

def find_pad(pid):
    return next(p for p in pads if p['id'] == pid)

def dpad(p, x, y):
    """signed distance from a point to the pad's copper (negative inside)"""
    if p['round']:
        return math.hypot(x - p['x'], y - p['y']) - p['w'] / 2
    c, s = math.cos(-p['a']), math.sin(-p['a'])
    dx, dy = x - p['x'], y - p['y']
    u, v = abs(dx * c - dy * s) - p['w'] / 2, abs(dx * s + dy * c) - p['h'] / 2
    return math.hypot(max(u, 0), max(v, 0)) if u > 0 or v > 0 else max(u, v)

def dseg(x, y, l):
    ax, ay, bx, by = l
    q = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0 if q == 0 else max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / q))
    return math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y)

lines = [l for l in FAN['lines']]          # [net, layer, x1, y1, x2, y2, w]
vias = [v for v in FAN['vias']]            # [net, x, y, hole, dia]
KEEP = [L['keepout'], (590, 2502, 1010, H)]   # antenna, USB shell

def clear(net, x, y, near):
    """half of the widest track (minus the gap) that fits at this point"""
    c = min(x, y, W - x, H - y) - 25
    for p in near[0]:
        c = min(c, dpad(p, x, y) - CLR)
    for l in near[1]:
        c = min(c, dseg(x, y, l[2:6]) - l[6] / 2 - CLR)
    for v in near[2]:
        c = min(c, math.hypot(v[1] - x, v[2] - y) - v[4] / 2 - CLR)
    for hx, hy, r in L['holes']:
        c = min(c, math.hypot(hx - x, hy - y) - r - 12)
    for k in KEEP:
        if k[0] - 10 <= x <= k[2] + 10 and k[1] - 10 <= y <= k[3] + 10:
            c = -1
    return c

def route(net, a, b, maxw=60, margin=300):
    A, B = find_pad(a), find_pad(b)
    assert A['net'] == B['net'] == net, (net, a, b, A['net'], B['net'])
    x0, x1 = min(A['x'], B['x']) - margin, max(A['x'], B['x']) + margin
    y0, y1 = min(A['y'], B['y']) - margin, max(A['y'], B['y']) + margin
    near = ([p for p in pads if p['net'] != net and p['top'] and x0 - 150 < p['x'] < x1 + 150 and y0 - 150 < p['y'] < y1 + 150],
            [l for l in lines if l[0] != net and l[1] == 1], [v for v in vias if v[0] != net])
    memo = {}
    def width(i, j):
        if (i, j) not in memo:
            x, y = A['x'] + i * S, A['y'] + j * S
            c = 2 * clear(net, x, y, near) if x0 <= x <= x1 and y0 <= y <= y1 else -1
            memo[i, j] = next((v for v in LV if v <= maxw and v <= c), 0)
        return memo[i, j]
    goal = lambda i, j: dpad(B, A['x'] + i * S, A['y'] + j * S) <= -min(B['w'], B['h']) * .3
    start_inside = lambda i, j: dpad(A, A['x'] + i * S, A['y'] + j * S) <= 0
    g = {(0, 0, 0): 0}; prev = {}; q = [(0, 0, 0, 0)]; end = None
    while q:
        f, i, j, dr = heapq.heappop(q); c = g[i, j, dr]
        if goal(i, j):
            end = (i, j, dr); break
        for k, (di, dj) in enumerate(((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)), 1):
            ni, nj = i + di, j + dj
            ww = width(ni, nj) or (12 if start_inside(ni, nj) and width(i, j) else 0)
            if not ww:
                continue
            nc = c + math.hypot(di, dj) * S * (1 + 40 / ww) + (0 if not dr or dr == k else 12)
            if nc < g.get((ni, nj, k), 1e9):
                g[ni, nj, k] = nc; prev[ni, nj, k] = (i, j, dr)
                heapq.heappush(q, (nc + math.hypot(A['x'] + ni * S - B['x'], A['y'] + nj * S - B['y']), ni, nj, k))
    if not end:
        print('NO PATH', net, a, b); return False
    path = [end]
    while path[-1] in prev:
        path.append(prev[path[-1]])
    pts = [(A['x'] + i * S, A['y'] + j * S, width(i, j) or 12) for i, j, _ in path[::-1]]
    pts.append((B['x'], B['y'], pts[-1][2]))
    seg = []
    for p, r in zip(pts, pts[1:]):
        if p[:2] == r[:2]:
            continue
        ww = min(p[2], r[2])
        if seg:
            o = seg[-1]; cr = (o[4] - o[2]) * (r[1] - p[1]) - (o[5] - o[3]) * (r[0] - p[0])
            if abs(cr) < 1e-6 and o[6] == ww:
                o[4], o[5] = r[0], r[1]; continue
        seg.append([net, 1, p[0], p[1], r[0], r[1], ww])
    lines.extend(seg)
    length = sum(math.hypot(o[4] - o[2], o[5] - o[3]) for o in seg)
    by_w = {w_: round(sum(math.hypot(o[4] - o[2], o[5] - o[3]) for o in seg if o[6] == w_)) for w_ in sorted({o[6] for o in seg})}
    print(f'{net:9} {a:7}->{b:7} {length:5.0f} mil  narrowest {min(o[6] for o in seg):2}  by width {by_w}')
    return True

def stitch(net, pid, n):
    """n vias beside a pad, each tied to it with a short wide track"""
    P = find_pad(pid); got = 0
    cand = sorted((math.hypot(dx, dy), dx, dy) for dx in range(-150, 151, 10) for dy in range(-150, 151, 10))
    for r, dx, dy in cand:
        x, y = P['x'] + dx, P['y'] + dy
        if dpad(P, x, y) < VIA_D / 2 + 4:
            continue
        near = ([p for p in pads if p['net'] != net and abs(p['x'] - x) < 300 and abs(p['y'] - y) < 300],
                [l for l in lines if l[0] != net], [v for v in vias if v[0] != net])
        if clear(net, x, y, near) < VIA_D / 2 + 1 or any(math.hypot(v[1] - x, v[2] - y) < VIA_D + 8 for v in vias):
            continue
        if any(dpad(p, x, y) < VIA_D / 2 + CLR for p in pads if p['net'] == net and p['id'] != pid):
            continue
        k = [(P['x'] + dx * t / 20, P['y'] + dy * t / 20) for t in range(21)]
        near_top = (near[0], [l for l in near[1] if l[1] == 1], near[2])
        c = min(2 * clear(net, a, b, near_top) for a, b in k)
        if c < 16:
            continue
        vias.append([net, x, y, VIA_HOLE, VIA_D]); lines.append([net, 1, P['x'], P['y'], x, y, min(30, int(c))]); got += 1
        if got == n:
            break
    print(f'vias {pid:7} {got} of {n}')

R = route
# switched outputs: terminal to MOSFET drain and to the flyback diode
for i, q in ((1, 'Q1'), (2, 'Q2'), (3, 'Q3'), (4, 'Q4')):
    R(f'OUT{i}', f'J1{i}.2', f'{q}.3', 60)
    R(f'OUT{i}', f'J1{i}.2', f'D1{i}.2', 40)
# 12 V in, through the fuse, along the bottom edge under the output pins
R('VIN_RAW', 'J1.1', 'F1.1', 60)
R('V12', 'J11.1', 'J12.1', 60); R('V12', 'J12.1', 'J13.1', 60); R('V12', 'J13.1', 'J14.1', 60)
for i in range(1, 5):
    R('V12', f'J1{i}.1', f'D1{i}.1', 40)
R('V12', 'F1.2', 'D14.1', 60, margin=450)
R('V12', 'F1.2', 'D1.1', 40); R('V12', 'F1.2', 'D2.2', 40)
# buck converter: reverse-polarity diode, input caps, switch node, output caps
R('VBUCK_IN', 'D2.1', 'C2.1', 40); R('VBUCK_IN', 'C2.1', 'C1.1', 40); R('VBUCK_IN', 'C1.1', 'C3.1', 30); R('VBUCK_IN', 'C3.1', 'U1.3', 30)
lines.append(['VBUCK_IN', 1, 3143.1, 1321.3, 3106.1, 1411.1, 10])   # EN tied to VIN under the chip body
R('SW5', 'U1.2', 'L1.1', 30)
R('5V', 'L1.2', 'C5.1', 40); R('5V', 'L1.2', 'C6.1', 40)
# 3.3 V first (LDO pin 2 and tab, output cap, up to the ESP32), then the 5 V trunk around it:
# buck to the LDO input, the USB diode, the display header and the relay header
R('3V3', 'U2.2', 'U2.4', 40); R('3V3', 'U2.4', 'C7.1', 40); R('3V3', 'U2.4', 'U3.2', 24, margin=400)
R('5V', 'C5.1', 'U2.3', 32, margin=400); R('5V', 'U2.3', 'D3.1', 24, margin=400); R('5V', 'D3.1', 'J9.1', 24, margin=400)
R('5V', 'J9.1', 'J15.1', 20, margin=350)
R('VBUS', 'FANV2', 'D3.2', 32)
# ground returns of the output stage, buck and input protection go straight down to the bottom plane
for pid, n in (('Q1.2', 2), ('Q2.2', 2), ('Q3.2', 2), ('Q4.2', 2), ('D1.2', 2), ('U1.1', 2), ('C1.2', 1), ('C2.2', 1), ('C3.2', 1), ('C5.2', 1), ('C6.2', 1), ('U2.1', 2), ('C7.2', 1)):
    stitch('GND', pid, n)
pre_lines = lines[len(FAN['lines']):]; pre_vias = vias[len(FAN['vias']):]
json.dump(dict(lines=lines, vias=vias), open('pre.json', 'w'))
print(len(pre_lines), 'power tracks', len(pre_vias), 'stitch vias (plus the USB fan-out)')
