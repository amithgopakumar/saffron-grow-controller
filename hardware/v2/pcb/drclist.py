#!/usr/bin/env python3
"""Print the last design rule check (drc.json) with positions in mm."""
import json, os
for e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drc.json'))):
    x = e.get('explanation', {}); d = x.get('errData', {}); p = d.get('position') or {}; q = x.get('param') or {}
    print(e['errorType'][:12], e.get('errorObjType'), e.get('net', ''), (round(p.get('x', 0) * .254, 2), round(p.get('y', 0) * .254, 2)), q.get('minDistance', ''), q.get('shouldBe', ''), d.get('obj1Suffix', '')[:30], d.get('obj2Suffix', '')[:30])
