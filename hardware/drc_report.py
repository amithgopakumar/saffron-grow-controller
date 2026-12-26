import json, collections, sys
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'routed.json'))
print('error', d.get('error')); print('fail', d.get('fail'), 'applyFail', d.get('applyFail'), 'applyDrc', d.get('applyDrc'))
print('route', d.get('route'), d.get('routeSeconds'), 's | routedErrors', d.get('routedErrors'), '| rounds', d.get('rounds'), '| widthFail', d.get('widthFail'), '| recreated', d.get('recreated'), '| slotGnd', d.get('slotGnd'))
drc = d.get('drc') or []
print('drc', len(drc))
for e in drc:
    print('  ', e['errorType'], '|', e['errorObjType'], '|', e.get('obj1', {}).get('suffix'), '|', e.get('obj2', {}).get('suffix'), '|', e.get('pos'))
print('lines', len(d['lines']), 'vias', len(d['vias']))
W = collections.defaultdict(collections.Counter)
for n, layer, x1, y1, x2, y2, w, i in d['lines']: W[n][round(w)] += 1
for w, nets in json.load(open('design.json'))['power'].items():
    for n in nets: print('  ', n, 'want', w, dict(W[n]))
