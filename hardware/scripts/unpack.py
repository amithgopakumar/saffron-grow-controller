#!/usr/bin/env python3
"""Write the files exported by fix_export_body.js (one JSON with base64 parts) into fab/. usage: unpack.py result.json"""
import base64, csv, json, sys
import openpyxl
d = json.load(open(sys.argv[1])); F = d['files']; N = 'fab/Saffron_Grow_Controller_v1'
print('error', d.get('error'), 'fail', d.get('fail'), 'regions', d.get('regionsBefore'), '->', d.get('regionsAfter'))
print('DRC', len(d['drc']), [(e['errorType'], e['errorObjType'], e.get('pos')) for e in d['drc']][:8])
for k, end in {'gerber': '_gerber.zip', 'bom': '_BOM.xlsx', 'cpl': '_pick_and_place.xlsx', 'pcb_pdf': '_pcb.pdf', 'epro': '.epro2'}.items():
    if isinstance(F.get(k), dict): open(N + end, 'wb').write(base64.b64decode(F[k]['data'])); print(k, F[k]['name'], len(F[k]['data']))
    else: print(k, 'missing', F.get(k))
for k in ('ibom', 'netlist'): print(k, {a: b if a != 'data' else len(b) for a, b in F[k].items()} if isinstance(F.get(k), dict) else F.get(k))
for end in ('_BOM', '_pick_and_place'):
    rows = [['' if c is None else c for c in r] for r in openpyxl.load_workbook(N + end + '.xlsx').active.iter_rows(values_only=True)]
    csv.writer(open(N + end + '.csv', 'w', newline='')).writerows(r for r in rows if any(r))
print('api', d.get('exportish'))
