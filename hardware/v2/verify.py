#!/usr/bin/env python3
"""Work out the nets from the drawing alone and compare them, pin by pin, with netlist.py."""
import json, sys
import netlist as N


def segs(w):
    p = w['pts']; return [((p[i], p[i + 1]), (p[i + 2], p[i + 3])) for i in range(0, len(p) - 2, 2)]


def on(p, s):
    (x1, y1), (x2, y2) = s
    return (x1 == x2 == p[0] and min(y1, y2) <= p[1] <= max(y1, y2)) or (y1 == y2 == p[1] and min(x1, x2) <= p[0] <= max(x1, x2))


def groups(sheet):
    W = [segs(w) for w in sheet['wires']]
    nodes = [('w', i) for i in range(len(W))]
    pins = [(f"{p['ref']}.{n}", tuple(xy)) for p in sheet['parts'] for n, xy in p['pins'].items()]
    marks = [(f['net'], (f['x'], f['y'])) for f in sheet['flags'] + sheet['ports']]
    par = list(range(len(W) + len(pins) + len(marks)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    def join(a, b): par[find(a)] = find(b)
    for i, a in enumerate(W):
        ends = [(a[0][0]), (a[-1][1])]
        for j, b in enumerate(W):
            if i != j and any(on(e, s) for e in ends for s in b): join(i, j)
    pts = pins + marks
    for k, (_, xy) in enumerate(pts):
        for i, a in enumerate(W):
            if any(on(xy, s) for s in a): join(len(W) + k, i)
        for m in range(k):
            if pts[m][1] == xy: join(len(W) + k, len(W) + m)
    out = {}
    for k in range(len(par)):
        g = out.setdefault(find(k), dict(pins=[], names=set(), lines=[]))
        if k < len(W):
            g['lines'].append(sheet['wires'][k]['line'])
            if sheet['wires'][k]['net']: g['names'].add(sheet['wires'][k]['net'])
        elif k < len(W) + len(pins): g['pins'].append(pins[k - len(W)][0])
        else: g['names'].add(marks[k - len(W) - len(pins)][0])
    return list(out.values())


def main(quiet=False):
    plan = json.load(open('plan.json')); bad = []; pieces = {}; seen = set()
    want = {f'{r}.{n}': v for r, p in N.PARTS.items() for n, v in p['pins'].items()}
    for s in plan:
        for w in s['parts']:
            if w['lcsc'] != N.PARTS[w['ref']]['lcsc']: bad.append((s['no'], w['ref'], 'wrong part'))
        for g in groups(s):
            seen |= set(g['pins']); nets = {want.get(p, '?' + p) for p in g['pins']}
            if len(nets) > 1 or (nets and not g['names'] <= nets) or len(g['names']) > 1:
                bad.append((s['no'], 'JOINED', {n: [p for p in g['pins'] if want.get(p) == n] for n in nets}, 'names', g['names'], 'lines', sorted(g['lines'])))
            elif nets:
                n = next(iter(nets))
                if n == N.NC:
                    if len(g['pins']) > 1 or g['lines']: bad.append((s['no'], 'open pin is wired', g['pins']))
                else: pieces.setdefault(n, []).append((s['no'], bool(g['names']), g['pins']))
            elif not g['pins']: bad.append((s['no'], 'wire or symbol with no pin', g['names'], g['lines']))
    for n, ps in pieces.items():
        if len(ps) > 1:
            for no, named, pins in ps:
                if not named: bad.append((no, 'LOOSE piece of', n, pins))
    miss = set(want) - seen
    if miss: bad.append(('missing pins', sorted(miss)))
    return bad


if __name__ == '__main__':
    b = main()
    for x in b: print(*x)
    print('RESULT:', 'drawing matches netlist.py on every pin' if not b else f'{len(b)} differences'); sys.exit(bool(b))
