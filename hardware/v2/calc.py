#!/usr/bin/env python3
"""Hand checks for v2, worst case where the datasheet gives a limit. These are calculations, not measurements."""
ROWS = []
def chk(what, got, limit, ok, src): ROWS.append((what, got, limit, 'NOTE' if ok is None else 'PASS' if ok else 'FAIL', src))      # NOTE = nothing to compare against, read the text
def par(a, b): return a * b / (a + b)
A = 50.0                                                     # assumed air temperature inside the box, C

# buck
r1, r2 = 82e3, 10e3
vmin, vtyp, vmax = [v * (1 + r1 * k / r2) for v, k in ((.581, .98), (.596, 1), (.611, 1.02))]
chk('5V_BUCK voltage', f'{vmin:.2f} / {vtyp:.2f} / {vmax:.2f} V', 'EN2 pin of U5: 7 V absolute', vmax < 7, 'TPS54202 VFB 0.581/0.596/0.611 V, 1 % resistors')
ibuck = 1.72e3 / 1.2e3 * 1.0 + 0.14
chk('Buck load, worst case', f'{ibuck:.2f} A', '2 A', ibuck < 2, 'U5 input limit 1.43 A max + relay module 0.14 A')
rip = (12 - vtyp) * vtyp / 12 / (10e-6 * 500e3)
chk('L1 peak current at that load', f'{ibuck + rip / 2:.2f} A', '4.9 A saturation', ibuck + rip / 2 < 4.9, f'ripple {rip:.2f} A at 500 kHz')
chk('L1 in an overload', '3.9 A (U1 limit, max)', '4.9 A saturation', 3.9 < 4.9, 'v1 inductor saturated at 1.95 A')
chk('U1 input voltage in a surge', '24.4 V (D1 clamp at 16.4 A)', '30 V absolute', 24.4 < 30, 'SMAJ15A, Littelfuse')
# input path
I = 10
p = I * I * .0031 * 1.5; chk('Q7 heat at 10 A', f'{p:.2f} W, {A + 55 * p:.0f} C junction', '150 C', A + 55 * p < 150, '3.1 mohm max at 10 V gate, x1.5 when hot, 55 C/W')
chk('Q7 gate voltage in a surge', '12.7 V (D6 max)', '20 V', 12.7 < 20, 'BZT52C12')
chk('F1 steady load', '10 A', '10.8 A (75 % of 15 A, x0.96 at 50 C)', 10 <= 15 * .75 * .96, 'Littelfuse ATOF 32 V sheet: about 96 % of the rating at 50 C')
chk('J1 current', '10 A', '20 A (UL group B)', 10 < 20, 'KF129-5.08')
# outputs
p = 25 * .0058 * 1.5; chk('Q1 to Q4 heat, 5 A steady', f'{p:.2f} W, {A + 75 * p:.0f} C junction', '150 C', A + 75 * p < 150, 'AON7524 5.8 mohm max at 2.5 V gate, x1.5 hot, 75 C/W')
p2 = 4 * .0058 * 1.5 + .5 * 12 * 2 * 1.8e-6 * 25e3
chk('Q2 heat, fan 2 A at 25 kHz', f'{p2:.2f} W, {A + 75 * p2:.0f} C junction', '150 C', A + 75 * p2 < 150, 'switching edges taken as 1.8 us in total from Qg 22 nC and 100 ohm')
chk('Q1 to Q4 gate drive', '3.3 V', '2.5 V specified point, 12 V limit', 2.5 <= 3.3 <= 12, 'RDS(on) is guaranteed at 2.5 V')
chk('J11 to J14, J17 with a 7.5 A fuse', '7.5 A', '10 A (UL)', 7.5 <= 10, 'KF128-5.08')
chk('C20 + C21 ripple, fan 2 A at half duty', '1.0 A', '1.7 A', 1.0 < 1.7, '850 mA each at 100 kHz; sharing between the two is assumed')
# charger and rails
vin = vmin - .45; vin2 = vtyp - .38
chk('U5 input on 12 V', f'{vin:.2f} V worst, {vin2:.2f} V typical', '4.35 V minimum', vin > 4.35, 'after D7; below 4.98 V charging may slow at full load')
chk('Charge current', f'{797 / 1818:.2f} / {890 / 1800:.2f} / {975 / 1782:.2f} A', '0.55 A for a 1000 mAh cell', 975 / 1782 <= .55, 'KISET 797/890/975, R36 1.8k')
chk('Input limit on 12 V', f'{1500 / 1212:.2f} / {1610 / 1200:.2f} / {1720 / 1188:.2f} A', '1.5 A', 1720 / 1188 < 1.5, 'KILIM 1500/1610/1720, R35 1.2k')
chk('Input limit on USB', '0.50 A max', '0.5 A', .5 <= .5, 'BQ24074 USB500 mode: EN1 high, EN2 low')
leak = .4 / 1e3
chk('D7 leakage that would lift EN2 to 0.4 V', f'{leak * 1e3:.1f} mA through R20', 'SS34 at 5 V, warm: not specified', None, 'v2 uses 1k, not 10k, for this reason; measure on the first board')
ven1 = 3.0 * 285 / 385; chk('EN1 high level, flat battery', f'{ven1:.2f} V', '1.4 V minimum', ven1 > 1.4, 'R40 100k against the 285k pull-down in U5')
p = (vmax - .3 - 4.3) * 1.0 + (4.4 - 3.4) * .5; chk('U5 heat, worst case', f'{p:.2f} W, {A + 44.5 * p:.0f} C junction', '125 C (it then cuts the charge)', A + 44.5 * p < 125, '1 A load and 0.5 A charge, 44.5 C/W')
p = (4.5 - 3.3) * .5; chk('U2 heat at 0.5 A', f'{p:.2f} W, {A + 62.9 * p:.0f} C junction', '125 C', A + 62.9 * p < 125, 'TLV1117LV33, 62.9 C/W')
chk('Lowest battery for a full 3.3 V', f'{3.3 + .23 + .05:.2f} V at 0.5 A', 'ESP32 needs 3.0 V', None, 'below that 3V3 follows the battery down; the ESP32 may brown out near 3.3 V; see OPEN_ITEMS')
dmin, dtyp, dmax = [v * (1 + 750 * k / 100) for v, k in ((.58, .98), (.595, 1), (.61, 1.02))]
chk('5V_DISP', f'{dmin:.2f} / {dtyp:.2f} / {dmax:.2f} V', '4.75 to 5.5 V (display minimum, U8 maximum)', dmin > 4.75 and dmax < 5.5, 'TPS61023 VFB 0.580/0.595/0.610 V, 1 % resistors')
ib = (.5 * 5 / .9 + .5 * 3.3) / 3.3; chk('Battery current, all peaks together', f'{ib:.2f} A', f'{.12 / .07:.2f} A (U6 may cut off), 2 A (J16)', ib < .12 / .07, 'display 0.5 A, 3V3 0.5 A, cell at 3.3 V; U6 120 mV min over 2 x 35 mohm in U7')
# sense pins
chk('V12_SENSE', f'{12 * 10 / 110:.2f} V at 12 V, {15 * 10 / 110:.2f} V at 15 V', '1.4 V for 5 ms after reset', 15 * 10 / 110 < 1.4, 'Espressif hardware design guidelines, ADC')
chk('VBAT_SENSE', f'{4.23 * 100 / 320:.2f} V at 4.23 V', '1.4 V for 5 ms after reset', 4.23 * 100 / 320 < 1.4, 'same')
chk('USB bulk capacitance', f'{2 * 4.7:.1f} uF', '10 uF', 2 * 4.7 <= 10, 'C16 + C17')
chk('I2C pull-up current', f'{3.3 / 4.7:.2f} mA', '3 mA', 3.3 / 4.7 < 3, '4.7k')

def width(i, rise=20, oz=1): return (i / (.048 * rise ** .44)) ** (1 / .725) / (1.378 * oz) * .0254   # mm, IPC-2221 outer layer
for i, what in ((15, 'J1, F1, Q7 (15 A fuse)'), (7.5, 'each output (7.5 A fuse)'), (1.5, '5 V paths')):
    chk(f'Track width, {what}', f'{width(i):.1f} mm in 1 oz, {width(i, oz=2):.1f} mm in 2 oz', '20 C rise', None, 'IPC-2221 formula for outer layers; use pours where they fit')

if __name__ == '__main__':
    for r in ROWS: print(r[3], '|', r[0], '|', r[1], '|', r[2], '|', r[4])
    print(sum(r[3] == 'PASS' for r in ROWS), 'pass,', sum(r[3] == 'NOTE' for r in ROWS), 'notes,', sum(r[3] == 'FAIL' for r in ROWS), 'fail')
