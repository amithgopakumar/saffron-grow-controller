#!/usr/bin/env python3
"""Board placement for the Saffron Grow Controller carrier (units: mil, y up, origin bottom-left).

    python3 place.py            reads geom.json (part shapes read back from EasyEDA), writes layout.json + layout.svg
"""
import json, math

G = json.load(open('geom.json'))['geom']
W, H = 4000, 2800                 # 101.6 x 71.1 mm
CL = 30                           # gap between courtyards
HOLES = [(150, 150), (W - 150, 150), (150, H - 150), (W - 150, H - 150)]
HOLE_R, HOLE_KEEP = 63, 135       # M3: 3.2 mm hole, 6.9 mm keep-out for the screw head

def rot(x, y, r):
    for _ in range((r // 90) % 4):
        x, y = -y, x
    return x, y

def shape(ref, r):
    g = G[ref]; b = g['bb']
    turn = (r - int(g['r'])) % 360
    cs = [rot(x - g['x'], y - g['y'], turn) for x in (b['minX'], b['maxX']) for y in (b['minY'], b['maxY'])]
    xs, ys = zip(*cs)
    pads = [(p['net'], p['n'], *rot(p['x'] - g['x'], p['y'] - g['y'], turn)) for p in g['pads']]
    return (min(xs), min(ys), max(xs), max(ys)), pads

# centre of each part's courtyard and its rotation.
# The module sits on the top edge with its antenna up; its pins decide the rest:
#   left side  -> USB and the sensor / display plugs on the left edge
#   bottom row -> the four output channels along the bottom edge
#   right side -> microSD, UART and the expansion header on the right
FIXED = {
    'U3': (2000, 2265, 0),
    'J2': (800, 2615, 180), 'J8': (1250, 2665, 180),                  # USB-C and Qwiic open upward
    'J9': (130, 2050, 90), 'J7': (130, 1480, 90), 'J5': (130, 1000, 90), 'J6': (130, 620, 90),
    'J15': (560, 115, 0),
    'J11': (1100, 236, 0), 'J12': (1650, 236, 0), 'J13': (2200, 236, 0), 'J14': (2750, 236, 0), 'J1': (3350, 236, 0),
    'J10': (3672, 1950, 90), 'J4': (3870, 1250, 90), 'J3': (3420, 2680, 0),
    'SW1': (1150, 2150, 0), 'SW2': (2850, 2400, 0),
    'U2': (1150, 1700, 180),
    # input: fuse, TVS, reverse-polarity diode
    'F1': (3350, 650, 180), 'D1': (3060, 620, 270), 'D2': (3009, 1005, 270),
    # 5 V buck, laid out by hand: switch pin straight up into the inductor, input caps in a column
    # beside VIN, boot cap at the chip's right end, feedback divider under the FB pin
    'U1': (3150, 1370, 180), 'L1': (3150, 1564, 90), 'C4': (3280, 1370, 90),
    'C3': (3010, 1415, 180), 'C1': (2970, 1310, 180), 'C2': (2970, 1200, 180),
    'R2': (3130, 1230, 180), 'R1': (3240, 1230, 180), 'C5': (3150, 1730, 0), 'C6': (2995, 1580, 270),
}
# antenna keep-out: from the top of the module's pin field to the board edge, 150 mil wider each side
KEEPOUT = (2000 - 374 - 150, 2130 + 400, 2000 + 374 + 150, H)
ANCHOR = dict(C7='U2', C8='U2', D4='U2', R3='U2', C9='U3', C10='U3', C11='U3', R4='U3', C12='U3', R5='SW2', R6='U3', D5='R6',
              R7='J2', R8='J2', U4='J2', D3='J2', R9='J5', R10='J6', R11='J8', R12='J8',
              C13='J10', R13='J10', R14='J10', R15='J10', R16='J10',
              Q5='J15', Q6='J15', R41='Q5', R42='Q5', R43='Q6', R44='Q6')
for i in range(1, 5):
    ANCHOR.update({f'Q{i}': f'J{10 + i}', f'D{10 + i}': f'J{10 + i}', f'D{20 + i}': f'J{10 + i}', f'R{30 + i}': f'D{20 + i}',
                   f'R{19 + 2 * i}': f'Q{i}', f'R{20 + 2 * i}': f'Q{i}'})
POWER = {'GND', '3V3', '5V', 'V12'}
LABELS = {'J1': ('+ 12V IN -', 't', 40), 'J11': ('+ HEAT -', 't', 40), 'J12': ('+ FAN -', 't', 40), 'J13': ('+ MIST -', 't', 40),
          'J14': ('+ LIGHT -', 't', 40), 'J15': ('RELAY', 't', 35), 'J9': ('NEXTION', 'r', 35), 'J7': ('BH1750', 'r', 35),
          'J5': ('DHT22', 'r', 35), 'J6': ('DS18B20', 'r', 35), 'J2': ('USB', 'b', 35), 'J8': ('QWIIC', 'b', 35),
          'J10': ('microSD', 'l', 35), 'J4': ('EXPANSION', 'l', 35), 'J3': ('UART', 'b', 35), 'SW1': ('RESET', 'b', 35), 'SW2': ('BOOT', 'b', 35)}

boxes, owner, placed, out, lboxes, labels = [], [], {}, {}, [], []
for hx, hy in HOLES:
    boxes.append((hx - HOLE_KEEP, hy - HOLE_KEEP, hx + HOLE_KEEP, hy + HOLE_KEEP)); owner.append(None)

def clear(b, others, gap):
    return all(b[2] + gap <= o[0] or o[2] + gap <= b[0] or b[3] + gap <= o[1] or o[3] + gap <= b[1] for o in others)

def free(b):
    return b[0] >= 20 and b[1] >= 20 and b[2] <= W - 20 and b[3] <= H - 20 and clear(b, boxes, CL) and clear(b, lboxes, 5)

def put(ref, cx, cy, r):
    (x0, y0, x1, y1), pads = shape(ref, r)
    ox, oy = cx - (x0 + x1) / 2, cy - (y0 + y1) / 2
    boxes.append((ox + x0, oy + y0, ox + x1, oy + y1)); owner.append(ref)
    placed[ref] = [(n, num, ox + px, oy + py) for n, num, px, py in pads]
    out[ref] = dict(x=round(ox, 1), y=round(oy, 1), r=r)

def spiral(cx, cy):
    yield cx, cy
    for rad in range(20, 3000, 20):
        n = max(8, int(2 * math.pi * rad / 35))
        for i in range(n):
            a = 2 * math.pi * i / n
            yield cx + rad * math.cos(a), cy + rad * math.sin(a)

def find(ref, tx, ty, score, rots=(0, 90, 180, 270), extra=12):
    best, found = None, 0
    for cx, cy in spiral(tx, ty):
        for r in rots:
            (x0, y0, x1, y1), pads = shape(ref, r)
            w, h = x1 - x0, y1 - y0
            if not free((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)):
                continue
            ox, oy = cx - (x0 + x1) / 2, cy - (y0 + y1) / 2
            s = score([(n, ox + px, oy + py) for n, _, px, py in pads]) + 0.05 * math.hypot(cx - tx, cy - ty)
            if best is None or s < best[0]:
                best = (s, cx, cy, r)
        if best:
            found += 1
        if found > extra * 8:
            break
    assert best, 'no room for ' + ref
    put(ref, best[1], best[2], best[3])

def text_box(x, y, w, t, r):
    return (x - w / 2, y - t / 2, x + w / 2, y + t / 2) if r == 0 else (x - t / 2, y - w / 2, x + t / 2, y + w / 2)

def label(ref):
    text, side, h = LABELS[ref]
    b = boxes[owner.index(ref)]
    w, t = len(text) * h * 0.72 + 10, h + 12
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    for gap in range(8, 200, 6):
        for sh in (0, 40, -40, 80, -80, 120, -120):
            if side in 'tb':
                y = b[3] + gap + t / 2 if side == 't' else b[1] - gap - t / 2; x = cx + sh; r = 0
            else:
                x = b[2] + gap + t / 2 if side == 'r' else b[0] - gap - t / 2; y = cy + sh; r = 90
            q = text_box(x, y, w, t, r)
            if q[0] < 25 or q[1] < 25 or q[2] > W - 25 or q[3] > H - 25:
                continue
            if clear(q, boxes + lboxes, 5):
                lboxes.append(q); labels.append(dict(text=text, x=round(x), y=round(y), r=r, h=h)); return
    print('no room for label', ref)

def free_text(text, tx, ty, h):
    w, t = len(text) * h * 0.72 + 10, h + 12
    for x, y in spiral(tx, ty):
        q = text_box(x, y, w, t, 0)
        if q[0] >= 25 and q[1] >= 25 and q[2] <= W - 25 and q[3] <= H - 25 and clear(q, boxes + lboxes, 12):
            lboxes.append(q); labels.append(dict(text=text, x=round(x), y=round(y), r=0, h=h)); return
    print('no room for', text)

# 1. fixed parts (nudged only if they collide), the antenna keep-out, the printed names
for ref, (cx, cy, r) in FIXED.items():
    find(ref, cx, cy, lambda pads: 0, rots=(r,), extra=0)
    b = boxes[owner.index(ref)]
    if math.hypot((b[0] + b[2]) / 2 - cx, (b[1] + b[3]) / 2 - cy) > 1:
        print('moved', ref, 'to', round((b[0] + b[2]) / 2), round((b[1] + b[3]) / 2))
    if ref == 'U3':
        boxes.append(KEEPOUT); owner.append(None)
    if ref == 'J2':   # room for the router to fan out of the fine-pitch USB-C pads
        b = boxes[owner.index('J2')]
        boxes.append((b[0] - 40, b[1] - 150, b[2] + 40, b[1])); owner.append(None)
for ref in FIXED:
    if ref in LABELS:
        label(ref)

# 2. everything else, most-connected first, next to the pads it connects to
rest = [r for r in G if r not in placed]
def targets(ref):
    t = []
    for n in {p['net'] for p in G[ref]['pads']} - {''}:
        a = ANCHOR.get(ref)
        if a and a in placed:
            pts = [(x, y) for m, _, x, y in placed[a] if m == n]
            if pts:
                t.append((n, pts, 0.3 if n == 'GND' else 1.5)); continue
        if n in POWER:
            continue
        pts = [(x, y) for pl in placed.values() for m, _, x, y in pl if m == n]
        if pts:
            t.append((n, pts, 1.0))
    return t
while rest:
    rest.sort(key=lambda r: (ANCHOR.get(r) not in placed, -len(targets(r)), r))
    ref = rest.pop(0)
    t = targets(ref)
    if t:
        strong = [x for x in t if x[2] >= 1] or t
        tx = sum(sum(p[0] for p in pts) / len(pts) for _, pts, _ in strong) / len(strong)
        ty = sum(sum(p[1] for p in pts) / len(pts) for _, pts, _ in strong) / len(strong)
    else:
        tx, ty = W / 2, H / 2
    def score(pads, t=t):
        return sum(w * min(math.hypot(px - x, py - y) for x, y in pts) for n, px, py in pads for m, pts, w in t if m == n)
    find(ref, tx, ty, score)

free_text('SAFFRON GROW CONTROLLER V1', 2000, 1250, 45)
free_text('UNTESTED PROTOTYPE', 2000, 1150, 35)

# 3. designators next to their part where there is room, hidden elsewhere
refs = {}
for ref, b in zip(owner, boxes):
    if not ref:
        continue
    h = 30; w, t = len(ref) * h * 0.72 + 8, h + 8
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    for x, y, r in ((cx, b[3] + 4 + t / 2, 0), (cx, b[1] - 4 - t / 2, 0), (b[0] - 4 - w / 2, cy, 0), (b[2] + 4 + w / 2, cy, 0)):
        q = text_box(x, y, w, t, r)
        if q[0] >= 25 and q[1] >= 25 and q[2] <= W - 25 and q[3] <= H - 25 and clear(q, [o for o in boxes if o is not b] + lboxes, 3):
            lboxes.append(q); refs[ref] = (round(x), round(y), r); break

length = 0
for n in {m for pl in placed.values() for m, *_ in pl} - POWER - {''}:
    pts = [(x, y) for pl in placed.values() for m, _, x, y in pl if m == n]
    xs, ys = zip(*pts); length += max(xs) - min(xs) + max(ys) - min(ys)
print('placed', len(out), 'of', len(G), '| designators shown', len(refs), '| signal half-perimeter', round(length * 0.0254), 'mm')
json.dump(dict(boxes=[(o, b) for o, b in zip(owner, boxes)], lboxes=lboxes, W=W, H=H, holes=[(x, y, HOLE_R) for x, y in HOLES], keepout=KEEPOUT, parts=out, labels=labels, refs=refs,
               pads={r: [(n, num, round(x, 1), round(y, 1)) for n, num, x, y in p] for r, p in placed.items()}), open('layout.json', 'w'))

s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W // 3}" height="{H // 3}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#123"/>'
k = KEEPOUT; s += f'<rect x="{k[0]}" y="{H - k[3]}" width="{k[2] - k[0]}" height="{k[3] - k[1]}" fill="#633"/>'
for ref, b in zip(owner, boxes):
    if not ref:
        continue
    s += f'<rect x="{b[0]}" y="{H - b[3]}" width="{b[2] - b[0]}" height="{b[3] - b[1]}" fill="none" stroke="#6cf" stroke-width="5"/>'
    for n, _, x, y in placed[ref]:
        s += f'<circle cx="{x}" cy="{H - y}" r="12" fill="{"#555" if n == "GND" else "#fc6"}"/>'
    s += f'<text x="{(b[0] + b[2]) / 2}" y="{H - (b[1] + b[3]) / 2 + 15}" fill="#fff" font-size="40" text-anchor="middle">{ref}</text>'
for q in lboxes:
    s += f'<rect x="{q[0]}" y="{H - q[3]}" width="{q[2] - q[0]}" height="{q[3] - q[1]}" fill="#fff" opacity="0.5"/>'
for x, y in HOLES:
    s += f'<circle cx="{x}" cy="{H - y}" r="{HOLE_R}" fill="none" stroke="#f66" stroke-width="10"/>'
open('layout.svg', 'w').write(s + '</svg>')
