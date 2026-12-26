#!/usr/bin/env python3
"""Saffron Grow Controller v1: parts and pin-to-net map (the source of truth for the PCB).

Pins are given by number ('1', '2', ...) or by the symbol's pin name ('@IO4').
Names are turned into numbers from the EasyEDA symbol (see resolve.py).
Run:  python3 design.py  ->  design.json
"""
import json

PARTS = []  # {page, ref, lcsc, value, pins{pin: net}}

def P(page, ref, lcsc, value, pins):
    PARTS.append(dict(page=page, ref=ref, lcsc=lcsc, value=value, pins={str(k): v for k, v in pins.items()}))

def two(page, ref, lcsc, value, n1, n2):
    P(page, ref, lcsc, value, {1: n1, 2: n2})

# common parts (LCSC numbers, checked in the EasyEDA library by sf_01)
R100, R1k, R4k7, R5k1, R10k, R75k, R100k = 'C25076', 'C11702', 'C25900', 'C25905', 'C25744', 'C25798', 'C25741'
C100n, C1u, C10u, C22u, C10u25 = 'C1525', 'C52923', 'C19702', 'C45783', 'C15850'
LED_G, LED_R = 'C12624', 'C2286'
SS34, B5819W, AO3400, N7002 = 'C8678', 'C8598', 'C20917', 'C8545'
TACT = 'C318884'
HDR = {3: 'C2937625', 4: 'C2691448', 5: 'C492404', 6: 'C492405'}                           # PZ254V-11 headers
TERM2 = 'C474952'                                                                           # KF128-5.08-2P screw terminal

# ---------------- 1. power ----------------
K = '1_Power'
two(K, 'J1', TERM2, '12V IN', 'VIN_RAW', 'GND')
two(K, 'F1', 'C108585', 'PTC 5A', 'VIN_RAW', 'V12')
two(K, 'D1', 'C132582', 'SMAJ15A', 'V12', 'GND')              # 1 = cathode. Reverse polarity: TVS conducts, PTC trips
two(K, 'D2', SS34, 'SS34', 'VBUCK_IN', 'V12')                  # 1 = cathode
two(K, 'C1', C10u25, '10uF 25V', 'VBUCK_IN', 'GND')
two(K, 'C2', C10u25, '10uF 25V', 'VBUCK_IN', 'GND')
two(K, 'C3', C100n, '100nF', 'VBUCK_IN', 'GND')
P(K, 'U1', 'C191884', 'TPS54202', {'@GND': 'GND', '@SW': 'SW5', '@VIN': 'VBUCK_IN', '@FB': 'FB5', '@EN': 'VBUCK_IN', '@BOOT': 'BOOT5'})
two(K, 'C4', C100n, '100nF', 'BOOT5', 'SW5')
two(K, 'L1', 'C38117', '10uH', 'SW5', '5V')
two(K, 'C5', C22u, '22uF', '5V', 'GND')
two(K, 'C6', C22u, '22uF', '5V', 'GND')
two(K, 'R1', R75k, '75k 1%', '5V', 'FB5')                      # Vout = 0.596 x (1 + 75/10) = 5.07 V
two(K, 'R2', R10k, '10k 1%', 'FB5', 'GND')
two(K, 'D3', B5819W, 'B5819W', '5V', 'VBUS')                   # USB can power the logic for programming
P(K, 'U2', 'C6186', 'AMS1117-3.3', {1: 'GND', 2: '3V3', 3: '5V', 4: '3V3'})
two(K, 'C7', C22u, '22uF', '3V3', 'GND')
two(K, 'C8', C100n, '100nF', '3V3', 'GND')
two(K, 'R3', R1k, '1k', '3V3', 'PWR_LED_A')
two(K, 'D4', LED_R, 'PWR', 'PWR_LED_A', 'GND')                 # KT-0603R: 1 = anode, 2 = cathode

# ---------------- 2. MCU and USB ----------------
K = '2_MCU_USB'
P(K, 'U3', 'C2913202', 'ESP32-S3-WROOM-1-N16R8', {
    '@GND': 'GND', '@3V3': '3V3', '@EN': 'EN', '@IO0': 'BOOT',
    '@IO4': 'DHT_DATA', '@IO5': 'DS_DATA', '@IO8': 'SDA', '@IO9': 'SCL',
    '@IO10': 'IO_HEAT', '@IO11': 'IO_FAN', '@IO12': 'IO_MIST', '@IO13': 'IO_LIGHT',
    '@IO14': 'IO_RLY1', '@IO21': 'IO_RLY2', '@IO17': 'NEX_TX', '@IO18': 'NEX_RX',
    '@IO38': 'SD_CS', '@IO39': 'SD_SCK', '@IO40': 'SD_MOSI', '@IO41': 'SD_MISO',
    '@IO47': 'LED_STAT', '@IO19': 'USB_DM', '@IO20': 'USB_DP', '@TXD0': 'U0TX', '@RXD0': 'U0RX',
    '@IO1': 'EXP1', '@IO2': 'EXP2', '@IO42': 'EXP3', '@IO48': 'EXP4'})
two(K, 'C9', C10u, '10uF', '3V3', 'GND')
two(K, 'C10', C100n, '100nF', '3V3', 'GND')
two(K, 'C11', C100n, '100nF', '3V3', 'GND')
two(K, 'R4', R10k, '10k', '3V3', 'EN')
two(K, 'C12', C1u, '1uF', 'EN', 'GND')
P(K, 'SW1', TACT, 'RESET', {1: 'EN', 4: 'GND'})
two(K, 'R5', R10k, '10k', '3V3', 'BOOT')
P(K, 'SW2', TACT, 'BOOT', {1: 'BOOT', 4: 'GND'})
two(K, 'R6', R1k, '1k', 'LED_STAT', 'STAT_LED_A')
two(K, 'D5', LED_G, 'STATUS', 'GND', 'STAT_LED_A')
P(K, 'J2', 'C165948', 'USB-C', {'@VBUS': 'VBUS', '@GND': 'GND', '@CC1': 'CC1', '@CC2': 'CC2',
    '@DP1': 'USB_DP', '@DP2': 'USB_DP', '@DN1': 'USB_DM', '@DN2': 'USB_DM', '@EH': 'GND'})
two(K, 'R7', R5k1, '5.1k', 'CC1', 'GND')
two(K, 'R8', R5k1, '5.1k', 'CC2', 'GND')
P(K, 'U4', 'C2827654', 'USBLC6-2SC6', {1: 'USB_DM', 6: 'USB_DM', 3: 'USB_DP', 4: 'USB_DP', 2: 'GND', 5: 'VBUS'})
P(K, 'J3', HDR[3], 'UART0', {1: 'GND', 2: 'U0TX', 3: 'U0RX'})
P(K, 'J4', HDR[6], 'EXPANSION', {1: '3V3', 2: 'GND', 3: 'EXP1', 4: 'EXP2', 5: 'EXP3', 6: 'EXP4'})

# ---------------- 3. sensors, display, SD card ----------------
K = '3_Sensors_Display'
P(K, 'J5', HDR[3], 'DHT22', {1: '3V3', 2: 'DHT_DATA', 3: 'GND'})
two(K, 'R9', R4k7, '4.7k', '3V3', 'DHT_DATA')
P(K, 'J6', HDR[3], 'DS18B20', {1: '3V3', 2: 'DS_DATA', 3: 'GND'})
two(K, 'R10', R4k7, '4.7k', '3V3', 'DS_DATA')
P(K, 'J7', HDR[5], 'BH1750', {1: '3V3', 2: 'GND', 3: 'SCL', 4: 'SDA', 5: 'GND'})   # GY-302 order; ADDR low = 0x23
P(K, 'J8', 'C160404', 'QWIIC', {1: 'GND', 2: '3V3', 3: 'SDA', 4: 'SCL', 5: 'GND', 6: 'GND'})
two(K, 'R11', R4k7, '4.7k', '3V3', 'SDA')
two(K, 'R12', R4k7, '4.7k', '3V3', 'SCL')
P(K, 'J9', HDR[4], 'NEXTION', {1: '5V', 2: 'GND', 3: 'NEX_RX', 4: 'NEX_TX'})      # display TX on 3, RX on 4
P(K, 'J10', 'C91145', 'MICRO SD', {'@VDD': '3V3', '@VSS': 'GND', '@CDDAT3': 'SD_CS', '@CMD': 'SD_MOSI',
    '@CLK': 'SD_SCK', '@DAT0': 'SD_MISO', '@DAT1': 'SD_D1', '@DAT2': 'SD_D2', '@GND': 'GND'})   # card-detect pin left open
two(K, 'R13', R10k, '10k', '3V3', 'SD_CS')
two(K, 'R14', R10k, '10k', '3V3', 'SD_MISO')
two(K, 'R15', R10k, '10k', '3V3', 'SD_D1')
two(K, 'R16', R10k, '10k', '3V3', 'SD_D2')
two(K, 'C13', C100n, '100nF', '3V3', 'GND')

# ---------------- 4. outputs ----------------
K = '4_Outputs'
for i, (name, io) in enumerate([('HEAT', 'IO_HEAT'), ('FAN', 'IO_FAN'), ('MIST', 'IO_MIST'), ('LIGHT', 'IO_LIGHT')], 1):
    n = 10 * i
    P(K, f'Q{i}', AO3400, 'AO3400A', {1: f'G{i}', 2: 'GND', 3: f'OUT{i}'})          # 1 G, 2 S, 3 D
    two(K, f'R{20 + 2 * i - 1}', R100, '100R', io, f'G{i}')
    two(K, f'R{20 + 2 * i}', R100k, '100k', f'G{i}', 'GND')                          # off while the ESP32 boots
    two(K, f'D{10 + i}', SS34, 'SS34', 'V12', f'OUT{i}')                              # flyback, 1 = cathode
    two(K, f'R{30 + i}', R4k7, '4.7k', 'V12', f'OUT{i}_LED_A')
    two(K, f'D{20 + i}', LED_G, name, f'OUT{i}', f'OUT{i}_LED_A')                     # lights when the output is on
    two(K, f'J{10 + i}', TERM2, f'OUT {name}', 'V12', f'OUT{i}')
for i, io in [(5, 'IO_RLY1'), (6, 'IO_RLY2')]:
    P(K, f'Q{i}', N7002, '2N7002', {1: f'G{i}', 2: 'GND', 3: f'RLY{i - 4}_IN'})
    two(K, f'R{40 + 2 * (i - 5) + 1}', R100, '100R', io, f'G{i}')
    two(K, f'R{40 + 2 * (i - 5) + 2}', R100k, '100k', f'G{i}', 'GND')
P(K, 'J15', HDR[4], 'RELAY MODULE', {1: '5V', 2: 'GND', 3: 'RLY1_IN', 4: 'RLY2_IN'})

POWER_NETS = {60: ['VIN_RAW', 'V12', 'OUT1', 'OUT2', 'OUT3', 'OUT4'],   # mil: 1.5 mm for up to 3 A
              30: ['VBUCK_IN', 'SW5', '5V', '3V3', 'VBUS'],
              }

if __name__ == '__main__':
    refs = [p['ref'] for p in PARTS]
    assert len(refs) == len(set(refs)), 'duplicate designator'
    nets = {}
    for p in PARTS:
        for pin, net in p['pins'].items():
            nets.setdefault(net, []).append(p['ref'] + '.' + pin)
    single = {n: v for n, v in nets.items() if len(v) < 2}
    json.dump(dict(parts=PARTS, power=POWER_NETS), open('design.json', 'w'), indent=1)
    print(len(PARTS), 'parts,', len(nets), 'nets; nets with one pin:', single)
