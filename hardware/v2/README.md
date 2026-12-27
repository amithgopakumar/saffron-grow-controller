# Saffron Grow Controller v2: schematic

Corrected and extended schematic of the v1 board. The v1 files in `hardware/` are unchanged.

> **Status: schematic only.** Checked by ERC, by netlist comparison and by hand calculation. There is no v2
> PCB layout yet, and nothing has been built or measured. **Not ready for production.** What is still open
> is in [OPEN_ITEMS.md](OPEN_ITEMS.md).

What v2 adds: 5 A outputs with a fuse each, a LiPo battery that keeps the ESP32, display, SD card and sensors
running in a power cut, and a terminal for a thermal cut-out in the heater line. The GPIO numbers are the same
as in v1, so the v1 firmware fits.

| File | Contents |
| --- | --- |
| `schematic/` | The schematic as PDF, and one picture per sheet |
| `Saffron_Grow_Controller_v2.epro2` | EasyEDA Pro project, to open and edit |
| [ISSUES.md](ISSUES.md) | Every problem found in v1, with reason, fix and priority |
| [CHANGES.md](CHANGES.md) | Change log, part by part, and the design decisions |
| [VERIFICATION.md](VERIFICATION.md) | ERC report, manual checks, final review checklist |
| [DATASHEETS.md](DATASHEETS.md) | Datasheets used, and the parts still to be confirmed |
| [OPEN_ITEMS.md](OPEN_ITEMS.md) | Unresolved issues, assumptions and limits |
| [PCB_GUIDE.md](PCB_GUIDE.md) | What the board layout has to respect |
| `Saffron_Grow_Controller_v2_BOM.csv` | Parts list with maker, part number and LCSC number |

## Sheets

| | |
| --- | --- |
| ![Power input](schematic/sheet-1.png) | ![Battery backup](schematic/sheet-2.png) |
| ![Controller](schematic/sheet-3.png) | ![Sensors, display and SD card](schematic/sheet-4.png) |
| ![Outputs](schematic/sheet-5.png) | |

## Connectors

| Ref | Label | Pins (1 → n) | Changed from v1 |
| --- | --- | --- | --- |
| J1 | 12V IN | +12 V, GND | larger terminal |
| J11 to J14 | HEAT, FAN, MIST, LIGHT | +12 V (fused), switched − | own fuse each |
| **J17** | THERMAL CUT-OUT | in series with the heater | new; without a switch here the heater stays off |
| **J16** | LIPO 1S | battery +, battery − | new; check the plug, LiPo makers differ |
| **J9** | NEXTION | GND, display RX, display TX, +5 V | **order changed: do not reuse a v1 cable** |
| **J15** | RELAY MODULE | GND, IN1, IN2, VCC (5 V) | **order changed: do not reuse a v1 cable** |
| J5, J6 | DHT22, DS18B20 | 3.3 V, DATA, GND | |
| J7 | BH1750 | 3.3 V, GND, SCL, SDA, ADDR | |
| J8 | QWIIC | GND, 3.3 V, SDA, SCL | |
| J3 | UART0 | GND, TX, RX | |
| J4 | EXPANSION | 3.3 V, GND, IO1, IO2, IO42, IO48 | |

## Repeating the checks

```bash
cd hardware/v2
python3 check_export.py   # EasyEDA netlist against netlist.py and the firmware pins
python3 calc.py           # electrical checks with the numbers
python3 verify.py         # the drawing plan against netlist.py
python3 bom.py            # writes the parts list again
```

`netlist.py` lists every part and the net on every pin, written by hand from the datasheets. `sheets.py` and
`draw.py` describe the drawing. After changing the schematic in EasyEDA, export its netlist over the `.enet`
file and run `check_export.py`.
