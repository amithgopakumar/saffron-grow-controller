"""Hand-drawn fan-out of the USB-C pads (J2, rotated 180 so the pad row is at y=2476 and the
plug opening faces the top edge). Pitch 0.5 mm; tracks leave downward; vias 0.3/0.5 mm.
Writes usb_fanout.json: lines [net, layer, x1, y1, x2, y2, w], vias [net, x, y, hole, dia]."""
import json
Y = 2476
L, V = [], []
def run(net, pts, w, layer=1):
    for a, b in zip(pts, pts[1:]): L.append([net, layer, *a, *b, w])
run('GND', [(674, Y), (674, 2392)], 16); V.append(['GND', 674, 2392, 12, 24])
run('GND', [(926, Y), (926, 2392)], 16); V.append(['GND', 926, 2392, 12, 24])
run('VBUS', [(706, Y), (706, 2300)], 20); V.append(['VBUS', 706, 2300, 12, 24])
run('VBUS', [(894, Y), (894, 2300)], 20); V.append(['VBUS', 894, 2300, 12, 24])
run('VBUS', [(706, 2300), (894, 2300)], 24, layer=2)              # joins the two VBUS pads underneath
run('CC2', [(731, Y), (731, 2290)], 8)
run('CC1', [(849, Y), (849, 2445), (865, 2429), (865, 2290)], 8)
run('USB_DP', [(770, Y), (770, 2440), (758, 2428), (758, 2290)], 8); V.append(['USB_DP', 758, 2400, 12, 20])
run('USB_DP', [(810, Y), (810, 2340)], 8); V.append(['USB_DP', 810, 2340, 12, 20])
run('USB_DP', [(758, 2400), (810, 2340)], 8, layer=2)            # B6 to A6 underneath
run('USB_DM', [(790, Y), (790, 2420), (780, 2410), (780, 2290)], 8)
run('USB_DM', [(830, Y), (830, 2420), (842, 2408), (842, 2290)], 8)
run('USB_DM', [(780, 2290), (842, 2290)], 8)                      # A7 to B7, passing under the A6 via
json.dump(dict(lines=L, vias=V), open('usb_fanout.json', 'w'))
print(len(L), 'tracks', len(V), 'vias')
