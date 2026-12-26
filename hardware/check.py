#!/usr/bin/env python3
"""Compare the EasyEDA netlist (from a script result) with the intended pin-to-net map."""
import json, sys
sys.argv = ['gen.py', 'x']
exec(open('gen.py').read())
want = resolve()
d = json.load(open(sys.argv_file if 'sys.argv_file' in dir() else 'wired.json'))
nl = json.loads(d['netlist'])
got = {}
for c in nl['components'].values():
    ref = c['props'].get('Designator')
    got[ref] = {n: p['net'] for n, p in c['pinInfoMap'].items()}
bad = []
for ref, m in want.items():
    for pin, net in m.items():
        g = got.get(ref, {}).get(pin)
        if g != net: bad.append((ref, pin, net, g))
extra = [(r, p, n) for r, m in got.items() for p, n in m.items() if n and p not in want.get(r, {})]
print('parts in netlist', len(got), 'mismatches', bad, 'extra', extra)
