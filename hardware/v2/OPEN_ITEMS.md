# Unresolved issues and assumptions

## To settle before a board is ordered

1. **Review by a second engineer.** The checks in [VERIFICATION.md](VERIFICATION.md) were made by the designer.
2. **MOSFET footprints.** Pin order and package of Q1 to Q4 and Q7 agree with the AOS datasheets, but AOS's own land
   patterns could not be opened. Compare one real part with a 1:1 print.
3. **SD card detect switch** in J10: type not stated by the maker. The firmware does not use it.
4. **Fuse holders.** Keystone 3557-2 was out of stock at LCSC on 27 December 2026. Order it elsewhere, or the board cannot be
   finished.
5. **Assembly preview.** Check the direction of every LED, diode and chip in the board maker's preview: their rotation
   tables differ from EasyEDA's.
6. **Heat-pad vias** in Q7 and U5 are open and can draw solder away. Ask for filled vias, or check these two joints.
7. **Stock** of all other parts, on the day you order.

## To measure on the first board

1. **Fuse against MOSFET.** Not confirmed that a 7.5 A fuse opens fast enough to save Q1 to Q4 in a dead short.
2. **Fan output at 25 kHz.** 100 Ω gate resistors make the edges slow. The heat in Q2 is an estimate, and it is why the
   limit is 2 A with PWM.
3. **D7 leakage when warm.** On USB power it must stay under 0.4 mA through R20, or the charger may take more than
   500 mA from the USB port.
4. **Charger heat.** U5 reaches about 122 °C in the worst case at 50 °C inside the box. It protects itself at 125 °C by
   charging more slowly.
5. **Copper heating at 10 A.** Voltage drop and loss are calculated (about 0.4 W in all), not measured.
6. **Switchover** from 12 V or USB to battery, with Wi-Fi sending and the display at full brightness.
7. **Battery peak current.** 1.34 A calculated with every load at its peak; U6 may cut off from 1.7 A.
8. **Power-cut firmware.** Compare V12_SENSE and VBAT_SENSE with a meter, pull the 12 V plug, and run the battery down
   to the sleep limit and back. So far this is only compiled and tested on a PC.

## Known limits

* **Low battery.** The cell protector only disconnects at about 2.4 V. Below about 3.6 V the 3.3 V rail starts to
  follow the battery down, and the ESP32 may reset near 3.3 V. The firmware sleeps at 3.5 V, but the display still
  draws about 15 mA asleep and goes on emptying the battery.
* **Sense accuracy, worst case by calculation:** 0.3 V at 12 V and 0.08 V on the battery (1 % resistors, ESP32-S3
  converter within 10 mV). The firmware limits leave room for that.
* **The controller cannot switch the battery off.** Unplug it for storage.
* **Sensor supply 3V3_EXT: 0.15 A at most.** F6 holds exactly that at 50 °C, so there is no reserve for more sensors.
* **A reversed LiPo plug is not protected against.** Check the polarity before plugging in.
* **No battery temperature sensor.** R37 stands in for it. Charge only between 0 and 45 °C.
* **ESP32-S3 N16R8 is rated to 65 °C** ambient, not 85 °C.
* **IO1 and IO2 on J4**: if used as analogue inputs, keep them under 1.4 V or over 2.0 V for 5 ms after reset.

## Assumptions

* 12 V DC supply, regulated, 15 A or less. Not for 24 V, car batteries or mains.
* Outputs: 5 A at most each, 10 A together. Heater, mister and light are switched slowly or at 2 kHz.
* 50 °C air inside the enclosure.
* LiPo cell: single, 4.2 V, 1000 mAh or more, with its own protection as well.
* Display: a Nextion that draws 0.5 A at most.
* Thermal cut-out on J17: normally closed, rated 10 A at 12 V DC, opening below the temperature where the heater or
  box becomes dangerous. The temperature has to come from the heater you use.
* Relay module: 5 V, opto-isolated inputs, active low, 0.14 A for two relays.

A 12 V heater in a damp grow box is a fire and water risk. The cut-out, fuses and firmware limits reduce it, but this
design has not been assessed against any safety standard.
