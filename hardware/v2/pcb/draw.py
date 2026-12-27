#!/usr/bin/env python3
"""Picture of the copper over the parts:  python3 draw.py out.svg [x0 y0 x1 y1] [board] [layer,layer]
Without "board" it shows the hand-drawn copper, with it the routed board read back from EasyEDA (board.json)."""
import json, sys, os
H_ = os.path.dirname(os.path.abspath(__file__)); L = json.load(open(H_ + '/layout.json')); C = json.load(open(H_ + '/copper.json')); H = L['H']; A = sys.argv[2:]
if 'board' in A:
    M = .0254; R = json.load(open(H_ + '/board.json'))
    C = dict(fills=C['fills'], tracks=[[n, l, (a * M, b * M), (c * M, d * M), w * M] for n, l, a, b, c, d, w, i in R['lines'] if n], vias=[[n, x * M, y * M, h * M, d * M] for n, x, y, h, d, i in R['vias']])
LAY = [int(v) for v in A[-1].split(',')] if A and 'board' in A and A[-1] != 'board' else (2, 1)
x0, y0, x1, y1 = map(float, A[:4]) if len(A) > 3 and A[0] != 'board' else (0, 0, L['W'], H); S = 1500 / (x1 - x0)
X = lambda x: (x - x0) * S; Y = lambda y: (y1 - y) * S; COL = {1: '#e05050', 2: '#4a7dff', 15: '#3a3', 16: '#a80'}
s = f'<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="{(y1 - y0) * S:.0f}"><rect width="100%" height="100%" fill="#111"/>'
for l in LAY:
    s += f'<g opacity="{.55 if l == 2 else .8}">'
    for net, a, pts in C['fills']:
        if a == l: s += f'<polygon points="{" ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts)}" fill="{COL[l]}"/>'
    for net, a, p, q, w in C['tracks']:
        if a == l: s += f'<line x1="{X(p[0])}" y1="{Y(p[1])}" x2="{X(q[0])}" y2="{Y(q[1])}" stroke="{COL[l]}" stroke-width="{w * S}" stroke-linecap="round"/>'
    s += '</g>'
for o, a, b, c, d in L['boxes']:
    if o not in ('text', 'fan-out', 'antenna'): s += f'<rect x="{X(a)}" y="{Y(d)}" width="{(c - a) * S}" height="{(d - b) * S}" fill="none" stroke="#8cf" stroke-opacity=".5"/>'
for ref, ps in L['pads'].items():
    for n, net, x, y, w, h, k, hole in ps:
        s += f'<rect x="{X(x - w / 2)}" y="{Y(y + h / 2)}" width="{w * S}" height="{h * S}" rx="{w * S / 2 if k == "ELLIPSE" else 0}" fill="{"#999" if net == "GND" else "#fd6" if net else "#555"}" opacity=".8"/>'
        if S > 25: s += f'<text x="{X(x)}" y="{Y(y) + 4}" font-size="{min(12, w * S / 3 + 3):.0f}" text-anchor="middle" fill="#000" font-family="Arial">{net}</text>'
for net, x, y, h, d in C['vias']: s += f'<circle cx="{X(x)}" cy="{Y(y)}" r="{d / 2 * S}" fill="#ddd"/><circle cx="{X(x)}" cy="{Y(y)}" r="{h / 2 * S}" fill="#000"/>'
for o, a, b, c, d in L['boxes']:
    if o not in ('text', 'fan-out', 'antenna'): s += f'<text x="{X(a) + 2}" y="{Y(d) + 11}" font-size="11" fill="#fff" font-family="Arial">{o}</text>'
open(sys.argv[1], 'w').write(s + '</svg>')
