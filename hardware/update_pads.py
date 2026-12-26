#!/usr/bin/env python3
"""Move the pad shapes read back from EasyEDA (pads.json) to the parts' new places in layout.json."""
import json, math
old = json.load(open('layout_padref.json')); new = json.load(open('layout.json')); P = json.load(open('pads.json'))
moved = 0
for ref, part in new['parts'].items():
    o = old['parts'][ref]
    if (round(o['x'], 1), round(o['y'], 1), o['r'] % 360) == (round(part['x'], 1), round(part['y'], 1), part['r'] % 360):
        continue
    where = {num: (x, y) for net, num, x, y in new['pads'][ref]}
    dr = (part['r'] - o['r']) % 360
    for p in P[ref]:
        num, shape = p[0], p[6]
        p[2], p[3] = where[num]
        p[4] = ((p[4] or 0) + dr) % 360
        if shape[0] == 'POLYGON':
            raise SystemExit(f'{ref}: polygon pad cannot be moved here')
    moved += 1
json.dump(P, open('pads.json', 'w'))
print('moved pads of', moved, 'parts')
