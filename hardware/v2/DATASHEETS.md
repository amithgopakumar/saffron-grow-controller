# Datasheets

"Read" means that pins, ratings and values were taken from the maker's own document for the part in the
parts list. Resistors, ceramic capacitors, headers, switches and the USB-C socket were taken from their library
listings and drawings. Links for those are in the BOM file.

## Read

| Part | Ref | Document | Used for |
| --- | --- | --- | --- |
| TI TPS54202 | U1 | [SLVSD26C](https://www.ti.com/lit/ds/symlink/tps54202.pdf) | pins, EN 7 V limit, feedback, current limits, feed-forward |
| TI TLV1117LV33 | U2 | [SBVS160C](https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf) | pins, dropout, ceramic output capacitor, 62.9 °C/W |
| TI BQ24074 | U5 | [SLUS810N](https://www.ti.com/lit/ds/symlink/bq24074.pdf) | pins, EN1/EN2 table, KILIM, KISET, TS, TMR, thermal limit |
| TI TPS61023 | U8 | [SLVSF14B](https://www.ti.com/lit/ds/symlink/tps61023.pdf) | pins, feedback, inductor, current limit |
| Fortune DW01A | U6 | [DW01A-DS-10_EN, rev 1.0](https://www.ic-fortune.com/upload/Download/DW01A-DS-10_EN.pdf) | pins, trip levels, reference circuit |
| Fortune FS8205A | U7 | [FS8205A-DS-12_EN, rev 1.2](https://www.ic-fortune.com/upload/Download/FS8205A-DS-12_EN.pdf) | TSSOP-8 pins, on-resistance |
| AOS AON7524 | Q1 to Q4 | [rev 1.1](https://www.aosmd.com/sites/default/files/res/datasheets/AON7524.pdf) | pins, 5.8 mΩ at 2.5 V, ±12 V gate, 75 °C/W |
| AOS AON6403 | Q7 | [rev 2.1](https://www.aosmd.com/sites/default/files/res/datasheets/AON6403.pdf) | pins, 3.1 mΩ at −10 V, ±20 V gate, 55 °C/W |
| AOS AO3400A | Q5, Q6, Q9 | [rev 3.1](https://www.aosmd.com/res/datasheets/AO3400A.pdf) | 48 mΩ at 2.5 V |
| AOS AO3401A | Q8 | [rev 3.1](https://item.szlcsc.com/datasheet/AO3401A/15801.html) | on-resistance, gate limit |
| Espressif ESP32-S3-WROOM-1 | U3 | [module datasheet v1.8](https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf) | pins, PSRAM pins, strapping pins, 65 °C limit |
| Espressif hardware design guidelines | U3 | [ESP32-S3](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/) | 22 µF, EN circuit, ADC level after reset, USB and UART resistors, antenna |
| cjiang FXL0630, FXL0420 | L1, L2 | links in the BOM | saturation current, resistance |
| Rubycon 25TLV470M10X10.5 | C20, C21 | link in the BOM | 850 mA ripple current |
| MDD SS34 | D7 | link in the BOM | forward voltage, polarity |
| KEFA KF128, KF129 | J1, J11 to J14, J17 | links in the BOM | UL and IEC current ratings |
| JST PH, SH | J16, J8 | links in the BOM | 2 A with AWG 24; pin order |
| TECH PUBLIC USBLC6-2SC6 | U4, U9, U10 | link in the BOM | pin drawing, same as ST's |
| KENTO KT-0603R, KT-0603G | LEDs | links in the BOM | polarity marks |
| Advanced Monolithic AMS1117 | v1 only | [datasheet](http://www.advanced-monolithic.com/pdf/ds1117.pdf) | why it was replaced |
| Littelfuse SMAJ15A (C148216) | D1 | link in the BOM | 24.4 V clamp at 16.4 A, polarity |
| JSCJ BZT52C12 (C43491) | D6 | link in the BOM | 11.4 to 12.7 V, polarity |
| MDD SS54 (C22452) | D11 to D14 | link in the BOM | 5 A, 40 V, 0.55 V at 5 A, 50 mA leakage at 100 °C |
| Littelfuse ATOF 0287 | fuses for F1 to F5 | ATOF Blade Fuses, 32 V, at littelfuse.com | 32 V, about 96 % of the rating at 50 °C |
| Keystone 3557-2 | F1 to F5 | [catalogue page 41](https://www.keyelco.com/userAssets/file/M65p41.pdf) | takes standard ATOF and ATC blades, 30 A, 1.6 mm holes |
| nSMD020 (C70067) | F6 | [datasheet](https://www.lcsc.com/datasheet/C70067.pdf) | holds 0.2 A at 25 °C and 0.15 A at 50 °C, trips at 0.46 A, 24 V |

## Not confirmed from the maker's document

| Part | Ref | What was used instead |
| --- | --- | --- |
| TF-01A (C91145) | J10 | Maker's drawing for the pins and holes; type of the card-detect switch not stated |
| AOS land patterns | Q1 to Q4, Q7 | Pins and package from the datasheets; the separate land-pattern drawings could not be opened |

## Footprints compared with the maker's drawing

U1, U3, U5, U8, L1, L2, J1, J2, J8, J10, J11 to J14, J16, J17 and F1 to F5: pads, holes and pin order agree. The holes for
F1 to F5 are 1.8 mm where Keystone asks for 1.6 mm, and those of the terminals are larger by a similar amount: looser, but they fit.
