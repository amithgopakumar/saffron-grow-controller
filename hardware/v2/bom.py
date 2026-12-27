#!/usr/bin/env python3
"""Write the BOM from the EasyEDA netlist export (maker, part number, LCSC number) and netlist.py (value, notes)."""
import csv, json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
import netlist as N

here = Path(__file__).parent
props = {c['props']['Designator']: c['props'] for c in json.load(open(here / 'Saffron_Grow_Controller_v2.enet'))['components'].values()}
num = lambda r: (re.match(r'[A-Z]+', r).group(), int(re.search(r'\d+', r).group()))
rows = {}
for r, p in N.PARTS.items():
    if p['lcsc'] == 'SCREW_M3': continue                    # H1 to H4 are holes in the board, not parts
    assert props[r]['Supplier Part'] == p['lcsc'], r
    rows.setdefault(p['lcsc'], []).append(r)
FUSES = [(['F1'], '15 A blade fuse (push into F1)', 'Littelfuse', '0287015.PXCN', 'C142684'),
         (['F2', 'F3', 'F4', 'F5'], '7.5 A blade fuse (push into F2 to F5)', 'Littelfuse', '028707.5PXCN', 'C142688')]
with open(here / 'Saffron_Grow_Controller_v2_BOM.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['No.', 'Quantity', 'Designator', 'Value', 'Package', 'Manufacturer', 'Manufacturer Part', 'LCSC', 'JLCPCB class', 'Datasheet', 'Notes']); n = 0
    for lcsc, refs in sorted(rows.items(), key=lambda x: num(min(x[1], key=num))):
        refs.sort(key=num); q = props[refs[0]]; n += 1
        vals = list(dict.fromkeys(N.PARTS[r]['value'] for r in refs)); value = ' / '.join(vals)
        maker = re.sub(r'\(.*?\)', '', q.get('Manufacturer') or '') or ('Yenji Elec' if lcsc == 'C132582' else '')
        notes = '; '.join(dict.fromkeys(N.PARTS[r]['note'] for r in refs if N.PARTS[r]['note']))
        w.writerow([n, len(refs), ','.join(refs), value, q.get('Supplier Footprint') or '', maker, q['Manufacturer Part'], lcsc, (q.get('JLCPCB Part Class') or '').replace(' Part', ''), (q.get('Datasheet') or '').split('?')[0], notes])
    for refs, value, maker, mpn, lcsc in FUSES:
        n += 1; w.writerow([n, len(refs), 'for ' + ','.join(refs), value, 'ATO blade', maker, mpn, lcsc, 'loose part', '', 'fit by hand; not soldered'])
print(n, 'lines,', sum(map(len, rows.values())), 'fitted parts, 5 loose fuses')
