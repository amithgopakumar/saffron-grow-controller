# Issues found in the v1 schematic

Source: `hardware/design.py` and the v1 EasyEDA project, checked against the datasheets in
[DATASHEETS.md](DATASHEETS.md). All of these are corrected in v2 unless the last column says otherwise.

**Do not build v1 as it is.** Issue 1 puts 12 V on a pin rated for 7 V.

| # | Priority | Issue | In v1 | Why it is a problem | Correction in v2 | Parts |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **Critical** | 5 V converter enable pin overvoltage | U1 pin 5 (EN) tied to the 12 V input | TPS54202 EN is rated 7 V absolute maximum. The converter can fail at first power-up, and may pass 12 V to the 5 V rail | EN left open, as TI's pin table allows; the chip pulls it up itself | none |
| 2 | **High** | Outputs too weak for 2 to 5 A | AO3400A (SOT-23) on every output | At 5 A: 48 mΩ x 25 A² = 1.2 W, at 125 °C/W about 150 °C rise. It would burn out | AON7524, 5.8 mΩ at 2.5 V gate; about 0.22 W at 5 A when hot | Q1 to Q4 |
| 3 | **High** | Output fault protection | One 5 A resettable fuse for the whole board | It holds only 3.75 A at 50 °C, is rated 16 V at most, needs 10 A to be sure to trip, and one shorted output stops everything | 15 A main fuse, and a 7.5 A fuse for each output | F1 to F5 |
| 4 | **High** | No independent heater cut-out | Heater depends on Q1 and the firmware | MOSFETs usually fail shorted. The heater would then stay on with nothing to stop it | Terminal J17 in series with the heater for a normally closed thermal switch | J17 |
| 5 | **High** | Reversed 12 V supply | D2 protects only the 5 V converter | Reverse current flows through D1 and the output diodes and MOSFETs until the PTC trips, which can take seconds | P-MOSFET at the input blocks it for the whole board | Q7, D6, R17 |
| 6 | **High** | Display connector order | J9: 5V, GND, TX, RX | A Nextion display is GND, RX, TX, +5V. A straight cable reverses its supply | J9 now has the display's order | none |
| 7 | **High** | Relay connector order | J15: 5V, GND, IN1, IN2 | Usual modules are GND, IN1, IN2, VCC. A straight cable reverses the supply | J15 now has the usual module order | none |
| 8 | **High** | 3.3 V regulator stability | AMS1117-3.3 with ceramic output capacitors | Its datasheet only promises stability with a 22 µF tantalum. It may oscillate | TLV1117LV33, specified for ceramic capacitors, same pins | U2 |
| 9 | **High** | 3.3 V drops out on USB power | USB 5 V, then a Schottky diode, then the AMS1117 | 5.0 − 0.6 = 4.4 V arrives; up to 4.6 V is needed at 0.8 A. Wi-Fi peaks can reset the ESP32 | TLV1117LV33 needs far less headroom (0.7 V at most at 1 A); USB passes through a MOSFET, not a diode | U2, Q8 |
| 10 | Medium | 5 V inductor saturates | SWPA4030S100MT, 1.95 A | U1 limits at 2.5 to 3.9 A, so an overload saturates the inductor first | FXL0630-100-M, 4.9 A | L1 |
| 11 | Medium | Capacitor voltage rating | C3: 16 V part on the 12 V rail | The surge diode lets the rail reach 24 V | 50 V parts on the 12 V rail | C1 to C3 |
| 12 | Medium | No bulk capacitor on 12 V | Only the capacitors behind D2 | 25 kHz fan PWM draws its pulses through the supply cable: noise and voltage spikes | 2 x 470 µF, 25 V | C20, C21 |
| 13 | Medium | 5 V loop stability | No feed-forward capacitor | TI warns of low phase margin with all-ceramic output | 100 pF across R1 | C14 |
| 14 | Medium | Relay transistors | 2N7002 | On-resistance is not specified at 3.3 V gate drive | AO3400A, specified at 2.5 V | Q5, Q6 |
| 15 | Medium | Sensor cables unprotected | Sensor pins go straight to the ESP32 and to 3V3 | A static shock can damage the ESP32; a shorted cable takes the controller down | ESD arrays, and a separate sensor supply behind a 0.2 A resettable fuse | U9, U10, F6 |
| 16 | Medium | SD card pull-up missing | None on CMD/MOSI | The SD guidelines ask for a pull-up on every data line; the card can start in an undefined state | 10 kΩ on CMD, and 10 µF at the socket | R52, C30 |
| 17 | Medium | ESP32 supply capacitor | 10 µF | Espressif's guidelines ask for 22 µF at the module | 22 µF | C9 |
| 18 | Medium | A power cut stops everything | No backup supply | Logging and the display stop, and the grower does not learn of the cut | LiPo charger, power path, cell protection, 5 V boost for the display (requested) | U5 to U8 |
| 19 | Medium | Controller cannot see the supply | Nothing measured | Firmware cannot tell a power cut from a cold box | 12 V and battery sense on two free pins. The firmware now uses both (tested on a PC only) | R18, R19, R49, R50 |
| 20 | Low | USB and serial series resistors | None | Espressif recommends 22 Ω on the USB lines and 499 Ω on U0TXD | Added | R29, R30, R51 |
| 21 | Low | Schematic hard to read | Parts joined only by net labels | Signal flow cannot be followed on paper | Redrawn with real wires, blocks, sheet references and notes | none |
| 22 | Low | SD card detect | Open | The switch type of the TF-01A could not be confirmed | Still open on purpose; the firmware does not use it | none |

Checked and left alone because they were right: the ESP32 pin choice (no conflict with PSRAM, strapping or USB pins),
reset and boot circuit, USB-C resistors and ESD part, I²C and 1-Wire pull-ups, gate resistors and pull-downs.
