#!/usr/bin/env python3
"""Board placement for the v2 carrier board (mm, y up, origin at the bottom-left corner).

    python3 place.py      reads geom.json (part shapes read back from EasyEDA), writes layout.json and layout.svg

Power parts, chips and connectors are placed by hand below. Small parts are then put next to the pin they serve.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(os.path.join(HERE, 'geom.json')))
W, H = 115, 90
CL = 0.35                                         # gap between part outlines
HOLES = {'H1': (4.2, 4.2), 'H2': (W - 4.2, 4.2), 'H3': (4.2, H - 4.2), 'H4': (W - 4.2, H - 4.2)}
UX, UY = 50, H - 16.42                            # ESP32 module: antenna end level with the top edge
KEEPOUT = (UX - 9 - 15, 83.1, UX + 9 + 15, H)     # antenna: no copper on any layer, no parts, 15 mm to each side
CH = {1: 38.3, 2: 50.5, 3: 62.7, 4: 74.9}         # output terminals, x of the pin pair's centre
FX = {'F1': 13.06, 'F2': 24.16, 'F3': CH[2] - 2.54, 'F4': CH[3] - 2.54, 'F5': CH[4] - 2.54}
FIXED = {                                         # ref: (x, y, rotation) of the part's own origin
    'U3': (UX, UY, 0),
    # bottom edge: wires enter from below; each fuse stands right above the + pin it feeds
    'J1': (15.6, 6.1, 0), 'J17': (26.7, 5.7, 0), 'J11': (CH[1], 5.7, 0), 'J12': (CH[2], 5.7, 0), 'J13': (CH[3], 5.7, 0), 'J14': (CH[4], 5.7, 0),
    'F1': (FX['F1'], 26.3, 90), **{f: (FX[f], 26.3, 270) for f in ('F2', 'F3', 'F4', 'F5')},
    **{f'D1{i}': (CH[i], 14.5, 0) for i in CH}, **{f'Q{i}': (CH[i] + 2.9, 18.9, 180) for i in CH},
    # gate resistors, LED and its resistor, the same for each channel
    **{f'R{19 + 2 * i}': (CH[i] + 1.93, 22.65, 270) for i in CH}, **{f'R{20 + 2 * i}': (CH[i] + 3.75, 22.65, 0) for i in CH},
    **{f'D{20 + i}': (CH[i] + 3.56, 29.0, 180) for i in CH}, **{f'R{30 + i}': (CH[i] + 2.3, 26.8, 90) for i in CH},
    # input: fuse, reverse-polarity MOSFET (drain to the left, source on the 12 V bus), surge clamp, bulk capacitors
    'Q7': (19.4, 39.9, 90), 'D6': (22.0, 46.0, 180), 'R17': (17.6, 45.8, 0),
    'D1': (27.0, 42.2, 90), 'C20': (35.6, 45.4, 90), 'C21': (47.6, 45.4, 90),
    # buck, at the far end of the 12 V bus: input on the left, switch node straight up into the inductor
    'U1': (86.0, 33.6, 180), 'L1': (86.0, 41.0, 90), 'C3': (83.3, 34.9, 90), 'C1': (81.3, 33.0, 90), 'C2': (78.6, 38.0, 90),
    'C4': (88.7, 34.6, 90), 'C5': (82.0, 47.1, 180), 'C6': (90.4, 47.1, 0), 'R1': (86.6, 30.2, 180), 'C14': (86.6, 28.9, 180), 'R2': (84.0, 30.2, 180),
    # power path and battery, right-hand side
    'D7': (96.0, 40.5, 90), 'Q8': (97.3, 46.5, 0), 'U5': (99.2, 27.6, 180), 'J16': (108.3, 24.6, 270),
    'U7': (106.2, 34.3, 0), 'U6': (111.6, 33.6, 0), 'U2': (93.6, 56.0, 0),
    'U8': (103.4, 53.2, 0), 'L2': (103.4, 57.6, 0),
    'J15': (88.6, 3.6, 0), 'Q5': (87.0, 11.0, 90), 'Q6': (92.0, 11.0, 90),
    # controller, right-hand and top edges
    'J10': (83.6, 81.3, 180), 'J3': (98.6, H - 3.0, 0), 'J4': (W - 3.0, 73.0, 270), 'J9': (W - 3.0, 57.0, 90),
    'SW1': (32.0, 78.5, 0), 'SW2': (68.0, 71.0, 0),
    # sensors and USB, left-hand and top edges
    'J8': (13.4, H - 3.2, 180), 'J5': (21.8, H - 3.0, 0), 'J2': (5.6, 50.6, 270), 'U4': (14.2, 50.6, 270), 'U9': (21.8, 80.8, 0), 'R29': (39.3, 66.85, 0), 'R30': (39.3, 65.35, 0),
    'J7': (3.0, 64.0, 90), 'J6': (3.0, 76.2, 90),
}
# small parts: the pin each one serves (REF.PIN), or the part it belongs beside
NEAR = dict(C17='U5.13', C18='U5.10', C19='U5.2', R35='U5.12', R36='U5.16', R37='U5.1', R40='U5.6', Q9='U5.6', R20='D7.2', C16='Q8.3',
            R38='D8.1', R39='D9.2', D8='U5.9', D9='U5.7', R45='U6.5', C22='U6.5', R46='U6.2',
            C23='U2.3', C7='U2.4', C8='U2.2', D4='U2.4', R3='D4.1', C24='U8.2', C25='U8.6', C26='U8.6', R47='U8.1', R48='U8.1',
            C9='U3.2', C10='U3.2', C11='U3.2', R4='U3.3', C12='U3.3', R5='SW2.1', R6='U3.24', D5='R6',
            R18='C21.1', R19='U3.6', C15='U3.6', R49='C19.1', R50='U3.7', C27='U3.7', R7='J2.A5', R8='J2.B5',
            R51='U3.37', F6='J5.1', C28='F6.2', C29='J5.1', R9='U9.1', R10='U9.3', U10='J8.3', R11='U10.1', R12='U10.3',
            C13='J10.4', C30='J10.4', R13='J10.2', R14='J10.7', R15='J10.8', R16='J10.1', R52='J10.3',
            R41='Q5.1', R42='Q5.1', R43='Q6.1', R44='Q6.1')
WINDOW = {}
TP_AT = {'TP1': (55.0, 40.0), 'TP5': (104.4, 22.9), **{f'TP{8 + i}': (CH[i] + 3.0, 24.6) for i in CH}}
FIRST = ['C17', 'C19', 'C18', 'R36', 'R35', 'R37', 'C24', 'C25', 'R47', 'R48', 'C26', 'C10', 'C11', 'C9', 'R4', 'C12', 'R50', 'C27', 'R19', 'C15',
         'U10', 'C13', 'C30', 'C23', 'C7', 'C8', 'C22', 'R45', 'R46']
POWER = {'GND', '3V3', '5V_BUCK', '5V_IN', 'VSYS', 'V12', '3V3_EXT'}
TESTPADS = {'TP1': ('V12', 'C21.1'), 'TP2': ('5V_BUCK', 'C5.1'), 'TP3': ('5V_IN', 'D7.1'), 'TP4': ('VSYS', 'C18.1'), 'TP5': ('VBAT', 'C19.1'), 'TP6': ('3V3', 'C7.1'),
            'TP7': ('3V3_EXT', 'C28.1'), 'TP8': ('5V_DISP', 'C26.1'), 'TP9': ('G1', 'R22.1'), 'TP10': ('G2', 'R24.1'), 'TP11': ('G3', 'R26.1'), 'TP12': ('G4', 'R28.1'), 'TP13': ('GND', 'C6.2')}
TP_D = 1.5
def rot(x, y, r):
    for _ in range((r // 90) % 4): x, y = -y, x
    return x, y


CW = .72                                          # width of a printed character, as a share of its height


def text_box(t, x, y, h, r=0):
    w, k = len(t) * h * CW + .2, h + .2
    return (x - w / 2, y - k / 2, x + w / 2, y + k / 2) if r == 0 else (x - k / 2, y - w / 2, x + k / 2, y + w / 2)


def names(ref, texts, side, h=.9):
    """a name beside every pin of a connector"""
    x0, y0, r = FIXED[ref]; res = []
    for t, p in zip(texts, G[ref]['pads']):
        x, y = rot(p[2], p[3], r); w = len(t) * h * CW
        res.append((t, x0 + x + (1.75 + w / 2) * dict(r=1, l=-1).get(side, 0), y0 + y + 2.1 * dict(t=1, b=-1).get(side, 0), h, 0))
    return res


LABELS = [('+ 12V ONLY -', 15.6, 12.2, 1.1, 0), ('THERMAL CUT-OUT', 26.7, 12.1, .9, 0), *[(t, CH[i], 12.1, 1.0, 0) for i, t in zip(CH, ('+ HEAT -', '+ FAN -', '+ MIST -', '+ LIGHT -'))],
          ('F1 15A', 8.7, 26.3, 1.1, 90), ('F2 7.5A MAX', 28.6, 26.3, 1.0, 90), *[(f'F{i + 1} 7.5A MAX', FX[f'F{i + 1}'], 37.3, .9, 0) for i in (2, 3, 4)],
          *names('J5', ('3V3', 'DATA', 'GND'), 'b'), ('DHT22', 21.8, 83.5, 1.0, 0), ('QWIIC', 9.0, 86.6, 1.0, 90),
          *names('J7', ('3V3', 'GND', 'SCL', 'SDA', 'ADDR'), 'r'), ('BH1750', 8.7, 64.0, 1.0, 90), *names('J6', ('3V3', 'DATA', 'GND'), 'r'), ('DS18B20', 8.7, 76.2, 1.0, 90),
          ('USB-C', 3.8, 56.6, 1.0, 0), *names('J3', ('GND', 'TX', 'RX'), 'b'), ('UART', 98.6, 83.5, 1.0, 0), *names('J4', ('3V3', 'GND', 'IO1', 'IO2', 'IO42', 'IO48'), 'l'), ('EXPANSION', 106.4, 73.0, 1.0, 90),
          *names('J9', ('GND', 'RX', 'TX', '5V'), 'l'), ('NEXTION', 107.0, 57.0, 1.0, 90), *names('J15', ('GND', 'IN1', 'IN2', 'VCC'), 't'), ('RELAY', 88.6, 7.0, 1.0, 0),
          ('microSD', 74.3, 79.5, 1.0, 90), ('+', 105.9, 23.6, 1.2, 0), ('-', 105.9, 25.6, 1.2, 0), ('LIPO 1S 3.7V', 109.2, 20.6, 1.0, 0), ('RESET', 32.0, 82.0, 1.0, 0), ('BOOT', 68.0, 74.5, 1.0, 0),
          ('SAFFRON GROW CONTROLLER V2', 45, 58.6, 1.5, 0), ('UNTESTED PROTOTYPE', 45, 56.4, 1.0, 0)]


def shape(ref, r):
    g = G[ref]; b = g['bb']; cs = [rot(x, y, r) for x in (b[0], b[2]) for y in (b[1], b[3])]; xs, ys = zip(*cs)
    pads = []
    for n, net, x, y, w, h, k, hole in g['pads']:
        x, y = rot(x, y, r); pads.append((net, n, x, y, *((h, w) if r % 180 else (w, h)), k, hole))
    return (min(xs), min(ys), max(xs), max(ys)), pads


boxes, owner, placed, out, clash = [], [], {}, {}, []
clear = lambda b, others, gap: all(b[2] + gap <= o[0] or o[2] + gap <= b[0] or b[3] + gap <= o[1] or o[3] + gap <= b[1] for o in others)


def put(ref, x, y, r, check=True):
    b, pads = shape(ref, r); q = (x + b[0], y + b[1], x + b[2], y + b[3])
    if check:
        for o, n in zip(boxes, owner):
            if not clear(q, [o], 0.05): clash.append((ref, n, [round(v, 1) for v in q], [round(v, 1) for v in o]))
    boxes.append(q); owner.append(ref); placed[ref] = [(net, n, x + px, y + py, w, h, k, hole) for net, n, px, py, w, h, k, hole in pads]
    out[ref] = dict(x=round(x, 4), y=round(y, 4), r=r)


def free(b): return b[0] >= .6 and b[1] >= .6 and b[2] <= W - .6 and b[3] <= H - .6 and clear(b, boxes, CL)


def spiral(cx, cy):
    yield cx, cy
    for k in range(1, 160):
        rad = k * .25; n = max(8, int(2 * math.pi * rad / .5))
        for i in range(n): a = 2 * math.pi * i / n; yield cx + rad * math.cos(a), cy + rad * math.sin(a)


for h, (x, y) in HOLES.items(): put(h, x, y, 0); b = boxes[-1]; boxes[-1] = (x - 3.5, y - 3.5, x + 3.5, y + 3.5)
for ref, (x, y, r) in FIXED.items():
    put(ref, x, y, r)
    if ref == 'U3': boxes.append(KEEPOUT); owner.append('antenna')
boxes += [(21.3, 30.6, 80.2, 38.3), (24.4, 38.3, 56.2, 43.4)]; owner += ['fan-out'] * 2      # the 12 V bus
boxes.append((52.0, 61.4, 60, 64)); owner.append('fan-out')         # room under the module for its bottom pins
boxes.append((9.4, 46.2, 12.2, 55.0)); owner.append('fan-out')      # and behind the USB-C pads

for t, x, y, h, r in LABELS:
    q = text_box(t, x, y, h, r)
    for o, n in zip(boxes, owner):
        if n not in ('antenna', 'fan-out') and not clear(q, [o], 0): clash.append((t, n, [round(v, 1) for v in q], [round(v, 1) for v in o]))
    boxes.append(q); owner.append('text')


def pin(name):
    r, _, n = name.partition('.'); ps = [p for p in placed[r] if not n or p[1] == n]
    return ps


def find(ref):
    tgt = pin(NEAR[ref]); tx = sum(p[2] for p in tgt) / len(tgt); ty = sum(p[3] for p in tgt) / len(tgt); key = {p[0] for p in tgt}; win = WINDOW.get(ref)
    best, seen, start = None, 0, None
    for cx, cy in spiral(tx, ty):
        rad = math.hypot(cx - tx, cy - ty)
        if start is not None and rad > start + 1.6: break
        for r in (0, 90, 180, 270):
            b, pads = shape(ref, r); x, y = round(cx - (b[0] + b[2]) / 2, 2), round(cy - (b[1] + b[3]) / 2, 2); q = (x + b[0], y + b[1], x + b[2], y + b[3])
            if win and not (q[0] >= win[0] and q[1] >= win[1] and q[2] <= win[2] and q[3] <= win[3]): continue
            if not free(q): continue
            s = 0
            for net, n, px, py, *_ in pads:
                d_t = min((math.hypot(x + px - p[2], y + py - p[3]) for p in tgt if p[0] == net), default=None)
                if d_t is not None and net in key: s += 2.0 * d_t; continue
                if net in ('GND', '') : continue
                d = min((math.hypot(x + px - p[2], y + py - p[3]) for ps in placed.values() for p in ps if p[0] == net), default=0); s += d * (.15 if net in POWER else .8)
            s += .1 * rad
            if best is None or s < best[0]: best = (s, x, y, r)
            if start is None: start = rad
    assert best, 'no room for ' + ref
    put(ref, *best[1:])


todo = FIRST + sorted([r for r in G if r not in placed and r not in FIRST], key=lambda r: (r[0] not in 'UQ', r))
while todo:
    ref = next((r for r in todo if NEAR[r].split('.')[0] in placed), None); assert ref, todo
    todo.remove(ref); find(ref)

tps = {}
for name, (net, near) in TESTPADS.items():
    t = pin(near)[0]; assert t[0] == net, (name, net, t[0])
    if name in TP_AT: x, y = TP_AT[name]; boxes.append((x - .85, y - .85, x + .85, y + .85)); owner.append(name); tps[name] = (net, x, y); continue
    for cx, cy in spiral(t[2], t[3]):
        q = (cx - TP_D / 2 - .1, cy - TP_D / 2 - .1, cx + TP_D / 2 + .1, cy + TP_D / 2 + .1)
        if free(q): boxes.append(q); owner.append(name); tps[name] = (net, round(cx, 2), round(cy, 2)); break

if __name__ == '__main__':
    miss = sorted(set(G) - set(out)); print('placed', len(out), 'of', len(G), 'missing', miss, '| test pads', len(tps))
    for c in clash: print('OVERLAP', *c)
    for ref in ('C17', 'C18', 'C19', 'C24', 'C25', 'C10', 'C11', 'C9', 'C27', 'C15', 'C13', 'U10', 'C22', 'C23', 'C7'):
        t = pin(NEAR[ref]); d = min(math.hypot(p[2] - q[2], p[3] - q[3]) for p in placed[ref] for q in t if p[0] == q[0]); print(f'{ref}->{NEAR[ref]} {d:.1f}', end='  ')
    print()
    json.dump(dict(W=W, H=H, labels=LABELS, holes=HOLES, keepout=KEEPOUT, parts=out, testpads=tps, boxes=[[o, *[round(v, 3) for v in b]] for o, b in zip(owner, boxes)],
                   pads={r: [[n, net, round(x, 4), round(y, 4), w, h, k, hole] for net, n, x, y, w, h, k, hole in p] for r, p in placed.items()}), open(os.path.join(HERE, 'layout.json'), 'w'))
    S = 10; COL = {'GND': '#777', 'V12': '#e33', 'VIN_RAW': '#f80', 'VIN_FUSED': '#f60', '3V3': '#3c3', '5V_BUCK': '#c3f', '5V_IN': '#a0f', 'VSYS': '#39f', 'VBAT': '#0cc', '3V3_EXT': '#8f4', '5V_DISP': '#f6c'}
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * S}" height="{H * S}" viewBox="0 0 {W * S} {H * S}"><rect width="100%" height="100%" fill="#0b2239"/>'
    for ref, b in zip(owner, boxes):
        if ref in ('antenna', 'fan-out', 'text'): s += f'<rect x="{b[0] * S}" y="{(H - b[3]) * S}" width="{(b[2] - b[0]) * S}" height="{(b[3] - b[1]) * S}" fill="#633" opacity=".5"/>'; continue
        s += f'<rect x="{b[0] * S}" y="{(H - b[3]) * S}" width="{(b[2] - b[0]) * S}" height="{(b[3] - b[1]) * S}" fill="#123a5c" stroke="#8cf" stroke-width="1"/>'
    for ps in placed.values():
        for net, n, x, y, w, h, k, hole in ps: s += f'<rect x="{(x - w / 2) * S}" y="{(H - y - h / 2) * S}" width="{w * S}" height="{h * S}" fill="{COL.get(net, "#fc6" if net else "#345")}"/>'
    for n, (net, x, y) in tps.items(): s += f'<circle cx="{x * S}" cy="{(H - y) * S}" r="{TP_D / 2 * S}" fill="{COL.get(net, "#fc6")}"/>'
    for ref, b in zip(owner, boxes):
        if ref in ('antenna', 'fan-out', 'text'): continue
        big = min(b[2] - b[0], b[3] - b[1]) > 3; s += f'<text x="{(b[0] + b[2]) / 2 * S}" y="{(H - (b[1] + b[3]) / 2) * S + 4}" fill="#fff" stroke="#000" stroke-width="2.5" paint-order="stroke" font-size="{15 if big else 10}" font-family="Arial" text-anchor="middle">{ref}</text>'
    for t, x, y, h, r in LABELS: s += f'<text transform="translate({x * S},{(H - y) * S}) rotate({-r})" y="{h * S * .36}" fill="#ff9" font-size="{h * S * 1.15}" font-family="Menlo" text-anchor="middle">{t}</text>'
    open(os.path.join(HERE, 'layout.svg'), 'w').write(s + '</svg>')
