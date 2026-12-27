#!/usr/bin/env python3
"""After routing: which router copper to remove and where ground stitching vias fit.

    python3 finish.py     reads board.json (easyeda.py read), writes finish.json (used by easyeda.py pour)
"""
import json, math, os
import copper as K
M = .0254; HERE = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(HERE + '/board.json')); L = K.L
near = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]) < .02
hand_t = [(n, l, a, b) for n, l, a, b, w in K.tracks]; hand_v = [(x, y) for n, x, y, h, d in K.vias]
# second copies of the hand-drawn USB power and ground escapes, a via in D1's pad (it has three beside it) and a stub in the rounded corner
WINDOWS = [(('GND', 'VBUS'), 1, (7.3, 46.9, 9.4, 54.2)), (('GND',), 1, (0, 0, 2, 2)), (('GND',), 1, (26, 43.6, 28, 45.2))]


def complete():
    """nets whose pads are all joined by the hand-drawn copper alone: the router adds thin duplicates there, which go"""
    items, npads = K.collect(); by = {}
    for i, (name, net, ly, s) in enumerate(items): by.setdefault(net, []).append(i)
    out = set()
    for net, ids in by.items():
        if not net or net in ('GND', '3V3') or not any(i >= npads for i in ids): continue
        group = {i: i for i in ids}
        def root(i):
            while group[i] != i: i = group[i]
            return i
        for i in ids:
            for j in ids:
                if j < i and set(items[i][2]) & set(items[j][2]) and K.dist(items[i][3], items[j][3]) <= 0: group[root(i)] = root(j)
        if len({root(i) for i in ids if i < npads}) == 1: out.add(net)
    return out


DONE = complete(); print('completed by hand:', ' '.join(sorted(DONE)))
inside = lambda p, w: w[0] <= p[0] <= w[2] and w[1] <= p[1] <= w[3]
dead_l, dead_v, lines, vias = [], [], [], []
for n, l, x0, y0, x1, y1, w, i in R['lines']:
    a, b = (x0 * M, y0 * M), (x1 * M, y1 * M); mine = any(n == hn and l == hl and (near(a, p) and near(b, q) or near(a, q) and near(b, p)) for hn, hl, p, q in hand_t)
    if not mine and (n in DONE or any(n in nets and l == ly and inside(a, w_) and inside(b, w_) for nets, ly, w_ in WINDOWS)): dead_l.append(i)
    elif n: lines.append([n, l, a, b, w * M])
for n, x, y, h, d, i in R['vias']:
    p = (x * M, y * M)
    if not any(near(p, q) for q in hand_v) and (n in DONE or any(n in nets and inside(p, w_) for nets, ly, w_ in WINDOWS)): dead_v.append(i)
    else: vias.append([n, *p, h * M, d * M])
# the router splits a hand-drawn track where it joins it: put back any that lost a piece above
back = [[n, l, a, b, w] for n, l, a, b, w in K.tracks if (n in DONE or any(n in nets and l == ly and inside(a, w_) and inside(b, w_) for nets, ly, w_ in WINDOWS))
        and not any(n == m and l == k and (near(a, p) and near(b, q) or near(a, q) and near(b, p)) for m, k, p, q, _ in lines)]
lines += back
K.tracks[:] = lines; K.vias[:] = vias; items, _ = K.collect(); skip = [b for o, *b in L['boxes'] if o in ('J2', 'J10', 'J8', 'L1', 'L2', 'D1', 'U4')]
gnd = [(v[1], v[2]) for v in vias if v[0] == 'GND']; new = []; step = 6.0
for iy in range(int(L['H'] / step) + 1):
    for ix in range(int(L['W'] / step) + 1):
        for dx, dy in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5), (1.5, 1.5), (-1.5, -1.5)):
            x, y = 1.5 + ix * step + dx, 1.5 + iy * step + dy
            if any(math.hypot(x - a, y - b) < 4.8 for a, b in gnd) or any(b[0] - .3 < x < b[2] + .3 and b[1] - .3 < y < b[3] + .3 for b in skip): continue
            if math.hypot(max(3 - x, x - L['W'] + 3, 0), max(3 - y, y - L['H'] + 3, 0)) > 2 : continue          # rounded corners
            if K.via_fits('GND', x, y, items, gap=.25): K.via('GND', (x, y)); gnd.append((x, y)); new.append((round(x, 3), round(y, 3))); break
json.dump(dict(lines=dead_l, vias=dead_v, add=back, stitch=new), open(HERE + '/finish.json', 'w')); print('remove', len(dead_l), 'tracks and', len(dead_v), 'vias; put back', len(back), 'tracks; add', len(new), 'ground stitching vias')
