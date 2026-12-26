#!/usr/bin/env python3
"""Build the EasyEDA scripts from design.json.   python3 gen.py place | wire"""
import json, sys
D = json.load(open('design.json'))
P = D['parts']
PAGES = ['1_Power', '2_MCU_USB', '3_Sensors_Display', '4_Outputs']

def layout():
    out = []
    for page in PAGES:
        parts = [p for p in P if p['page'] == page]
        big = [p for p in parts if len(p['pins']) > 3 or p['ref'].startswith('U')]
        small = [p for p in parts if p not in big]
        items = [dict(p, x=200 + (i % 5) * 420, y=1500 - (i // 5) * 360) for i, p in enumerate(big)]
        top = 1500 - ((len(big) + 4) // 5) * 360
        items += [dict(p, x=150 + (i % 9) * 235, y=top - (i // 9) * 120) for i, p in enumerate(small)]
        low = min(q['y'] for q in items)
        print(page, len(items), 'lowest y', low, file=sys.stderr); assert low > 60
        out.append(dict(page=page, parts=[dict(ref=q['ref'], lcsc=q['lcsc'], x=q['x'], y=q['y']) for q in items]))
    assert sum(len(o['parts']) for o in out) == len(P)
    return out

if sys.argv[1] == 'place':
    print('const PAGES = %s;' % json.dumps(layout())); print(open('scripts/place_body.js').read())

def resolve():
    """Turn '@NAME' pins into pin numbers using the placed symbols. Returns {ref: {pin_number: net}}."""
    placed = json.load(open('placed.json'))['parts']
    nets, bad = {}, []
    for p in P:
        pins = placed[p['ref']]['pins']
        m = {}
        for k, net in p['pins'].items():
            if k.startswith('@'):
                hit = [q['n'] for q in pins if q['name'] == k[1:] or q['name'].split('(')[0] == k[1:]]
                if not hit: bad.append((p['ref'], k))
                for n in hit: m[n] = net
            else:
                if k not in [q['n'] for q in pins]: bad.append((p['ref'], k))
                m[k] = net
        nets[p['ref']] = m
    assert not bad, bad
    return nets

if sys.argv[1] == 'wire':
    d = json.load(open('placed.json'))
    print('const SCH = %s, PCB = %s;' % (json.dumps(d['sch']), json.dumps(d['pcbs'][0])))
    print('const PAGES = %s;' % json.dumps(d['pages']))
    print('const PLACED = %s;' % json.dumps({k: {'page': v['page'], 'pins': [{k2: q[k2] for k2 in ('n', 'x', 'y', 'r')} for q in v['pins']]} for k, v in d['parts'].items()}))
    print('const NETS = %s;' % json.dumps(resolve()))
    print(open('scripts/wire_body.js').read())
