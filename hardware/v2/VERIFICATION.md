# Verification of the v2 schematic

ERC passing is not proof that a circuit works. This page lists what was checked, how, and what was not.

## ERC report

EasyEDA Pro 4.1.140, whole schematic (5 sheets), after closing and reopening the project, 27 December 2026.

| Result | Count |
| --- | --- |
| Errors | **0** |
| Warnings | **0** |
| Overlapping parts | 0 of 147, on all five sheets |

Earlier runs did report findings, so the check was active: a name mismatch on 33 parts, caused by replacing part names
with labels (names restored, labels drawn separately), and "outside the sheet" for every part when the sheet border was
not stored in the project (border fixed, then confirmed by reopening).

19 pins are left open on purpose. The reason for each is in `NC_WHY` in `netlist.py`.

## Connections

| Check | Result |
| --- | --- |
| EasyEDA netlist against `netlist.py` (`check_export.py`) | 472 of 472 pins, 91 nets, no difference |
| Firmware pins in `config.h` against the ESP32 module pins | 18 of 18 |
| Drawing plan against `netlist.py` (`verify.py`) | no difference |
| Does `verify.py` notice faults? 60 copies with one wire removed, one with 12 V shorted to ground | all 61 noticed |

## Electrical checks

Calculated by `calc.py` from datasheet limits, for 50 °C air inside the box. **Nothing here is measured.** NOTE means there is
no limit to compare with, so the text has to be read.

| Result | Check | Value | Limit | Basis |
| --- | --- | --- | --- | --- |
| PASS | 5V_BUCK voltage | 5.25 / 5.48 / 5.72 V | EN2 pin of U5: 7 V absolute | TPS54202 VFB 0.581/0.596/0.611 V, 1 % resistors |
| PASS | Buck load, worst case | 1.57 A | 2 A | U5 input limit 1.43 A max + relay module 0.14 A |
| PASS | L1 peak current at that load | 1.87 A | 4.9 A saturation | ripple 0.60 A at 500 kHz |
| PASS | L1 in an overload | 3.9 A (U1 limit, max) | 4.9 A saturation | v1 inductor saturated at 1.95 A |
| PASS | U1 input voltage in a surge | 24.4 V (D1 clamp at 16.4 A) | 30 V absolute | SMAJ15A, Littelfuse data; see OPEN_ITEMS |
| PASS | Q7 heat at 11 A | 0.56 W, 81 C junction | 150 C | 3.1 mohm max at 10 V gate, x1.5 when hot, 55 C/W |
| PASS | Q7 gate voltage in a surge | 12.7 V (D6 max) | 20 V | BZT52C12 |
| PASS | F1 steady load | 11 A | 11.25 A (75 % of 15 A) | usual blade fuse rule; heat derating not confirmed |
| PASS | J1 current | 11 A | 20 A (UL group B) | KF129-5.08 |
| PASS | Q1 to Q4 heat, 5 A steady | 0.22 W, 66 C junction | 150 C | AON7524 5.8 mohm max at 2.5 V gate, x1.5 hot, 75 C/W |
| PASS | Q2 heat, fan 2 A at 25 kHz | 0.57 W, 93 C junction | 150 C | switching edges taken as 1.8 us in total from Qg 22 nC and 100 ohm |
| PASS | Q1 to Q4 gate drive | 3.3 V | 2.5 V specified point, 12 V limit | RDS(on) is guaranteed at 2.5 V |
| PASS | J11 to J14, J17 with a 7.5 A fuse | 7.5 A | 10 A (UL) | KF128-5.08 |
| PASS | C20 + C21 ripple, fan 2 A at half duty | 1.0 A | 1.7 A | 850 mA each at 100 kHz; sharing between the two is assumed |
| PASS | U5 input on 12 V | 4.80 V worst, 5.10 V typical | 4.35 V minimum | after D7; below 4.98 V charging may slow at full load |
| PASS | Charge current | 0.44 / 0.49 / 0.55 A | 0.55 A for a 1000 mAh cell | KISET 797/890/975, R36 1.8k |
| PASS | Input limit on 12 V | 1.24 / 1.34 / 1.45 A | 1.5 A | KILIM 1500/1610/1720, R35 1.2k |
| PASS | Input limit on USB | 0.50 A max | 0.5 A | BQ24074 USB500 mode: EN1 high, EN2 low |
| NOTE | D7 leakage that would lift EN2 to 0.4 V | 0.4 mA through R20 | SS34 at 5 V, warm: not specified | v2 uses 1k, not 10k, for this reason; measure on the first board |
| PASS | EN1 high level, flat battery | 2.22 V | 1.4 V minimum | R40 100k against the 285k pull-down in U5 |
| PASS | U5 heat, worst case | 1.62 W, 122 C junction | 125 C (it then cuts the charge) | 1 A load and 0.5 A charge, 44.5 C/W |
| PASS | U2 heat at 0.5 A | 0.60 W, 88 C junction | 125 C | TLV1117LV33, 62.9 C/W |
| NOTE | Lowest battery for a full 3.3 V | 3.58 V at 0.5 A | ESP32 needs 3.0 V | below that 3V3 follows the battery down; the ESP32 may brown out near 3.3 V; see OPEN_ITEMS |
| PASS | 5V_DISP | 4.84 / 5.06 / 5.28 V | 4.75 to 5.5 V (display minimum, U8 maximum) | TPS61023 VFB 0.580/0.595/0.610 V, 1 % resistors |
| PASS | Battery current, all peaks together | 1.34 A | 1.71 A (U6 may cut off), 2 A (J16) | display 0.5 A, 3V3 0.5 A, cell at 3.3 V; U6 120 mV min over 2 x 35 mohm in U7 |
| PASS | V12_SENSE | 1.09 V at 12 V, 1.36 V at 15 V | 1.4 V for 5 ms after reset | Espressif hardware design guidelines, ADC |
| PASS | VBAT_SENSE | 1.32 V at 4.23 V | 1.4 V for 5 ms after reset | same |
| PASS | USB bulk capacitance | 9.4 uF | 10 uF | C16 + C17 |
| PASS | I2C pull-up current | 0.70 mA | 3 mA | 4.7k |
| NOTE | Track width, J1, F1, Q7 (15 A fuse) | 8.3 mm in 1 oz, 4.1 mm in 2 oz | 20 C rise | IPC-2221 formula for outer layers; use pours where they fit |
| NOTE | Track width, each output (7.5 A fuse) | 3.2 mm in 1 oz, 1.6 mm in 2 oz | 20 C rise | IPC-2221 formula for outer layers; use pours where they fit |
| NOTE | Track width, 5 V paths | 0.3 mm in 1 oz, 0.2 mm in 2 oz | 20 C rise | IPC-2221 formula for outer layers; use pours where they fit |

27 pass, 5 notes, 0 fail.

## Final review checklist

| Item | State |
| --- | --- |
| Every v1 issue has a correction or a reason to leave it | done |
| Every rail has a purpose, voltage and current (table on sheet 1) | done |
| ESP32 pins against Espressif's datasheet; no PSRAM, strapping or USB conflict | done |
| Interface voltages: every signal at the ESP32 is 3.3 V | done |
| Connector pin orders against the modules they serve | done for Nextion, GY-302 and Qwiic; relay modules vary, check yours |
| Supply cases: 12 V only, USB only, both, battery only | done on paper |
| ERC, netlist comparison, open pins explained | done |
| BOM agrees with the schematic | done, generated from its netlist |
| Maker's datasheet confirmed for every part | **open: 7 parts**, see DATASHEETS.md |
| Footprints checked against makers' drawings | **open** |
| Review by a second engineer | **open** |
| PCB layout and DRC | **open** |
| Prototype built, and heat, switchover and faults measured | **open** |
| Firmware support for the 12 V and battery sense pins | **open** |

**Not ready for production** until the open items are done.
