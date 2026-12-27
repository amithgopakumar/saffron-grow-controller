# Unresolved issues and assumptions

## To settle before a board is ordered

1. **No PCB layout.** The v1 layout cannot be reused: the power parts, terminals and current paths are different.
2. **Parts without a confirmed maker's datasheet**: the second table in [DATASHEETS.md](DATASHEETS.md).
3. **Footprints.** The EasyEDA library footprints were not compared with the makers' drawings one by one. Check at
   least Q1 to Q4, Q7, U5, U8, J2, J8, J10, J16 and F1 to F5 against real parts.
4. **Stock.** Parts were listed at LCSC/JLCPCB on 27 December 2026. Check again on the day you order.

## To measure on the first board

1. **Fuse against MOSFET.** Not confirmed that a 7.5 A fuse opens fast enough to save Q1 to Q4 in a dead short.
2. **Fan output at 25 kHz.** 100 Ω gate resistors make the edges slow. The heat in Q2 is an estimate, and it is why the
   limit is 2 A with PWM.
3. **D7 leakage when warm.** On USB power it must stay under 0.4 mA through R20, or the charger may take more than
   500 mA from the USB port.
4. **Charger heat.** U5 reaches about 122 °C in the worst case at 50 °C inside the box. It protects itself at 125 °C by
   charging more slowly.
5. **Switchover** from 12 V or USB to battery, with Wi-Fi sending and the display at full brightness.
6. **Battery peak current.** 1.34 A calculated with every load at its peak; U6 may cut off from 1.7 A.

## Known limits

* **The v1 firmware runs but does not know about the battery.** In a power cut it keeps commanding the heater, fan and
  mister, which have no supply, and the learned model takes in wrong data. It should read V12_SENSE (IO6: volts x 11)
  and VBAT_SENSE (IO7: volts x 3.2), pause learning, and report the cut.
* **Low battery.** The cell protector only disconnects at about 2.4 V. Below about 3.6 V the 3.3 V rail starts to
  follow the battery down, and the ESP32 may reset near 3.3 V. The firmware should turn the display off and sleep
  before that.
* **The controller cannot switch the battery off.** Unplug it for storage.
* **A reversed LiPo plug is not protected against.** Check the polarity before plugging in.
* **No battery temperature sensor.** R37 stands in for it. Charge only between 0 and 45 °C.
* **ESP32-S3 N16R8 is rated to 65 °C** ambient, not 85 °C.
* **IO1 and IO2 on J4**: if used as analogue inputs, keep them under 1.4 V or over 2.0 V for 5 ms after reset.

## Assumptions

* 12 V DC supply, regulated, 15 A or less. Not for 24 V, car batteries or mains.
* Outputs: 5 A at most each, 11 A together. Heater, mister and light are switched slowly or at 2 kHz.
* 50 °C air inside the enclosure.
* LiPo cell: single, 4.2 V, 1000 mAh or more, with its own protection as well.
* Display: a Nextion that draws 0.5 A at most.
* Thermal cut-out on J17: normally closed, rated 10 A at 12 V DC, opening below the temperature where the heater or
  box becomes dangerous. The temperature has to come from the heater you use.
* Relay module: 5 V, opto-isolated inputs, active low, 0.14 A for two relays.

A 12 V heater in a damp grow box is a fire and water risk. The cut-out, fuses and firmware limits reduce it, but this
design has not been assessed against any safety standard.
