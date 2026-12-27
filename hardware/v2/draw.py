#!/usr/bin/env python3
"""Small drawing layer for the v2 sheets: parts, wires, power symbols, sheet tags and frames.

Coordinates are EasyEDA schematic units (0.01 inch), y up. Every part's pin positions come from
symbols.json, measured from the EasyEDA library, so wires start exactly on pins.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SYM = json.load(open(os.path.join(HERE, 'symbols.json')))
W, H = 1650, 1170
GREEN, RED, GREY, INK = '#007A33', '#C00000', '#666666', '#1F1F1F'


def turn(x, y, rot, mirror):
    for _ in range((rot // 90) % 4): x, y = y, -x        # EasyEDA turns symbols clockwise, then mirrors left to right
    return (-x if mirror else x), y


class Sheet:
    all = []

    def __init__(self, no, name, title):
        self.no, self.name, self.title = no, name, title
        self.parts, self.wires, self.flags, self.ports, self.rects, self.texts, self.nc = {}, [], [], [], [], [], []
        self.raw = []
        Sheet.all.append(self)
        self.text(W / 2 - 6 * len(title), 1130, title, 22, RED, True)

    # ---- parts
    def part(self, ref, lcsc, x, y, rot=0, mirror=False):
        assert ref not in self.parts, ref
        self.parts[ref] = dict(ref=ref, lcsc=lcsc, x=x, y=y, rot=rot, mirror=mirror)
        for px, py in self.pins(ref).values(): assert px % 5 == 0 and py % 5 == 0, (ref, px, py)

    def pins(self, ref):
        p = self.parts[ref]
        out = {}
        for n, _name, x, y, _r, _l in SYM[p['lcsc']]['pins']:
            dx, dy = turn(x, y, p['rot'], p['mirror'])
            out[n] = (p['x'] + dx, p['y'] + dy)
        return out

    def pin(self, ref, n): return self.pins(ref)[str(n)]

    # ---- wiring
    def wire(self, *pts, net=None, show=False):
        """Points are (x, y) or 'REF.pin'; they are resolved at the end, so parts can be placed in any order."""
        self.raw.append((pts, net, show, sys._getframe(1).f_lineno))

    def resolve(self):
        self.wires = []
        for pts, net, show, line in self.raw:
            q = [self.pin(*p.split('.')) if isinstance(p, str) else tuple(p) for p in pts]
            for a, b in zip(q, q[1:]):
                if a[0] != b[0] and a[1] != b[1]: print(f'sheet {self.no} line {line}: slanted {a} {b} {pts}')
            q = [p for i, p in enumerate(q) if i == 0 or p != q[i - 1]]
            if len(q) < 2: print(f'sheet {self.no} line {line}: empty wire {pts}'); continue
            self.wires.append(dict(pts=[c for p in q for c in p], net=net, show=show, line=line))

    def gnd(self, x, y, rot=0): self.flags.append(dict(kind='Ground', net='GND', x=x, y=y, rot=rot))
    def pwr(self, net, x, y, rot=0): self.flags.append(dict(kind='Power', net=net, x=x, y=y, rot=rot))

    def port(self, net, x, y, side, way):
        """side: R, L or D (which way the tag points away from the wire). way: IN, OUT or BI."""
        rot = {'IN': {'R': 180, 'L': 0, 'D': 270}, 'OUT': {'R': 0, 'L': 180, 'D': 90}, 'BI': {'R': 0, 'L': 180, 'D': 90}}[way][side]
        self.ports.append(dict(net=net, x=x, y=y, side=side, way=way, rot=rot))

    def noconn(self, ref, *pins): self.nc += [dict(ref=ref, pin=str(n)) for n in pins]

    # ---- common shapes
    def vert(self, ref, lcsc, x, top, bottom_gnd=True, rot=90, stub=10):
        """Two-pin part hanging from a wire at (x, top): pin at the top joins it, the other goes to ground."""
        ps = [turn(p[2], p[3], rot, False) for p in SYM[lcsc]['pins']]
        hi = max(q[1] for q in ps)
        self.part(ref, lcsc, x, top - stub - hi, rot)
        lo = min(q[1] for q in ps) + top - stub - hi
        self.wire((x, top), (x, top - stub))
        if bottom_gnd:
            self.wire((x, lo), (x, lo - 10)); self.gnd(x, lo - 10)
        return lo

    def horiz(self, ref, lcsc, x, y, rot=0): self.part(ref, lcsc, x, y, rot)

    # ---- frames and notes
    def frame(self, title, x, top, w, h):
        self.rects.append(dict(x=x, y=top, w=w, h=h))
        self.text(x + 10, top - 22, title, 13, GREEN, True)

    def text(self, x, y, s, size=8, color=INK, bold=False): self.texts.append(dict(x=x, y=y, s=s, size=size, color=color, bold=bold))

    def notes(self, x, y, lines, size=10, step=16, color=INK):
        for i, s in enumerate(lines): self.text(x, y - i * step, s, size, color)


def zone(x, y):
    return 'ABCD'[min(3, max(0, int((H - 10 - y) // ((H - 20) / 4))))] + str(min(6, 1 + int((x - 10) // ((W - 20) / 6))))


def cross_references():
    """Next to every sheet tag, print where the same net appears on the other sheets (sheet.zone)."""
    where = {}
    for s in Sheet.all:
        for p in s.ports: where.setdefault(p['net'], []).append((s.no, zone(p['x'], p['y'])))
    alone = [n for n, v in where.items() if len(v) < 2]
    for s in Sheet.all:
        for p in s.ports:
            refs = sorted({f'{a}.{z}' for a, z in where[p['net']] if (a, z) != (s.no, zone(p['x'], p['y']))})
            t, n = ' '.join(refs), len(p['net'])
            if not t: continue
            if p['side'] == 'R': s.text(p['x'] + 46 + n * 5, p['y'] - 4, t, 7, GREY)
            elif p['side'] == 'L': s.text(p['x'] - 46 - n * 5 - len(t) * 3.2, p['y'] - 4, t, 7, GREY)
    return alone


def plan():
    for s in Sheet.all: s.resolve()
    return [dict(no=s.no, name=s.name, parts=[dict(p, pins=s.pins(r)) for r, p in s.parts.items()], wires=s.wires,
                 flags=s.flags, ports=s.ports, rects=s.rects, texts=s.texts, nc=s.nc) for s in Sheet.all]
