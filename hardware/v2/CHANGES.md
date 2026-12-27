# Changes from v1 to v2

Numbers in brackets refer to [ISSUES.md](ISSUES.md). Parts that do the same job kept their designator.

## Decisions made for this version

| Decision | Choice |
| --- | --- |
| Output current | 2 to 5 A on some outputs, 11 A for the whole board |
| Battery | One LiPo cell keeps the ESP32, display, SD card and sensors running; the 12 V loads and the relay module stop |
| Heater safety | Terminal for a thermal cut-out in series with the heater |
| GPIO numbers | Unchanged. IO6 and IO7, free in v1, now measure 12 V and the battery |

## Removed

| Part | Reason |
| --- | --- |
| D2 (SS34 before the converter) | Q7 now protects the whole board [5] |
| D3 (B5819W from USB) | Replaced by Q8, which loses less voltage [9] |

## Replaced

| Ref | v1 | v2 | Issue |
| --- | --- | --- | --- |
| J1 | KF128-5.08-2P, 10 A by UL | KF129-5.08-2P, 20 A by UL | 2 |
| F1 | PTC 5 A | blade fuse holder with a 15 A fuse | 3 |
| C1, C2 | 10 µF 25 V | 10 µF 50 V | 11 |
| C3, C4, C8, C10, C11, C13 | 100 nF 16 V | 100 nF 50 V | 11 |
| L1 | 10 µH, 1.95 A | 10 µH, 4.9 A | 10 |
| R1 | 75 kΩ | 82 kΩ: the rail is now 5.48 V, so about 5.1 V is left after D7 | 18 |
| U2 | AMS1117-3.3 | TLV1117LV33 | 8, 9 |
| C9 | 10 µF | 22 µF | 17 |
| Q1 to Q4 | AO3400A | AON7524 | 2 |
| D11 to D14 | SS34, 3 A | SS54, 5 A | 2 |
| Q5, Q6 | 2N7002 | AO3400A | 14 |

## Rewired

| Ref | Change | Issue |
| --- | --- | --- |
| U1 pin 5 (EN) | 12 V → open | 1 |
| J9 | 5V, GND, TX, RX → GND, RX, TX, +5V | 6 |
| J15 | 5V, GND, IN1, IN2 → GND, IN1, IN2, VCC | 7 |
| J5 to J8, R9 to R12 | supplied from the protected 3V3_EXT | 15 |
| J9 supply | from the 5 V boost, so the display runs on battery | 18 |
| U2 input | 5 V → VSYS (charger output or battery) | 18 |
| J11 to J14, R31 to R34, D11 to D14 | behind their own fuse | 3 |

## Added (62)

| Block | Parts |
| --- | --- |
| Reverse polarity and 12 V bulk | Q7, D6, R17, C20, C21 |
| Output fuses, thermal cut-out | F2 to F5, J17 |
| 12 V or USB selection | D7, Q8, R20, C16, C17 |
| Charger and power path | U5, Q9, R35 to R40, C18, C19, D8, D9 |
| Cell protection and battery connector | U6, U7, R45, R46, C22, J16 |
| 5 V boost for the display | U8, L2, R47, R48, C24 to C26 |
| 3.3 V regulator input | C23 |
| 12 V and battery sense | R18, R19, C15, R49, R50, C27 |
| Sensor supply and ESD | F6, C28, C29, U9, U10 |
| SD card, USB, serial | R52, C30, R29, R30, R51 |
| Converter feed-forward | C14 |
| Mounting holes to ground | H1 to H4 |

## Considered and left out

A fuse on USB VBUS, a larger surge diode, a reset supervisor chip and separate test-point parts: the
calculations gave no need for them. Bare test pads are in [PCB_GUIDE.md](PCB_GUIDE.md).
