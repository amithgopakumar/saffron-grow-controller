#!/usr/bin/env python3
"""Saffron Grow Controller v2: the five sheets, drawn block by block.   python3 sheets.py -> plan.json"""
import json, sys
from draw import Sheet, SYM, cross_references, plan
import netlist as N

if 'SCREW_M3' not in SYM: SYM['SCREW_M3'] = dict(name='Screw-Hole-M3', fp='Screw-Hole-M3', bb=[-12, 0, 12, 26], pins=[['1', '1', 0, -10, 270, 10]])
L = lambda ref: N.PARTS[ref]['lcsc']


def V(s, ref, x, top, **k): return s.vert(ref, L(ref), x, top, **k)


def A(s, ref, x, y, rot=0, mirror=False): s.part(ref, L(ref), x, y, rot, mirror)


# ============================ 1. POWER INPUT ============================
s = Sheet(1, '1_Power_Input', 'POWER INPUT')
s.frame('12 V INPUT, FUSE AND REVERSE POLARITY', 45, 1085, 1010, 330)
A(s, 'J1', 100, 975, mirror=True)
A(s, 'F1', 240, 975)
A(s, 'Q7', 430, 975, mirror=True)
s.wire('J1.1', 'F1.1', net='VIN_RAW', show=True)
s.wire('F1.1', 'F1.2'); s.wire('F1.3', 'F1.4')
s.wire('J1.2', (140, 970), (140, 930)); s.gnd(140, 930)
s.wire('F1.3', 'Q7.7', net='VIN_FUSED', show=True); s.wire('Q7.5', 'Q7.9'); s.wire('Q7.1', 'Q7.3')
s.wire('Q7.2', (985, 980)); s.pwr('V12', 985, 980)
s.wire('Q7.4', (480, 960), (480, 900), net='QRP_G')
V(s, 'R17', 480, 900)
A(s, 'D6', 530, 940, 90)
s.wire('D6.1', (530, 980)); s.wire('D6.2', (530, 900), (480, 900))
for ref, x in [('D1', 610), ('C20', 700), ('C21', 790), ('C3', 890)]: V(s, ref, x, 980)
s.notes(60, 850, ['Fit a 15 A blade fuse in F1. Total load 10 A at most.', 'Q7 blocks a reversed supply; D6 protects its gate.', 'D1 clamps surges near 24 V. Use a 12 V supply only.'])

s.frame('5 V BUCK CONVERTER (SET TO 5.48 V)', 45, 735, 1010, 370)
s.pwr('V12', 110, 640); s.wire((110, 640), (110, 620), (355, 620), (355, 570), 'U1.3')
A(s, 'U1', 420, 560, 180, True)
V(s, 'C1', 150, 620); V(s, 'C2', 230, 620)
s.wire('U1.1', (360, 550), (360, 530)); s.gnd(360, 530)
s.wire('U1.2', (335, 560), (335, 430), (620, 430), net='SW5', show=True)
A(s, 'L1', 640, 430)
A(s, 'C4', 520, 500, 90)
s.wire('U1.6', (520, 550), 'C4.1', net='BOOT5'); s.wire('C4.2', (520, 430))
s.wire('U1.4', (650, 570), net='FB5', show=True)
s.wire('L1.2', (760, 430), (760, 640)); s.wire((580, 640), (985, 640)); s.pwr('5V_BUCK', 985, 640)
A(s, 'R1', 580, 610, 90); s.wire((580, 640), 'R1.1'); s.wire('R1.2', (580, 570))
V(s, 'R2', 580, 570)
A(s, 'C14', 650, 605, 90); s.wire((650, 640), 'C14.1'); s.wire('C14.2', (650, 570))
V(s, 'C5', 820, 640); V(s, 'C6', 910, 640)
s.notes(60, 415, ['EN is left open: the chip pulls it up itself. Its limit is 7 V, so never tie it to 12 V.', '5.48 V minus the D7 drop on sheet 2 leaves about 5.0 V for the charger.'])
s.noconn('U1', 5)

s.frame('12 V SENSE', 1075, 1085, 535, 330)
s.pwr('V12', 1130, 1030); s.wire((1130, 1030), (1130, 1015))
A(s, 'R18', 1130, 995, 90); s.wire('R18.2', (1130, 950)); V(s, 'R19', 1130, 950)
s.wire((1130, 950), (1290, 950)); V(s, 'C15', 1220, 950); s.port('V12_SENSE', 1290, 950, 'R', 'OUT')
s.notes(1090, 840, ['12.0 V reads 1.09 V, under the 1.4 V reset limit of the pin.', 'The firmware can tell when the 12 V supply fails.', 'Fit C15 close to the ESP32 pin.'])

s.frame('POWER RAILS', 1075, 735, 535, 370)
for k, row in enumerate([('RAIL', 'VOLTAGE', 'MOST CURRENT', 'USED BY'), ('V12', '12 V', '10 A', 'all 12 V loads'), ('5V_BUCK', '5.48 V', '1.5 A', 'input select (sheet 2)'),
                         ('5V_IN', '4.8 to 5.3 V', '1.5 A', 'charger, relay module'), ('VSYS', '4.4 V or battery', '1.5 A', 'regulator, display boost'), ('3V3', '3.3 V', '0.8 A', 'ESP32, SD card'),
                         ('3V3_EXT', '3.3 V', '0.15 A', 'sensor connectors'), ('5V_DISP', '5.06 V', '0.5 A', 'Nextion display'), ('VBAT', '3.0 to 4.2 V', '1.5 A', 'one LiPo cell')]):
    for x, t in zip((1090, 1170, 1290, 1400), row): s.text(x, 685 - 17 * k, t, 10, bold=k == 0)
s.notes(1090, 515, ['On battery the ESP32, display, SD card and sensors keep running.', 'The 12 V loads and the relay module stop.', '', 'Outputs: 5 A at most each, 10 A together.',
                    'Fan output with 25 kHz PWM: 2 A at most', '(ripple current limit of C20 and C21).'])

# ============================ 2. BATTERY BACKUP ============================
s = Sheet(2, '2_Battery_Backup', 'BATTERY BACKUP')
s.frame('INPUT SELECT: 12 V BUCK OR USB', 45, 1085, 520, 370)
s.pwr('5V_BUCK', 90, 1020); s.wire((90, 1020), (90, 990), (140, 990))
A(s, 'D7', 160, 990, 180)
s.wire('D7.1', (480, 990)); s.pwr('5V_IN', 480, 990)
A(s, 'Q8', 300, 850, 270)
s.wire((110, 990), (110, 815), (300, 815)); s.wire((300, 815), 'Q8.1')
V(s, 'R20', 180, 815)
s.pwr('VBUS', 180, 890); s.wire((180, 890), (180, 860), 'Q8.3')
s.wire('Q8.2', (380, 860), (380, 990))
V(s, 'C17', 450, 990)
s.notes(250, 785, ['Q8 is off while the 12 V buck runs,', 'so the board never drives the USB port.', 'R20 is low so D7 leakage cannot switch Q8 off.'])

s.frame('LIPO CHARGER AND POWER PATH', 585, 1085, 1025, 430)
A(s, 'U5', 1000, 870)
s.pwr('5V_IN', 640, 1020); s.wire((640, 1020), (640, 1000), (920, 1000), (920, 945), 'U5.13')
s.wire('U5.12', (740, 925), net='BQ_ILIM', show=True); V(s, 'R35', 740, 925)
s.wire('U5.16', (820, 855), net='BQ_ISET', show=True); V(s, 'R36', 820, 855)
s.wire('U5.1', (890, 835), net='BQ_TS'); V(s, 'R37', 890, 835)
s.wire('U5.2', (930, 805), (930, 795)); s.wire('U5.3', (930, 795), (930, 745), (640, 745)); s.pwr('VBAT', 640, 765); s.wire((640, 765), (640, 745))
s.wire('U5.10', (1080, 945), (1080, 1020)); s.wire('U5.11', (1070, 935), (1070, 945))
s.wire((1080, 1020), (1580, 1020)); s.pwr('VSYS', 1580, 1020)
for r, d, x, pin, y in [('R38', 'D8', 1150, 9, 915), ('R39', 'D9', 1240, 7, 895)]:
    A(s, r, x, 990, 90); s.wire((x, 1020), f'{r}.1')
    a = '1' if d == 'D8' else '2'; k = '2' if a == '1' else '1'
    A(s, d, x, 945, 270)
    s.wire(f'{r}.2', f'{d}.{a}'); s.wire(f'{d}.{k}', (x, y), f'U5.{pin}')
A(s, 'R40', 1330, 990, 90); s.wire((1330, 1020), 'R40.1'); s.wire('R40.2', (1330, 875))
A(s, 'Q9', 1430, 835)
s.wire('U5.6', (1440, 875), 'Q9.3', net='BQ_EN1', show=True)
s.wire('U5.5', (1370, 865), (1370, 835), 'Q9.1'); s.pwr('5V_BUCK', 1370, 815, 180); s.wire((1370, 835), (1370, 815))
s.wire('Q9.2', (1440, 805)); s.gnd(1440, 805)
s.wire('U5.4', (1090, 825), (1090, 795), 'U5.8'); s.wire('U5.17', (1090, 805)); s.wire((1090, 795), (1090, 775)); s.gnd(1090, 775)
V(s, 'C18', 1540, 1020)
V(s, 'C19', 700, 745)
s.noconn('U5', 14, 15)
s.notes(1140, 735, ['12 V present: input limit 1.3 A (R35).  USB only: 500 mA (EN1 high, EN2 low).', 'Charge current 0.5 A (R36). Use a cell of 1000 mAh or more.', 'R37 stands in for a battery thermistor: charge only between 0 and 45 C.', 'Without 12 V or USB, VSYS runs from the battery.'])

s.frame('BATTERY PROTECTION', 45, 695, 520, 340)
A(s, 'J16', 90, 600, mirror=True)
s.wire('J16.1', (150, 605), (150, 650), (535, 650)); s.pwr('VBAT', 535, 650)
s.wire('J16.2', (135, 595), (135, 495), 'U7.2', net='BAT_N', show=True); s.wire('U7.2', 'U7.3')
A(s, 'U6', 270, 570, 180)
A(s, 'R45', 180, 620, 90); s.wire((180, 650), 'R45.1'); s.wire('R45.2', (180, 570), 'U6.5', net='BP_VCC')
V(s, 'C22', 180, 570, bottom_gnd=False); s.wire('C22.2', (180, 495))
s.wire('U6.6', (215, 560), (215, 495))
A(s, 'U7', 480, 500, 180, True)
s.wire('U6.1', (360, 560), (360, 515), 'U7.4', net='BP_OD')
A(s, 'R46', 395, 570); s.wire('U6.2', 'R46.1', net='BP_CS'); s.wire('R46.2', (430, 570), (430, 560)); s.gnd(430, 560)
s.wire('U6.3', (325, 580), (325, 610), (545, 610), (545, 515), 'U7.5', net='BP_OC')
s.wire('U7.1', (435, 485), (435, 450), (525, 450), (525, 485), 'U7.8', net='BP_D')
s.wire('U7.6', 'U7.7'); s.wire('U7.7', (535, 495), (535, 475)); s.gnd(535, 475)
s.noconn('U6', 4)
s.notes(60, 425, ['Pin 1 is battery plus. Check the plug first: LiPo makers differ.', 'Unplug the battery to switch the board off completely.', 'After fitting a battery, apply 12 V or USB once to wake U6.'])

s.frame('3.3 V REGULATOR', 685, 635, 480, 280)
A(s, 'U2', 860, 520)
s.pwr('VSYS', 720, 560); s.wire((720, 560), (720, 540), 'U2.3'); V(s, 'C23', 750, 540)
s.wire('U2.1', (860, 475)); s.gnd(860, 475)
s.wire('U2.2', (1130, 540)); s.pwr('3V3', 1130, 560); s.wire((1130, 560), (1130, 540)); s.wire('U2.4', (920, 530), (920, 540))
V(s, 'C7', 950, 540); V(s, 'C8', 1030, 540)
A(s, 'R3', 1110, 510, 90); s.wire((1110, 540), 'R3.1')
A(s, 'D4', 1110, 460, 270); s.wire('R3.2', 'D4.1'); s.wire('D4.2', (1110, 430)); s.gnd(1110, 430)

s.frame('5 V BOOST FOR THE DISPLAY', 1185, 635, 425, 420)
A(s, 'U8', 1390, 420)
s.pwr('VSYS', 1215, 440); s.wire((1215, 440), (1215, 290), (1360, 290)); s.wire((1215, 410), 'U8.3')
s.wire('U8.2', (1340, 420), (1340, 410))
V(s, 'C24', 1250, 410)
A(s, 'L2', 1380, 290); s.wire('L2.2', (1470, 290), (1470, 420), 'U8.5', net='SW_DISP', show=True)
s.wire('U8.4', (1440, 410), (1440, 390)); s.gnd(1440, 390)
s.wire('U8.6', (1450, 430), (1450, 590)); s.wire((1290, 590), (1590, 590)); s.pwr('5V_DISP', 1590, 590)
A(s, 'R47', 1290, 560, 90); s.wire((1290, 590), 'R47.1'); s.wire('R47.2', (1290, 525)); V(s, 'R48', 1290, 525)
s.wire('U8.1', (1340, 430), (1340, 525), (1290, 525), net='FB_DISP', show=True)
V(s, 'C25', 1490, 590); V(s, 'C26', 1555, 590)

s.frame('BATTERY SENSE', 45, 335, 460, 295)
s.pwr('VBAT', 100, 285); s.wire((100, 285), (100, 270))
A(s, 'R49', 100, 250, 90); s.wire('R49.2', (100, 205)); V(s, 'R50', 100, 205)
s.wire((100, 205), (260, 205)); V(s, 'C27', 190, 205); s.port('VBAT_SENSE', 260, 205, 'R', 'OUT')
s.notes(60, 85, ['4.2 V reads 1.31 V, 3.0 V reads 0.94 V (x 0.3125).'])

# ============================ 3. CONTROLLER ============================
s = Sheet(3, '3_Controller', 'CONTROLLER')
s.frame('ESP32-S3 MODULE', 45, 1085, 900, 620)
A(s, 'U3', 510, 790)
s.wire('U3.2', (360, 825), (360, 960), (100, 960)); s.pwr('3V3', 100, 960)
for r, x in [('C9', 130), ('C10', 205), ('C11', 280)]: V(s, r, x, 960)
s.wire('U3.1', (405, 835), (405, 990), (650, 990), (650, 850)); s.wire('U3.41', (650, 850)); s.wire('U3.40', (650, 835), (650, 850))
s.wire((650, 990), (800, 990), (800, 960)); s.gnd(800, 960)
left = {3: ('EN', 'IN'), 4: ('DHT_DATA', 'BI'), 5: ('DS_DATA', 'BI'), 6: ('V12_SENSE', 'IN'), 7: ('VBAT_SENSE', 'IN'), 10: ('NEX_TX', 'OUT'), 11: ('NEX_RX', 'IN'),
        12: ('SDA', 'BI'), 13: ('USB_DM', 'BI'), 14: ('USB_DP', 'BI')}
right = {27: ('BOOT', 'IN'), 31: ('SD_CS', 'OUT'), 32: ('SD_SCK', 'OUT'), 33: ('SD_MOSI', 'OUT'), 34: ('SD_MISO', 'IN'), 35: ('EXP3', 'BI'), 36: ('U0RX', 'IN'),
         37: ('U0TX', 'OUT'), 38: ('EXP2', 'BI'), 39: ('EXP1', 'BI')}
down = {17: ('SCL', 'OUT'), 18: ('IO_HEAT', 'OUT'), 19: ('IO_FAN', 'OUT'), 20: ('IO_MIST', 'OUT'), 21: ('IO_LIGHT', 'OUT'), 22: ('IO_RLY1', 'OUT'), 23: ('IO_RLY2', 'OUT'),
        24: ('LED_STAT', 'OUT'), 25: ('EXP4', 'BI')}
for m, side, dx, dy in [(left, 'L', -15, 0), (right, 'R', 15, 0), (down, 'D', 0, -15)]:
    for n, (net, way) in m.items():
        x, y = s.pin('U3', n); s.wire((x, y), (x + dx, y + dy)); s.port(net, x + dx, y + dy, side, way)
s.noconn('U3', 8, 9, 15, 16, 26, 28, 29, 30)
s.notes(60, 560, ['IO35, IO36 and IO37 belong to the PSRAM inside the N16R8 module.', 'IO3, IO45 and IO46 are boot strapping pins, left at their defaults.', 'IO15 and IO16 are free.',
                  'IO6 and IO7 are new in v2. All other pins are as in v1,', 'so the v1 firmware runs unchanged.'])

s.frame('RESET AND BOOT', 965, 1085, 645, 300)
for r, c, sw, net, x in [('R4', 'C12', 'SW1', 'EN', 1010), ('R5', None, 'SW2', 'BOOT', 1340)]:
    s.pwr('3V3', x, 1030); A(s, r, x, 1000, 90); s.wire((x, 1030), f'{r}.1'); s.wire(f'{r}.2', (x, 950))
    A(s, sw, x + 140, 940); s.wire((x, 950), f'{sw}.1')
    s.wire((x + 95, 950), (x + 95, 985), (x + 190, 985)); s.port(net, x + 190, 985, 'R', 'OUT')
    s.wire(f'{sw}.4', (x + 170, 920), (x + 170, 890)); s.gnd(x + 170, 890)
    s.noconn(sw, 2, 3)
    if c: V(s, c, x, 950)
s.notes(1340, 830, ['BOOT is also the user button.', 'Do not add a large capacitor here.'])
s.notes(980, 830, ['10k and 1 uF as Espressif recommends.'])

s.frame('USB-C', 965, 765, 645, 390)
A(s, 'J2', 1040, 585, mirror=True)
s.wire('J2.A1B12', (1085, 640), (1085, 660), (1150, 660), (1150, 650)); s.gnd(1150, 650)
s.wire('J2.A4B9', (1100, 630), (1100, 710), (1400, 710)); s.pwr('VBUS', 1400, 710)
V(s, 'C16', 1250, 710)
s.wire('J2.B4A9', (1105, 540), (1105, 520)); s.pwr('VBUS', 1105, 520, 180)
s.wire('J2.B1A12', (1085, 530), (1085, 480)); s.gnd(1085, 480)
s.wire('J2.4', (995, 560), (995, 480)); 
for n in ('3', '2', '1'): s.wire(f'J2.{n}', (995, s.pin('J2', n)[1]))
s.gnd(995, 480)
s.wire('J2.B7', (1095, 600), (1095, 580), 'J2.A7'); s.wire((1095, 600), 'U4.1', net='USB_CON_DM')
s.wire('J2.A6', (1115, 590), (1115, 570), 'J2.B6'); s.wire((1115, 580), 'U4.3', net='USB_CON_DP')
s.wire('J2.B5', (1160, 550), net='CC2', show=True); V(s, 'R8', 1160, 550)
s.wire('J2.A5', (1220, 610), (1220, 550), net='CC1'); V(s, 'R7', 1220, 550)
A(s, 'U4', 1310, 590)
s.wire('U4.2', (1260, 590), (1260, 535)); s.gnd(1260, 535)
s.wire('U4.5', (1400, 590), (1400, 710))
A(s, 'R29', 1460, 600); s.wire('U4.6', 'R29.1', net='USB_CON_DM'); s.wire('R29.2', (1490, 600)); s.port('USB_DM', 1490, 600, 'R', 'BI')
A(s, 'R30', 1460, 550); s.wire('U4.4', (1365, 580), (1365, 550), 'R30.1', net='USB_CON_DP'); s.wire('R30.2', (1490, 550)); s.port('USB_DP', 1490, 550, 'R', 'BI')
s.noconn('J2', 'B8', 'A8')
s.notes(980, 425, ['D- is IO19, D+ is IO20. Route them as a 90 ohm pair.', 'Put U4 at the connector and R29, R30 at the ESP32.', 'R7 and R8 ask the USB source for 5 V.  Fit C16 next to J2.'])

s.frame('SERIAL PORT', 45, 445, 280, 230)
A(s, 'J3', 280, 340, 0)
s.wire('J3.1', (240, 350), (240, 390), (80, 390), (80, 380)); s.gnd(80, 380)
A(s, 'R51', 190, 340); s.wire('R51.2', 'J3.2', net='U0TX_H'); s.wire('R51.1', (160, 340)); s.port('U0TX', 160, 340, 'L', 'IN')
s.wire('J3.3', (240, 330), (240, 300), (160, 300)); s.port('U0RX', 160, 300, 'L', 'OUT')
s.notes(60, 245, ['3.3 V levels only.', 'Order: GND, TX, RX.'])

s.frame('EXPANSION', 345, 445, 280, 230)
A(s, 'J4', 580, 340)
s.pwr('3V3', 520, 400); s.wire((520, 400), (520, 365), 'J4.1')
for n, net in [(3, 'EXP1'), (4, 'EXP2'), (5, 'EXP3'), (6, 'EXP4')]:
    x, y = s.pin('J4', n); s.wire((x, y), (470, y)); s.port(net, 470, y, 'L', 'BI')
s.wire('J4.2', (370, 355), (370, 340)); s.gnd(370, 340)
s.notes(360, 245, ['Direct ESP32 pins: 3.3 V only, not 5 V tolerant.', 'Up to 100 mA from 3V3.'])

s.frame('STATUS LED', 645, 445, 280, 230)
s.port('LED_STAT', 760, 380, 'L', 'IN'); s.wire((760, 380), (800, 380)) ; s.wire((800, 380), (800, 370))
A(s, 'R6', 800, 350, 90)
A(s, 'D5', 800, 300, 270); s.wire('R6.2', 'D5.2'); s.wire('D5.1', (800, 270)); s.gnd(800, 270)

# ============================ 4. SENSORS, DISPLAY, SD CARD ============================
s = Sheet(4, '4_Sensors_Display_SD', 'SENSORS, DISPLAY AND SD CARD')
s.frame('SENSOR SUPPLY', 45, 1085, 440, 250)
s.pwr('3V3', 90, 1020); s.wire((90, 1020), (90, 995), (105, 995))
A(s, 'F6', 140, 1000)
s.wire('F6.2', (400, 995)); s.pwr('3V3_EXT', 400, 1015); s.wire((400, 1015), (400, 995)); V(s, 'C28', 250, 995); V(s, 'C29', 330, 995)
s.notes(60, 880, ['A shorted sensor cable trips F6; the controller keeps running.', 'Sensors on this rail: 150 mA at most in total.', 'Fit C29 next to J5.'])

s.frame('AIR AND TRAY SENSORS', 505, 1085, 640, 430)
s.pwr('3V3_EXT', 560, 1030); s.wire((560, 1030), (560, 1010), (1040, 1010))
A(s, 'R9', 640, 980, 90); s.wire((640, 1010), 'R9.1'); A(s, 'R10', 720, 980, 90); s.wire((720, 1010), 'R10.1')
A(s, 'U9', 860, 870)
s.port('DHT_DATA', 610, 880, 'L', 'BI'); s.wire((610, 880), 'U9.1'); s.wire('R9.2', (640, 880))
s.port('DS_DATA', 610, 860, 'L', 'BI'); s.wire((610, 860), 'U9.3'); s.wire('R10.2', (720, 860))
s.wire('U9.2', (800, 870), (800, 820)); s.gnd(800, 820)
s.wire('U9.5', (920, 870), (920, 1010))
A(s, 'J5', 1095, 930); A(s, 'J6', 1095, 800)
s.wire('U9.6', (980, 880), (980, 930), 'J5.2', net='DHT_DATA', show=True); s.wire('U9.4', (980, 860), (980, 800), 'J6.2', net='DS_DATA', show=True)
s.wire((1040, 1010), (1040, 940), 'J5.1'); s.wire((1040, 940), (1040, 810), 'J6.1')
s.wire('J5.3', (1060, 920), (1060, 900)); s.gnd(1060, 900); s.wire('J6.3', (1060, 790), (1060, 770)); s.gnd(1060, 770)
s.notes(520, 720, ['J5 DHT22 and J6 DS18B20: 3V3, DATA, GND. Keep the DHT22 cable short at 3.3 V.', 'U9 takes static shocks from the cables. Fit it at the connectors.'])

s.frame('LIGHT SENSOR AND QWIIC', 45, 815, 440, 470)
s.frame('NEXTION DISPLAY', 1165, 1085, 445, 250)
A(s, 'J9', 1540, 980)
s.wire('J9.1', (1490, 995), (1490, 1045), (1400, 1045), (1400, 1035)); s.gnd(1400, 1035)
s.port('NEX_TX', 1330, 985, 'L', 'IN'); s.wire((1330, 985), 'J9.2')
s.wire('J9.3', (1350, 975), (1350, 950), (1330, 950)); s.port('NEX_RX', 1330, 950, 'L', 'OUT')
s.wire('J9.4', (1500, 965), (1500, 930)); s.pwr('5V_DISP', 1500, 930, 180)
s.notes(1180, 890, ['Pin order now matches the display: GND, RX, TX, +5V.', 'v1 used 5V, GND, TX, RX: re-crimp a v1 cable.', 'Display signals are 3.3 V, so no level shifter is needed.'])

# I2C block
s.pwr('3V3_EXT', 90, 760); s.wire((90, 760), (90, 740), (300, 740))
A(s, 'R11', 170, 710, 90); s.wire((170, 740), 'R11.1'); A(s, 'R12', 240, 710, 90); s.wire((240, 740), 'R12.1')
A(s, 'U10', 300, 620)
s.port('SDA', 140, 630, 'L', 'BI'); s.wire((140, 630), 'U10.1'); s.wire('R11.2', (170, 630))
s.port('SCL', 140, 610, 'L', 'BI'); s.wire((140, 610), 'U10.3'); s.wire('R12.2', (240, 610))
s.wire('U10.2', (250, 620), (250, 575)); s.gnd(250, 575)
s.wire((300, 740), (420, 740)); s.wire('U10.5', (360, 620), (360, 740))
A(s, 'J7', 445, 510); A(s, 'J8', 240, 460, 0)
s.wire('U10.6', (380, 630), (380, 500), 'J7.4', net='SDA', show=True); s.wire('U10.4', (370, 610), (370, 510), 'J7.3', net='SCL', show=True)
s.wire((420, 740), (420, 530), 'J7.1'); s.wire('J7.2', (410, 520), (410, 490)); s.wire('J7.5', (410, 490), (410, 470)); s.gnd(410, 470)
s.wire('J8.3', (245, 500), (380, 500)); s.wire('J8.4', (255, 490), (330, 490), (330, 510), (370, 510))
s.wire('J8.2', (235, 540), (420, 540)) ; s.wire('J8.1', (225, 520), (205, 520), (205, 475))
s.wire((205, 475), (160, 475), (160, 460)); s.gnd(160, 460)
s.wire('J8.5', (290, 475), (290, 440)); s.gnd(290, 440)
s.notes(60, 385, ['J7 BH1750 (GY-302): 3V3, GND, SCL, SDA, ADDR. ADDR low = 0x23.', 'J8 Qwiic: GND, 3V3, SDA, SCL.'])

s.frame('MICRO SD CARD', 505, 635, 1105, 400)
A(s, 'J10', 1240, 420)
s.pwr('3V3', 560, 580); s.wire((560, 580), (560, 560), (1420, 560))
rows = {7: ('SD_MISO', 'OUT', 'R14', 660), 8: ('SD_D1', None, 'R15', 730), 1: ('SD_D2', None, 'R16', 800), 2: ('SD_CS', 'IN', 'R13', 870), 3: ('SD_MOSI', 'IN', 'R52', 940), 5: ('SD_SCK', 'IN', None, None)}
for n, (net, way, r, x) in rows.items():
    px, py = s.pin('J10', n)
    if way: s.wire((px, py), (620, py)); s.port(net, 620, py, 'L', way)
    else: s.wire((px, py), (x, py), net=net, show=True)
    if r: A(s, r, x, 530, 90); s.wire((x, 560), f'{r}.1'); s.wire(f'{r}.2', (x, py))
s.wire('J10.4', (1350, 450), (1350, 560)); V(s, 'C13', 1420, 560); s.wire((1420, 560), (1500, 560)); V(s, 'C30', 1500, 560)
s.wire('J10.6', (1350, 390), (1350, 340)); s.gnd(1350, 340)
s.wire('J10.10', (1245, 335), (1255, 335)); s.wire('J10.11', (1255, 335), (1255, 325)); s.gnd(1255, 325)
s.wire('J10.13', (1245, 505), (1255, 505), 'J10.12'); s.wire((1255, 505), (1330, 505), (1330, 490)); s.gnd(1330, 490)
s.noconn('J10', 9)
s.notes(520, 285, ['SPI mode. Every data line has a 10k pull-up, as the SD guidelines ask.', 'C30 covers the card write peaks. Fit C13 and C30 next to the socket.'])

# ============================ 5. OUTPUTS ============================
s = Sheet(5, '5_Outputs', 'OUTPUTS')
for i, (name, io) in enumerate(N.CH, 1):
    ox, oy = {1: (45, 1085), 2: (835, 1085), 3: (45, 680), 4: (835, 680)}[i]
    w = 770
    s.frame({'HEAT': 'OUTPUT 1: HEATER', 'FAN': 'OUTPUT 2: FAN (25 kHz PWM)', 'MIST': 'OUTPUT 3: MISTER', 'LIGHT': 'OUTPUT 4: GROW LIGHT (2 kHz PWM)'}[name], ox, oy, w, 390)
    y = oy - 75
    F, Q, RG, RP, D, RL, DL, J = f'F{i + 1}', f'Q{i}', f'R{19 + 2 * i}', f'R{20 + 2 * i}', f'D{10 + i}', f'R{30 + i}', f'D{20 + i}', f'J{10 + i}'
    A(s, F, ox + 120, y - 5)
    s.pwr('V12', ox + 45, y + 20); s.wire((ox + 45, y + 20), (ox + 45, y), f'{F}.1'); s.wire(f'{F}.1', f'{F}.2'); s.wire(f'{F}.3', f'{F}.4')
    if name == 'HEAT':
        A(s, 'J17', ox + 260, y - 35, 90, True)
        s.wire(f'{F}.3', (ox + 235, y), (ox + 235, y - 15), 'J17.1', net='HEAT_FUSED', show=True)
        s.wire('J17.2', (ox + 285, y - 15), (ox + 285, y), (ox + 660, y)); s.pwr('V12_HEAT', ox + 330, y)
    else:
        s.wire(f'{F}.3', (ox + 660, y)); s.pwr(f'V12_{name}', ox + 330, y)
    yo = y - 110                                             # output node, joins the MOSFET drain
    A(s, Q, ox + 390, yo - 70, 270, True)
    s.wire(f'{Q}.5', f'{Q}.9'); s.wire((ox + 390, yo - 40), (ox + 390, yo), (ox + 660, yo), net=f'OUT{i}', show=True)
    s.wire(f'{Q}.1', f'{Q}.3'); s.wire((ox + 390, yo - 100), (ox + 390, yo - 115)); s.gnd(ox + 390, yo - 115)
    gy = yo - 115
    s.port(io, ox + 130, gy, 'L', 'IN'); A(s, RG, ox + 180, gy); s.wire((ox + 130, gy), f'{RG}.1')
    s.wire(f'{RG}.2', (ox + 370, gy), f'{Q}.4', net=f'G{i}', show=True); V(s, RP, ox + 270, gy)
    # LED and flyback diode between the fused supply and the output
    A(s, RL, ox + 470, y - 35, 90); s.wire((ox + 470, y), f'{RL}.1'); A(s, DL, ox + 470, y - 85, 270); s.wire(f'{RL}.2', f'{DL}.2'); s.wire(f'{DL}.1', (ox + 470, yo))
    A(s, D, ox + 560, y - 60, 90); s.wire((ox + 560, y), f'{D}.2'); s.wire(f'{D}.1', (ox + 560, yo))
    A(s, J, ox + 720, y - 55); a, b = s.pin(J, 1), s.pin(J, 2)
    s.wire((ox + 660, y), (ox + 660, a[1]), a); s.wire((ox + 660, yo), (ox + 660, b[1]), b)
    if name == 'HEAT':
        s.notes(ox + 420, gy + 10, ['J17: fit a normally closed thermal switch on the heater', '(10 A at 12 V DC), or the heater stays off.', 'It cuts the heater even if Q1 fails shorted.'])
    else:
        s.notes(ox + 420, gy + 10, ['5 A at most.' if name != 'FAN' else '2 A at most with 25 kHz PWM, 5 A when fully on.', 'Fit a fuse to suit the load, 7.5 A at most.'])

s.frame('RELAY MODULE', 45, 275, 620, 253)
A(s, 'J15', 610, 175)
for k, q, gy, qx in [(1, 'Q5', 215, 320), (2, 'Q6', 115, 440)]:
    rg, rp = f'R{39 + 2 * k}', f'R{40 + 2 * k}'
    s.port(f'IO_RLY{k}', 150, gy, 'L', 'IN'); A(s, rg, 190, gy); s.wire((150, gy), f'{rg}.1')
    A(s, q, qx, gy); s.wire(f'{rg}.2', f'{q}.1', net=f'G{4 + k}'); V(s, rp, 245, gy)
    s.wire(f'{q}.2', (qx + 10, gy - 30)); s.gnd(qx + 10, gy - 30)
s.wire('Q5.3', (330, 250), (550, 250), (550, 180), 'J15.2', net='RLY1_IN', show=True)
s.wire('Q6.3', (450, 170), 'J15.3', net='RLY2_IN', show=True)
s.wire('J15.1', (570, 190), (570, 220), (480, 220), (480, 210)); s.gnd(480, 210)
s.wire('J15.4', (570, 160), (570, 135)); s.pwr('5V_IN', 570, 135, 180)

s.frame('MOUNTING HOLES', 685, 275, 235, 253)
for k in range(1, 5):
    A(s, f'H{k}', 715 + 55 * (k - 1), 150); s.wire(f'H{k}.1', (715 + 55 * (k - 1), 120))
s.wire((715, 120), (880, 120)); s.wire((800, 120), (800, 100)); s.gnd(800, 100)

if __name__ == '__main__':
    alone = cross_references()
    drawn = {r for s in Sheet.all for r in s.parts}
    print('drawn', len(drawn), 'missing', sorted(set(N.PARTS) - drawn), 'extra', sorted(drawn - set(N.PARTS)))
    print('sheet tags used on one sheet only:', sorted(alone))
    json.dump(plan(), open('plan.json', 'w'))
