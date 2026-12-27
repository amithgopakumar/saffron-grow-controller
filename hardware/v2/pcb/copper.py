#!/usr/bin/env python3
"""Copper drawn by hand: 12 V path, outputs, converters, battery, USB (mm). Everything else is autorouted.

    python3 copper.py     reads layout.json, checks every clearance, writes copper.json
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); L = json.load(open(os.path.join(HERE, 'layout.json'))); P = L['pads']; W, H = L['W'], L['H']
T, B, IN1, IN2 = 1, 2, 15, 16            # EasyEDA layer numbers: top, bottom, inner 1 (ground), inner 2 (3.3 V and 12 V)
CLR = .2                                 # smallest gap allowed between different nets
fills, tracks, vias = [], [], []


def pad(name):
    r, n = name.split('.'); return next(p for p in P[r] if p[0] == n)


def at(name): p = pad(name); return p[2], p[3]
def rect(net, x0, y0, x1, y1, layers=(T,)): [fills.append([net, l, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]) for l in layers]
def poly(net, pts, layers=(T,)): [fills.append([net, l, pts]) for l in layers]
def track(net, w, *pts, layer=T): pts = [at(p) if isinstance(p, str) else p for p in pts]; [tracks.append([net, layer, a, b, w]) for a, b in zip(pts, pts[1:])]
def via(net, *pts, hole=.3, dia=.6): [vias.append([net, x, y, hole, dia]) for x, y in pts]


# ---- 12 V input: J1, F1, Q7. Both outer layers, 6.9 mm or more on each
rect('VIN_RAW', 9.6, 4.4, 16.5, 21.2, (T, B))
rect('VIN_FUSED', 9.6, 31.3, 20.76, 42.6, (T, B))
via('VIN_FUSED', *[(x, y) for x in (11, 12.6, 14.2) for y in (37.6, 39.2, 40.8)], *[(x, 36.0) for x in (11, 12.6, 14.2, 15.8, 17.4)], *[(x, y) for x in (17.6, 18.9, 20.2) for y in (38.6, 41.2)])
rect('GND', 17.1, 3.6, 20.3, 10.6, (T, B)); via('GND', *[(x, y) for x in (17.6, 18.6, 19.6) for y in (8.3, 9.2, 10.1)])
# ---- the 12 V bus
poly('V12', [(21.3, 30.7), (80.0, 30.7), (80.0, 38.2), (56.0, 38.2), (56.0, 41.0), (51.0, 41.0), (51.0, 43.0), (24.4, 43.0), (24.4, 41.05), (21.3, 41.05)])
track('V12', .5, (24.8, 42.6), (24.8, 44.6), (23.69, 45.71), 'D6.1'); track('QRP_G', .3, 'D6.2', (20.31, 45.2), (22.3, 43.2), 'Q7.4'); track('QRP_G', .3, 'R17.1', (17.17, 47.0), (19.3, 47.0), 'D6.2')
track('V12', .3, (54.07, 40.6), 'R18.1')
via('GND', (26.3, 46.0), (27.0, 46.0), (27.7, 46.0)); track('GND', 1.6, 'D1.2', (27.0, 46.0))
via('GND', *[(x, 53.0) for c in (35.6, 47.6) for x in (c - .8, c, c + .8)]); [track('GND', 1.6, f'{c}.2', (at(f'{c}.2')[0], 53.0)) for c in ('C20', 'C21')]
via('V12', *[(x, 39.5) for x in (30, 31, 32, 39.5, 40.5, 41.5)], *[(x, 31.4) for x in (30, 34, 38, 42, 54, 66)])          # joins the bus to its copy on inner layer 2
# ---- outputs
rect('HEAT_FUSED', 20.8, 4.3, 27.3, 21.2); poly('V12_HEAT', [(27.85, 4.3), (37.3, 4.3), (37.3, 15.7), (34.2, 15.7), (34.2, 10.4), (27.85, 10.4)])
for i, c in ((1, 38.3), (2, 50.5), (3, 62.7), (4, 74.9)):
    plus = ('V12_HEAT', 'V12_FAN', 'V12_MIST', 'V12_LIGHT')[i - 1]; o, g = f'OUT{i}', f'G{i}'
    poly(o, [(c - .2, 4.3), (c + 5.0, 4.3), (c + 5.0, 19.65), (c + 1.2, 19.65), (c + 1.2, 17.4), (c - .2, 17.4)])
    if i > 1: poly(plus, [(c - 5.8, 4.3), (c - .9, 4.3), (c - .9, 17.9), (c + .45, 17.9), (c + .45, 21.2), (c - 5.8, 21.2)])
    rect('GND', c + 2.45, 20.1, c + 4.95, 21.8); via('GND', *[(c + dx, 21.45) for dx in (2.0 + .75, 3.4, 4.05, 4.7)], (c + 4.65, 20.7)); track('GND', .3, f'R{20 + 2 * i}.2', (c + 4.17, 21.6))
    track(g, .25, f'Q{i}.4', f'R{19 + 2 * i}.2'); track(g, .25, f'R{19 + 2 * i}.2', f'R{20 + 2 * i}.1'); track(g, .25, f'R{20 + 2 * i}.1', (c + 3.32, 23.6), (c + 3.0, 24.0))
    x = c + .2 if i > 1 else c - 1.4
    track(plus, .4, (x, 20.8 if i > 1 else 15.2), (x, 25.6), (x + .77, 26.37), f'R{30 + i}.1')
    track(P[f'R{30 + i}'][0][1] if P[f'R{30 + i}'][0][0] == '2' else pad(f'R{30 + i}.2')[1], .3, f'R{30 + i}.2', (c + 2.3, 28.5), f'D{20 + i}.2')
    track(o, .4, (c + 4.8, 18.9), (c + 5.75, 19.85), (c + 5.75, 27.6), (c + 4.35, 29.0), f'D{20 + i}.1')
# ---- 5.5 V buck: the input loop and the switch node stay on the top layer
poly('V12', [(79.9, 30.75), (84.3, 30.75), (84.3, 33.45), (85.35, 33.45), (85.35, 34.78), (82.7, 34.78), (82.7, 32.4), (79.9, 32.4)])
poly('SW5', [(85.73, 34.3), (86.27, 34.3), (86.27, 35.7), (87.4, 36.6), (87.4, 38.5), (84.6, 38.5), (84.6, 36.6), (85.73, 35.7)])
track('SW5', .4, (87.2, 37.4), (88.6, 36.3), 'C4.2'); track('BOOT5', .3, 'C4.1', (88.6, 33.4), (87.65, 32.45), 'U1.6')
track('GND', .5, 'U1.1', (86.95, 33.62)); via('GND', (86.95, 33.62), (86.2, 33.62)); track('GND', .4, (86.95, 33.62), (86.2, 33.62))
via('GND', (83.3, 36.2), (80.9, 36.1), (81.7, 36.1), (78.1, 40.9), (79.1, 40.9)); track('GND', .4, 'C3.2', (83.3, 36.2)); track('GND', .8, 'C1.2', (81.3, 36.1)); track('GND', .8, 'C2.2', (78.6, 40.9))
track('FB5', .25, 'U1.4', (85.05, 30.2)); track('FB5', .25, 'R2.1', 'R1.2'); track('FB5', .25, 'R1.2', 'C14.2')
poly('5V_BUCK', [(82.4, 43.0), (99.0, 43.0), (99.0, 45.8), (97.9, 45.8), (97.9, 44.7), (90.0, 44.7), (90.0, 47.7), (82.4, 47.7)]); track('5V_BUCK', .5, 'R20.1', (98.45, 43.4))
rect('GND', 79.3, 46.4, 81.7, 47.8); via('GND', (79.6, 48.6), (80.4, 48.6), (81.2, 48.6)); track('GND', .9, 'C5.2', (81.0, 48.4)); via('GND', (91.0, 45.55), (91.8, 45.55), (90.9, 48.5)); track('GND', .9, 'C6.2', (91.4, 45.7)); track('GND', .8, 'C6.2', (90.9, 48.5))
# ---- supply for the charger and the relay module
track('5V_IN', 1.4, 'D7.1', (96.0, 36.05), (93.0, 36.05), (91.3, 34.35), (91.3, 25.0), (92.6, 23.7), (97.5, 23.7)); track('5V_IN', .8, (97.5, 23.7), 'C17.1'); track('5V_IN', .28, 'C17.1', 'U5.13')
track('5V_IN', .8, 'Q8.2', (99.75, 46.15), (99.75, 39.4), (98.65, 38.3), 'D7.1')
# ---- charger output (VSYS): out of U5, then along the bottom layer to the 3.3 V regulator and the display boost converter
rect('VSYS', 95.3, 27.2, 97.9, 28.0); via('VSYS', (94.8, 26.9), (94.8, 27.7), (94.8, 28.5)); track('VSYS', .7, 'C18.1', (94.8, 28.25)); track('VSYS', .7, (94.8, 26.9), (94.8, 28.5)); track('VSYS', .4, (94.8, 26.9), (93.7, 25.7))
track('VSYS', 2.0, (94.6, 26.9), (94.6, 58.4), (95.9, 59.7), (106.0, 59.7), layer=B)
rect('VSYS', 95.6, 57.9, 98.2, 61.2); via('VSYS', (96.0, 59.6), (96.9, 59.6), (97.8, 59.6))
poly('VSYS', [(103.9, 53.06), (106.35, 53.06), (106.35, 59.9), (104.75, 59.9), (104.75, 53.85), (103.9, 53.85)]); via('VSYS', (105.15, 59.4), (105.95, 59.4))
track('SW_DISP', .28, 'U8.5', (101.95, 53.2)); poly('SW_DISP', [(101.8, 53.1), (102.05, 53.1), (102.05, 57.5), (101.0, 57.5), (101.0, 53.35), (101.8, 53.35)])
track('GND', .3, 'U8.4', (102.65, 54.5)); via('GND', (102.75, 54.6), (102.75, 55.4)); track('GND', .4, (102.75, 54.6), (102.75, 55.4))
track('5V_DISP', .28, 'U8.6', (101.3, 52.7)); track('5V_DISP', .28, (102.2, 52.7), (102.2, 51.8), 'R47.1')
# ---- battery
rect('VBAT', 100.9, 27.2, 103.4, 28.0); track('VBAT', .8, (103.1, 27.55), (103.95, 26.75), (105.3, 26.75), (106.0, 26.05), (106.0, 23.6)); track('VBAT', 1.2, (106.0, 24.4), (106.0, 23.6), 'J16.1'); track('VBAT', .8, (106.0, 23.6), (104.4, 22.9))
rect('BAT_N', 107.75, 25.0, 108.85, 29.5); rect('BAT_N', 105.7, 28.9, 109.2, 30.05); rect('BAT_N', 105.7, 28.9, 106.7, 31.2); rect('BAT_N', 108.3, 30.0, 109.25, 30.9); track('BAT_N', .4, (109.0, 30.6), (109.0, 32.2), (109.45, 32.65), 'U6.6')
track('BP_D', .4, 'U7.1', 'U7.8'); rect('GND', 105.7, 37.2, 106.7, 39.9); via('GND', (105.85, 39.0), (106.55, 39.0), (105.85, 39.7), (106.55, 39.7))
via('GND', *[(99.2 + dx, 27.6 + dy) for dx, dy in ((0, 0), (-.55, -.55), (.55, -.55), (-.55, .55), (.55, .55))], hole=.3, dia=.5)
# ---- 3.3 V regulator: heat goes into the 3.3 V plane
rect('3V3', 87.3, 55.4, 91.7, 57.8); rect('3V3', 89.4, 54.2, 91.7, 57.8); via('3V3', *[(x, 58.4) for x in (89.6, 90.4, 91.2, 92.0)], *[(92.3, y) for y in (54.6, 55.4, 56.2, 57.0)]); track('3V3', 1.0, (89.6, 57.4), (89.6, 58.4), (92.0, 58.4)); track('3V3', 1.0, (91.4, 54.6), (92.3, 54.6), (92.3, 58.4))
track('3V3', .8, 'U2.2', (95.0, 56.0)); track('3V3', .8, (95.0, 56.0), (92.3, 56.0))
# ---- USB: 0.30 mm tracks 0.20 mm apart over the ground plane, about 90 ohm between them
DM, DP = 'USB_CON_DM', 'USB_CON_DP'
track(DP, .2, 'J2.A6', (7.05, 50.85), (7.05, 49.85), 'J2.B6'); track(DM, .2, 'J2.A7', (9.35, 50.35), (9.35, 51.35), 'J2.B7')
track(DM, .3, (9.35, 51.35), (12.0, 51.35), (12.2, 51.55), 'U4.1'); track(DP, .3, 'J2.B6', (12.0, 49.85), (12.2, 49.65), 'U4.3'); track(DM, .3, 'U4.1', 'U4.6'); track(DP, .3, 'U4.3', 'U4.4')
D, S = .25 / math.sqrt(2), 50.6                                       # half the pair pitch; the pair runs at 45 degrees from (19, 50.6)
x0, y0, x1, y1 = 19.0, S, 34.5, S + 15.5; t = .25 * math.tan(math.pi / 8)
track(DM, .3, 'U4.6', (17.3, 51.55), (18.0, S + .25), (x0 - t, y0 + .25), (x1 - t, y1 + .25), (37.6, y1 + .25), (38.1, 66.85), 'R29.1')
track(DP, .3, 'U4.4', (17.3, 49.65), (18.0, S - .25), (x0 + t, y0 - .25), (x1 + t, y1 - .25), (37.6, y1 - .25), (38.1, 65.35), 'R30.1')
track('USB_DM', .3, 'R29.2', (40.2, 66.85), (40.6, 67.24), 'U3.13'); track('USB_DP', .3, 'R30.2', (40.1, 65.35), (40.7, 65.97), 'U3.14')
track('VBUS', .4, 'U4.5', (16.6, 50.6)); via('VBUS', (16.7, 50.6))
# USB power: a 1.5 mm trunk on the bottom layer from the socket to the supply switch Q8
track('VBUS', .8, (9.25, 53.0), (9.25, 48.2), layer=B); track('VBUS', 1.5, (9.7, 48.9), (28.5, 48.9), (30.2, 47.2), (92.5, 47.2), layer=B); track('VBUS', .4, (16.7, 50.6), (16.7, 48.9), layer=B)
via('VBUS', (93.05, 47.1), (93.05, 46.4), (93.05, 45.7)); track('VBUS', .7, (93.0, 47.1), (93.0, 45.7), layer=B); track('VBUS', .7, (93.05, 47.0), (93.05, 45.8)); track('VBUS', .9, (93.05, 46.1), 'C16.1'); track('VBUS', .6, 'C16.1', (95.0, 46.1), 'Q8.3')
# power and ground pins of the USB socket: their vias sit behind the pads, not in them
for net, y in (('VBUS', 53.0), ('GND', 53.9), ('VBUS', 48.2), ('GND', 47.3)): track(net, .4, (8.3, max(47.4, min(53.8, y))), (9.25, y)); via(net, (9.25, y), hole=.4 if net == 'VBUS' else .3, dia=.7 if net == 'VBUS' else .6)
track('CC1', .2, 'J2.A5', (9.4, 51.85), (9.95, 52.4), 'R7.1'); track('CC2', .2, 'J2.B5', (9.65, 48.85), (10.0, 48.5), (10.0, 45.6), 'R8.1')
for p, q in (((7.31, 46.27), (8.85, 46.27)), ((7.31, 54.93), (8.85, 54.93)), ((3.12, 46.27), (3.12, 45.2)), ((3.12, 54.93), (3.12, 56.0))): track('GND', .5, p, q); via('GND', q)
# power-good pin of the charger: boxed in by its neighbours, so it leaves through a via
track('$8N180', .2, 'U5.7', (98.95, 29.62), (98.45, 30.12)); via('$8N180', (98.45, 30.12), (102.17, 30.2)); track('$8N180', .25, (98.45, 30.12), (102.17, 30.2), layer=B); track('$8N180', .25, (102.17, 30.2), 'D9.1')
track('GND', .24, 'U5.8', (98.45, 28.2)); track('GND', .24, 'U5.4', (99.95, 28.35))
track('3V3', .4, 'C10.1', 'U3.2'); track('3V3', .4, 'C13.1', 'J10.4')
for t in tracks: t[2], t[3] = [tuple(round(v, 4) for v in q) for q in t[2:4]]


# ================= clearance and connection check =================
def shp(pts, r=0): return pts, r
def seg_d(a, b, c, d):
    def pt(p, q, s):
        l = (s[0] - q[0]) ** 2 + (s[1] - q[1]) ** 2; u = 0 if l == 0 else max(0, min(1, ((p[0] - q[0]) * (s[0] - q[0]) + (p[1] - q[1]) * (s[1] - q[1])) / l))
        return math.hypot(q[0] + u * (s[0] - q[0]) - p[0], q[1] + u * (s[1] - q[1]) - p[1])
    cr = lambda o, p, q: (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if a != b and c != d and cr(a, b, c) * cr(a, b, d) < 0 and cr(c, d, a) * cr(c, d, b) < 0: return 0
    return min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b))
def inside(p, poly):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0: c = not c
    return c
def dist(A, B):
    a, ra = A; b, rb = B
    if len(a) > 2 and inside(b[0], a) or len(b) > 2 and inside(a[0], b): return -1
    ea = list(zip(a, a[1:] + a[:1])) if len(a) > 2 else [(a[0], a[-1])]; eb = list(zip(b, b[1:] + b[:1])) if len(b) > 2 else [(b[0], b[-1])]
    return min(seg_d(*p, *q) for p in ea for q in eb) - ra - rb


def collect():
    """every piece of copper: name, net, layers, shape"""
    items = []
    for ref, ps in P.items():
        for n, net, x, y, w, h, k, hole in ps:
            if k == 'OVAL': e = min(w, h) / 2; s = shp([(x - w / 2 + e, y - h / 2 + e), (x + w / 2 - e, y + h / 2 - e)], e)
            else: s = shp([(x, y)], w / 2) if k == 'ELLIPSE' else shp([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)])
            items.append((f'{ref}.{n}', net, (T, IN1, IN2, B) if hole else (T,), s))
    for n, (net, x, y) in L['testpads'].items(): items.append((n, net, (T,), shp([(x, y)], .75)))
    npads = len(items)
    for i, (net, l, pts) in enumerate(fills): items.append((f'fill{i}:{net}', net, (l,), shp(pts)))
    for i, (net, l, a, b, w) in enumerate(tracks): items.append((f'track{i}:{net}', net, (l,), shp([a, b], w / 2)))
    for i, (net, x, y, hole, dia) in enumerate(vias): items.append((f'via{i}:{net}', net, (T, IN1, IN2, B), shp([(x, y)], dia / 2)))
    return items, npads


def via_fits(net, x, y, items, gap=CLR, dia=.6, hole=.3):
    """room for a via here: gap to other nets on every layer, clear of all solder pads, 0.5 mm between holes"""
    k = L['keepout']
    if x < .7 or y < .7 or x > W - .7 or y > H - .7 or k[0] - .4 < x < k[2] + .4 and y > k[1] - .4: return False
    if any(math.hypot(x - v[1], y - v[2]) < .5 + (hole + v[3]) / 2 for v in vias): return False
    v = shp([(x, y)], dia / 2)
    for i, (name, n, ly, s) in enumerate(items):
        if abs(s[0][0][0] - x) > 60 and len(s[0]) < 2: continue
        d = dist(v, s); isp = '.' in name or name.startswith('TP')
        if n != net and d < gap or isp and d < .08: return False
    return True


def drop(net, name, w, items):
    """short track from a pad to a via beside it"""
    px, py, pw, ph = next((p[2], p[3], p[4], p[5]) for r, ps in P.items() for p in ps if f'{r}.{p[0]}' == name)
    for d in [.15 + .1 * i for i in range(25)]:
        for a in range(0, 360, 45):
            ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a)); e = min((pw / 2 / abs(ux)) if abs(ux) > .01 else 9, (ph / 2 / abs(uy)) if abs(uy) > .01 else 9)
            x, y = round(px + ux * (e + .3 + d), 3), round(py + uy * (e + .3 + d), 3)
            if via_fits(net, x, y, items) and all(n == net or not set(ly) & {T} or dist(shp([(px, py), (x, y)], w / 2), s) >= CLR for _, n, ly, s in items):
                track(net, w, (px, py), (x, y)); via(net, (x, y)); return True
    print('no room for a via at', name); return False


for name, w, k in (('U3.2', .5, 1), ('C10.1', .4, 1), ('C11.1', .4, 1), ('C9.1', .6, 1), ('R4.1', .3, 1), ('R5.1', .3, 1), ('R3.1', .3, 1), ('C8.1', .4, 1), ('F6.1', .6, 2), ('C13.1', .4, 1), ('C30.1', .5, 1), ('R13.1', .3, 1), ('R14.1', .3, 1), ('R15.1', .3, 1), ('R16.1', .3, 1), ('R52.1', .3, 1)):
    for _ in range(k): drop('3V3', name, w, collect()[0])
track('3V3', .5, (88.01, 58.5), (89.6, 58.4))
items, npads = collect()
bb = [(min(p[0] for p in s[0]) - s[1], min(p[1] for p in s[0]) - s[1], max(p[0] for p in s[0]) + s[1], max(p[1] for p in s[0]) + s[1]) for *_, s in items]

if __name__ == '__main__':
    nets = {p[1] for ps in P.values() for p in ps}; bad = [t for t in [f[0] for f in fills] + [t[0] for t in tracks] + [v[0] for v in vias] if t not in nets]; assert not bad, set(bad)
    par = list(range(len(items)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    errs = []
    for i in range(len(items)):
        for j in range(i):
            if not set(items[i][2]) & set(items[j][2]) or (i < npads and j < npads): continue
            a, b = bb[i], bb[j]
            if max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3]) > CLR: continue
            d = dist(items[i][3], items[j][3])
            if items[i][1] == items[j][1]:
                if d <= 0: par[root(i)] = root(j)
            elif d < CLR - 1e-6: errs.append((round(d, 3), items[j][0], items[j][1], items[i][0]))
    for i in range(npads, len(items)):
        b = bb[i]
        if b[0] < .3 or b[1] < .3 or b[2] > W - .3 or b[3] > H - .3: errs.append(('edge', items[i][0]))
        k = L['keepout']
        if b[2] > k[0] and b[0] < k[2] and b[3] > k[1]: errs.append(('antenna', items[i][0]))
    for i, v in enumerate(vias):
        for u in vias[:i]:
            if math.hypot(v[1] - u[1], v[2] - u[2]) < .5 + (v[3] + u[3]) / 2 - .001 and (v[0] != u[0] or math.hypot(v[1] - u[1], v[2] - u[2]) < .3 + (v[3] + u[3]) / 2 - .001): errs.append(('holes too close', v, u))
    print(len(fills), 'fills', len(tracks), 'tracks', len(vias), 'vias; clearance problems', len(errs))
    for e in errs[:40]: print('  ', e)
    for net in ('VIN_RAW', 'VIN_FUSED', 'V12', 'QRP_G', 'HEAT_FUSED', 'V12_HEAT', 'V12_FAN', 'V12_MIST', 'V12_LIGHT', 'OUT1', 'OUT2', 'OUT3', 'OUT4', 'SW5', 'BOOT5', 'FB5', '5V_BUCK', '5V_IN', 'VSYS', 'SW_DISP', 'VBAT', 'BAT_N', 'BP_D', 'USB_CON_DM', 'USB_CON_DP', 'USB_DM', 'USB_DP', 'G1', 'G2', 'G3', 'G4'):
        groups = {}
        for i in range(npads):
            if items[i][1] == net: groups.setdefault(root(i), []).append(items[i][0])
        if len(groups) > 1: print('  still to join', net, sorted(groups.values(), key=len, reverse=True))
    ok = {root(i) for i in range(len(items)) if items[i][1] == '3V3' and len(items[i][2]) > 1}
    lost = [items[i][0] for i in range(npads) if items[i][1] == '3V3' and root(i) not in ok]; print('3.3 V pads without a way to the 3.3 V plane:', lost)
    json.dump(dict(fills=fills, tracks=tracks, vias=vias), open(os.path.join(HERE, 'copper.json'), 'w'))
