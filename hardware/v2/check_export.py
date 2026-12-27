#!/usr/bin/env python3
"""Compare the netlist exported from EasyEDA Pro (.enet) with netlist.py and with the firmware pin list.

netlist.py was written by hand from the datasheets, so this catches wiring slips in the drawn schematic.
Run:  python3 check_export.py
"""
import json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
import netlist as N

here = Path(__file__).parent
got = {}
for c in json.load(open(here / 'Saffron_Grow_Controller_v2.enet'))['components'].values():
    for n, i in c['pinInfoMap'].items(): got[f"{c['props'].get('Designator')}.{n}"] = i.get('net') or ''
want = {f'{r}.{n}': x for r, p in N.PARTS.items() for n, x in p['pins'].items()}
bad = []
if set(got) != set(want): bad.append(('pins missing or extra', sorted(set(got) ^ set(want))))
def groups(d, skip):
    g = {}
    for p, x in d.items():
        if x and x != skip: g.setdefault(x, set()).add(p)
    return {frozenset(s) for s in g.values() if len(s) > 1}
diff = groups(got, None) ^ groups(want, 'NC')
if diff: bad.append(('nets that differ', [sorted(s) for s in diff]))
nc = [p for p, x in want.items() if x == 'NC' and got.get(p)]
if nc: bad.append(('open pins that are wired', nc))
print(len(got), 'pins compared,', len(groups(want, 'NC')), 'nets')

# firmware: GPIO number in config.h -> net on the ESP32 module pin of that name
module = {p[1]: p[0] for p in json.load(open(here / 'symbols.json'))[N.PARTS['U3']['lcsc']]['pins']}
use = dict(DHT22='DHT_DATA', DS18B20='DS_DATA', SDA='SDA', SCL='SCL', NEX_TX='NEX_TX', NEX_RX='NEX_RX', HEAT='IO_HEAT', FAN='IO_FAN',
           MIST='IO_MIST', LIGHT='IO_LIGHT', RELAY1='IO_RLY1', RELAY2='IO_RLY2', SD_CS='SD_CS', SD_SCK='SD_SCK', SD_MOSI='SD_MOSI',
           SD_MISO='SD_MISO', STATUS_LED='LED_STAT', BOOT_BTN='BOOT',
           V12_SENSE='V12_SENSE', VBAT_SENSE='VBAT_SENSE')
cfg = (here / '../../firmware/saffron_controller/config.h').read_text()
pins = dict(re.findall(r'#define PIN_(\w+)\s+(\d+)', cfg))
if set(pins) != set(use): bad.append(('firmware pins not covered', sorted(set(pins) ^ set(use))))
for k, io in pins.items():
    net = N.PARTS['U3']['pins'][module['IO' + io]]
    if net != use.get(k): bad.append(('firmware pin', k, 'GPIO' + io, net))
print(len(pins), 'firmware pins compared')
for b in bad: print('DIFFERENT', b)
print('RESULT:', 'everything matches' if not bad else f'{len(bad)} problem(s)'); sys.exit(bool(bad))
