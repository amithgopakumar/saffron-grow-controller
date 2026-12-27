#!/usr/bin/env python3
"""Saffron Grow Controller v2: every part and the net on every pin.

This is the reference the drawn schematic is checked against (verify.py). It is written by hand from the
datasheets, separately from the drawing code in sheets.py, so a wiring slip in either one shows up.
A pin listed as NC is left open on purpose; the reason is in NC_WHY.
Designators from v1 are kept wherever the part still does the same job.
"""
NC = 'NC'
PARTS = {}      # ref -> dict(lcsc, value, note, pins)


def P(ref, lcsc, value, pins, note=''):
    assert ref not in PARTS, ref
    PARTS[ref] = dict(lcsc=lcsc, value=value, note=note, pins={str(k): v for k, v in pins.items()})


def two(ref, lcsc, value, a, b, note=''): P(ref, lcsc, value, {1: a, 2: b}, note)


# ---- library numbers (LCSC)
R22, R100, R499, R1k, R4k7, R5k1, R10k, R82k, R100k, R220k = 'C25092', 'C25076', 'C4125', 'C11702', 'C25900', 'C25905', 'C25744', 'C4142', 'C25741', 'C25767'
R_ILIM, R_ISET, R_BST = 'C25862', 'C25871', 'C122545'              # 1.2k, 1.8k, 750k
C100n = 'C307331'            # 100 nF 50 V X7R 0402 (v1 used a 16 V part, also on the 12 V rail)
C100p, C4u7, C10u, C22u, C10u50, C470u, C1u = 'C1546', 'C19666', 'C19702', 'C45783', 'C13585', 'C2905295', 'C52923'
LED_G, LED_R = 'C12624', 'C2286'
SS34, SS54, AO3400, AO3401 = 'C8678', 'C22452', 'C20917', 'C15127'
HOLDER, TERM2, TERM_IN = 'C352820', 'C474952', 'C475092'      # KF129 at the input: 20 A by UL; KF128 is 10 A by UL
HDR3, HDR4, HDR5, HDR6 = 'C2937625', 'C2691448', 'C492404', 'C492405'
ESD, TACT = 'C2827654', 'C318884'
L_BUCK, L_BOOST = 'C167223', 'C167203'      # FXL0630-100-M: 4.9 A saturation, above the buck's 3.9 A limit
FET_OUT, FET_IN = 'C431195', 'C2760089'     # AON7524: 5.8 mohm max at 2.5 V gate; AON6403: 3.1 mohm max

# ================= sheet 1: 12 V input and buck =================
two('J1', TERM_IN, '12V IN', 'VIN_RAW', 'GND')
P('F1', HOLDER, '15A ATO', {1: 'VIN_RAW', 2: 'VIN_RAW', 3: 'VIN_FUSED', 4: 'VIN_FUSED'}, 'blade fuse holder; fit a 15 A ATO fuse')
P('Q7', FET_IN, 'AON6403', {**{k: 'V12' for k in (1, 2, 3)}, 4: 'QRP_G', **{k: 'VIN_FUSED' for k in (5, 6, 7, 8, 9)}},
  'reverse polarity: drain to the supply, source to the board')
two('R17', R10k, '10k', 'QRP_G', 'GND')
two('D6', 'C213125', 'BZT52C12', 'V12', 'QRP_G', '1 = cathode; keeps the gate within its limit during a surge')
two('D1', 'C132582', 'SMAJ15A', 'V12', 'GND', '1 = cathode')
two('C20', C470u, '470uF 25V', 'V12', 'GND', '1 = plus')
two('C21', C470u, '470uF 25V', 'V12', 'GND', '1 = plus')
two('C1', C10u50, '10uF 50V', 'V12', 'GND')
two('C2', C10u50, '10uF 50V', 'V12', 'GND')
two('C3', C100n, '100nF 50V', 'V12', 'GND')
P('U1', 'C191884', 'TPS54202DDCR', {1: 'GND', 2: 'SW5', 3: 'V12', 4: 'FB5', 5: NC, 6: 'BOOT5'})
two('C4', C100n, '100nF', 'BOOT5', 'SW5')
two('L1', L_BUCK, '10uH', 'SW5', '5V_BUCK')
two('R1', R82k, '82k 1%', '5V_BUCK', 'FB5', '0.596 V x (1 + 82/10) = 5.48 V')
two('R2', R10k, '10k 1%', 'FB5', 'GND')
two('C14', C100p, '100pF C0G', '5V_BUCK', 'FB5', 'feed-forward, for phase margin with ceramic output capacitors')
two('C5', C22u, '22uF 25V', '5V_BUCK', 'GND')
two('C6', C22u, '22uF 25V', '5V_BUCK', 'GND')
two('R18', R100k, '100k 1%', 'V12', 'V12_SENSE')
two('R19', R10k, '10k 1%', 'V12_SENSE', 'GND', '12 V reads 1.09 V: analogue pins must stay under 1.4 V (or over 2.0 V) for 5 ms after reset')
two('C15', C100n, '100nF', 'V12_SENSE', 'GND')

# ================= sheet 2: battery backup =================
P('D7', SS34, 'SS34', {1: '5V_IN', 2: '5V_BUCK'}, '1 = cathode')
P('Q8', AO3401, 'AO3401A', {1: '5V_BUCK', 2: '5V_IN', 3: 'VBUS'}, 'USB feeds the board only while the 12 V buck is off')
two('R20', R1k, '1k', '5V_BUCK', 'GND', 'low value so that D7 leakage when hot cannot switch Q8 off or pull EN2 high on USB power')
two('C16', C4u7, '4.7uF', 'VBUS', 'GND')
P('U5', 'C54313', 'BQ24074RGTR', {1: 'BQ_TS', 2: 'VBAT', 3: 'VBAT', 4: 'GND', 5: '5V_BUCK', 6: 'BQ_EN1', 7: 'PGOOD_N', 8: 'GND', 9: 'CHG_N',
                                 10: 'VSYS', 11: 'VSYS', 12: 'BQ_ILIM', 13: '5V_IN', 14: NC, 15: NC, 16: 'BQ_ISET', 17: 'GND'})
two('C17', C4u7, '4.7uF', '5V_IN', 'GND')
two('C18', C22u, '22uF', 'VSYS', 'GND')
two('C19', C10u, '10uF', 'VBAT', 'GND')
two('R35', R_ILIM, '1.2k 1%', 'BQ_ILIM', 'GND')
two('R36', R_ISET, '1.8k 1%', 'BQ_ISET', 'GND')
two('R37', R10k, '10k', 'BQ_TS', 'GND')
two('R38', R1k, '1k', 'VSYS', 'CHG_A')
P('D8', LED_R, 'CHARGE', {1: 'CHG_A', 2: 'CHG_N'}, 'KT-0603R: 1 = anode')
two('R39', R1k, '1k', 'VSYS', 'PG_A')
P('D9', LED_G, 'INPUT OK', {1: 'PGOOD_N', 2: 'PG_A'}, 'library symbol: 1 = cathode')
two('R40', R100k, '100k', 'VSYS', 'BQ_EN1')
P('Q9', AO3400, 'AO3400A', {1: '5V_BUCK', 2: 'GND', 3: 'BQ_EN1'})
P('J16', 'C157932', 'LIPO 1S', {1: 'VBAT', 2: 'BAT_N'})
P('U6', 'C3020699', 'DW01A+G', {1: 'BP_OD', 2: 'BP_CS', 3: 'BP_OC', 4: NC, 5: 'BP_VCC', 6: 'BAT_N'})
P('U7', 'C16052', 'FS8205A', {1: 'BP_D', 2: 'BAT_N', 3: 'BAT_N', 4: 'BP_OD', 5: 'BP_OC', 6: 'GND', 7: 'GND', 8: 'BP_D'})
two('R45', R100, '100R', 'VBAT', 'BP_VCC')
two('C22', C100n, '100nF', 'BP_VCC', 'BAT_N')
two('R46', R1k, '1k', 'BP_CS', 'GND')
P('U2', 'C15578', 'TLV1117LV33DCYR', {1: 'GND', 2: '3V3', 3: 'VSYS', 4: '3V3'})
two('C23', C10u, '10uF', 'VSYS', 'GND')
two('C7', C22u, '22uF', '3V3', 'GND')
two('C8', C100n, '100nF', '3V3', 'GND')
two('R3', R1k, '1k', '3V3', 'PWR_LED_A')
P('D4', LED_R, 'POWER', {1: 'PWR_LED_A', 2: 'GND'}, 'KT-0603R: 1 = anode')
P('U8', 'C919459', 'TPS61023DRLR', {1: 'FB_DISP', 2: 'VSYS', 3: 'VSYS', 4: 'GND', 5: 'SW_DISP', 6: '5V_DISP'})
two('L2', L_BOOST, '1uH', 'VSYS', 'SW_DISP')
two('C24', C10u, '10uF', 'VSYS', 'GND')
two('C25', C22u, '22uF', '5V_DISP', 'GND')
two('C26', C22u, '22uF', '5V_DISP', 'GND')
two('R47', R_BST, '750k 1%', '5V_DISP', 'FB_DISP', '5.06 V typical, never under the 4.75 V the display needs')
two('R48', R100k, '100k 1%', 'FB_DISP', 'GND')
two('R49', R220k, '220k 1%', 'VBAT', 'VBAT_SENSE', '4.2 V reads 1.31 V, under the same 1.4 V limit')
two('R50', R100k, '100k 1%', 'VBAT_SENSE', 'GND')
two('C27', C100n, '100nF', 'VBAT_SENSE', 'GND')

# ================= sheet 3: controller =================
P('U3', 'C2913202', 'ESP32-S3-WROOM-1-N16R8', {
    1: 'GND', 2: '3V3', 3: 'EN', 4: 'DHT_DATA', 5: 'DS_DATA', 6: 'V12_SENSE', 7: 'VBAT_SENSE', 8: NC, 9: NC, 10: 'NEX_TX', 11: 'NEX_RX',
    12: 'SDA', 13: 'USB_DM', 14: 'USB_DP', 15: NC, 16: NC, 17: 'SCL', 18: 'IO_HEAT', 19: 'IO_FAN', 20: 'IO_MIST', 21: 'IO_LIGHT',
    22: 'IO_RLY1', 23: 'IO_RLY2', 24: 'LED_STAT', 25: 'EXP4', 26: NC, 27: 'BOOT', 28: NC, 29: NC, 30: NC, 31: 'SD_CS', 32: 'SD_SCK',
    33: 'SD_MOSI', 34: 'SD_MISO', 35: 'EXP3', 36: 'U0RX', 37: 'U0TX', 38: 'EXP2', 39: 'EXP1', 40: 'GND', 41: 'GND'})
two('C9', C22u, '22uF', '3V3', 'GND')
two('C10', C100n, '100nF', '3V3', 'GND')
two('C11', C100n, '100nF', '3V3', 'GND')
two('R4', R10k, '10k', '3V3', 'EN')
two('C12', C1u, '1uF', 'EN', 'GND')
P('SW1', TACT, 'RESET', {1: 'EN', 2: NC, 3: NC, 4: 'GND'})
two('R5', R10k, '10k', '3V3', 'BOOT')
P('SW2', TACT, 'BOOT', {1: 'BOOT', 2: NC, 3: NC, 4: 'GND'})
two('R6', R1k, '1k', 'LED_STAT', 'STAT_LED_A')
P('D5', LED_G, 'STATUS', {1: 'GND', 2: 'STAT_LED_A'}, 'library symbol: 1 = cathode')
P('J2', 'C165948', 'USB-C', {'A1B12': 'GND', 'A4B9': 'VBUS', 'B8': NC, 'A5': 'CC1', 'B7': 'USB_CON_DM', 'A6': 'USB_CON_DP', 'A7': 'USB_CON_DM',
    'B6': 'USB_CON_DP', 'A8': NC, 'B5': 'CC2', 'B4A9': 'VBUS', 'B1A12': 'GND', 1: 'GND', 2: 'GND', 3: 'GND', 4: 'GND'})
two('R7', R5k1, '5.1k', 'CC1', 'GND')
two('R8', R5k1, '5.1k', 'CC2', 'GND')
P('U4', ESD, 'USBLC6-2SC6', {1: 'USB_CON_DM', 2: 'GND', 3: 'USB_CON_DP', 4: 'USB_CON_DP', 5: 'VBUS', 6: 'USB_CON_DM'})
two('R29', R22, '22R', 'USB_CON_DM', 'USB_DM')
two('R30', R22, '22R', 'USB_CON_DP', 'USB_DP')
P('J3', HDR3, 'UART0', {1: 'GND', 2: 'U0TX_H', 3: 'U0RX'})
two('R51', R499, '499R', 'U0TX', 'U0TX_H')
P('J4', HDR6, 'EXPANSION', {1: '3V3', 2: 'GND', 3: 'EXP1', 4: 'EXP2', 5: 'EXP3', 6: 'EXP4'})

# ================= sheet 4: sensors, display, SD card =================
two('F6', 'C70067', 'PTC 0.2A', '3V3', '3V3_EXT', 'a shorted sensor cable cannot pull the controller down')
two('C28', C10u, '10uF', '3V3_EXT', 'GND')
P('J5', HDR3, 'DHT22', {1: '3V3_EXT', 2: 'DHT_DATA', 3: 'GND'})
two('R9', R4k7, '4.7k', '3V3_EXT', 'DHT_DATA')
two('C29', C100n, '100nF', '3V3_EXT', 'GND')
P('J6', HDR3, 'DS18B20', {1: '3V3_EXT', 2: 'DS_DATA', 3: 'GND'})
two('R10', R4k7, '4.7k', '3V3_EXT', 'DS_DATA')
P('U9', ESD, 'USBLC6-2SC6', {1: 'DHT_DATA', 2: 'GND', 3: 'DS_DATA', 4: 'DS_DATA', 5: '3V3_EXT', 6: 'DHT_DATA'})
P('J7', HDR5, 'BH1750', {1: '3V3_EXT', 2: 'GND', 3: 'SCL', 4: 'SDA', 5: 'GND'}, 'GY-302 order; ADDR low = 0x23')
P('J8', 'C160404', 'QWIIC', {1: 'GND', 2: '3V3_EXT', 3: 'SDA', 4: 'SCL', 5: 'GND', 6: 'GND'})
two('R11', R4k7, '4.7k', '3V3_EXT', 'SDA')
two('R12', R4k7, '4.7k', '3V3_EXT', 'SCL')
P('U10', ESD, 'USBLC6-2SC6', {1: 'SDA', 2: 'GND', 3: 'SCL', 4: 'SCL', 5: '3V3_EXT', 6: 'SDA'})
P('J9', HDR4, 'NEXTION', {1: 'GND', 2: 'NEX_TX', 3: 'NEX_RX', 4: '5V_DISP'}, 'same order as the display: GND, RX, TX, +5V')
P('J10', 'C91145', 'TF-01A', {1: 'SD_D2', 2: 'SD_CS', 3: 'SD_MOSI', 4: '3V3', 5: 'SD_SCK', 6: 'GND', 7: 'SD_MISO', 8: 'SD_D1', 9: NC,
                             10: 'GND', 11: 'GND', 12: 'GND', 13: 'GND'})
for ref, net in [('R13', 'SD_CS'), ('R14', 'SD_MISO'), ('R15', 'SD_D1'), ('R16', 'SD_D2'), ('R52', 'SD_MOSI')]: two(ref, R10k, '10k', '3V3', net)
two('C13', C100n, '100nF', '3V3', 'GND')
two('C30', C10u, '10uF', '3V3', 'GND')

# ================= sheet 5: outputs =================
CH = [('HEAT', 'IO_HEAT'), ('FAN', 'IO_FAN'), ('MIST', 'IO_MIST'), ('LIGHT', 'IO_LIGHT')]
for i, (name, io) in enumerate(CH, 1):
    plus = f'V12_{name}'
    fused = 'HEAT_FUSED' if name == 'HEAT' else plus
    P(f'F{i + 1}', HOLDER, '7.5A ATO', {1: 'V12', 2: 'V12', 3: fused, 4: fused}, 'blade fuse holder; fit a fuse to suit the load, 7.5 A at most')
    P(f'Q{i}', FET_OUT, 'AON7524', {1: 'GND', 2: 'GND', 3: 'GND', 4: f'G{i}', **{k: f'OUT{i}' for k in (5, 6, 7, 8, 9)}})
    two(f'R{19 + 2 * i}', R100, '100R', io, f'G{i}')
    two(f'R{20 + 2 * i}', R100k, '100k', f'G{i}', 'GND', 'off while the ESP32 starts')
    P(f'D{10 + i}', SS54, 'SS54', {1: f'OUT{i}', 2: plus}, '2 = cathode on this symbol')
    two(f'R{30 + i}', R4k7, '4.7k', plus, f'LED{i}_A')
    P(f'D{20 + i}', LED_G, name, {1: f'OUT{i}', 2: f'LED{i}_A'}, 'library symbol: 1 = cathode')
    two(f'J{10 + i}', TERM2, f'OUT {name}', plus, f'OUT{i}')
two('J17', TERM2, 'THERMAL CUT-OUT', 'HEAT_FUSED', 'V12_HEAT')
for i, k in [(5, 1), (6, 2)]:
    P(f'Q{i}', AO3400, 'AO3400A', {1: f'G{i}', 2: 'GND', 3: f'RLY{k}_IN'})
    two(f'R{39 + 2 * k}', R100, '100R', f'IO_RLY{k}', f'G{i}')
    two(f'R{40 + 2 * k}', R100k, '100k', f'G{i}', 'GND')
P('J15', HDR4, 'RELAY MODULE', {1: 'GND', 2: 'RLY1_IN', 3: 'RLY2_IN', 4: '5V_IN'}, 'usual module order: GND, IN1, IN2, VCC')
for k in range(1, 5): P(f'H{k}', 'SCREW_M3', 'M3', {1: 'GND'}, 'mounting hole')

NC_WHY = {
    'U1.5': 'EN floats to enable (TPS54202 datasheet, pin table); 12 V here would break its 7 V limit',
    'U5.14': 'TMR open: default charge safety timers', 'U5.15': 'ITERM open: default end-of-charge current',
    'U6.4': 'TD is a factory test pin',
    'U3.8': 'IO15 spare', 'U3.9': 'IO16 spare', 'U3.15': 'IO3 strapping pin, ignored with the default eFuses',
    'U3.16': 'IO46 strapping pin, internal pull-down', 'U3.26': 'IO45 strapping pin, internal pull-down',
    'U3.28': 'IO35 is used by the PSRAM inside the N16R8 module', 'U3.29': 'IO36, same', 'U3.30': 'IO37, same',
    'J2.B8': 'SBU2 unused in USB 2.0', 'J2.A8': 'SBU1 unused in USB 2.0', 'J10.9': 'card detect not used by the firmware',
    **{f'SW{k}.{p}': 'the switch is wired across corners 1 and 4, so it works whichever pads are joined inside' for k in (1, 2) for p in (2, 3)}}


def nets():
    out = {}
    for r, p in PARTS.items():
        for n, net in p['pins'].items():
            if net != NC: out.setdefault(net, set()).add(f'{r}.{n}')
    return out


if __name__ == '__main__':
    N = nets()
    print(len(PARTS), 'parts,', len(N), 'nets; one-pin nets:', {k: v for k, v in N.items() if len(v) < 2})
    nc = {f'{r}.{n}' for r, p in PARTS.items() for n, v in p['pins'].items() if v == NC}
    print('open pins', len(nc), 'without a reason:', nc - set(NC_WHY), 'stale reasons:', set(NC_WHY) - nc)
