# Saffron Grow Controller v2: schematic and PCB

Corrected and extended version of the v1 board. The v1 files in `hardware/` are unchanged.

> **Status: designed, not built.** The schematic and the board pass the rule checks, the netlist comparison and the
> calculations. Nothing has been made or measured, and no second engineer has reviewed it. **Not ready for
> production.** What is still open is in [OPEN_ITEMS.md](OPEN_ITEMS.md).

![Board, top side](pcb/images/top.png)

What v2 adds: 5 A outputs with a fuse each, a LiPo battery that keeps the ESP32, display, SD card and sensors
running in a power cut, and a terminal for a thermal cut-out in the heater line. The GPIO numbers are the same
as in v1, plus two that measure the 12 V supply and the battery. The firmware in `firmware/` is built for this board by
default; what it does in a power cut is in the [main README](../../README.md#power-cuts-v2-board).

| File | Contents |
| --- | --- |
| `schematic/` | The schematic as PDF, and one picture per sheet |
| `Saffron_Grow_Controller_v2.epro2` | EasyEDA Pro project with schematic and board, to open and edit |
| `pcb/fab/` | Gerber and drill files, placement list, test netlist, PDF, 3D model |
| `pcb/` | Pictures of the layers, and the scripts that place, route and check the board |
| [ISSUES.md](ISSUES.md) | Every problem found in v1, with reason, fix and priority |
| [CHANGES.md](CHANGES.md) | Change log, part by part, and the design decisions |
| [VERIFICATION.md](VERIFICATION.md) | ERC report, manual checks, final review checklist |
| [DATASHEETS.md](DATASHEETS.md) | Datasheets used, and the parts still to be confirmed |
| [OPEN_ITEMS.md](OPEN_ITEMS.md) | Unresolved issues, assumptions and limits |
| [PCB_GUIDE.md](PCB_GUIDE.md) | What the board layout has to respect, and how this one does |
| `Saffron_Grow_Controller_v2_BOM.csv` | Parts list with maker, part number and LCSC number |

## Sheets

| | |
| --- | --- |
| ![Power input](schematic/sheet-1.png) | ![Battery backup](schematic/sheet-2.png) |
| ![Controller](schematic/sheet-3.png) | ![Sensors, display and SD card](schematic/sheet-4.png) |
| ![Outputs](schematic/sheet-5.png) | |

## Board

115 x 90 mm, 4 layers, 1.6 mm, all parts on the top side, four M3 holes 4.2 mm in from the corners.

| | |
| --- | --- |
| ![Bottom, seen from below](pcb/images/bottom.png) Bottom, seen from below: ground, USB and VSYS trunks | ![Inner layer 1](pcb/images/inner-1-ground.png) Inner layer 1: ground only |
| ![Inner layer 2](pcb/images/inner-2-power.png) Inner layer 2: 3.3 V above, 12 V bus in the middle, ground below | |

The pictures are drawn from the exported Gerber files.

**To order**: 4 layers, 1.6 mm, 1 oz outer copper, the 7628 stack-up if you want the USB pair
near 90 Ω. The fuse holders, terminals and pin headers are soldered by hand; LCSC had no stock of the Keystone 3557-2
fuse holder on 27 December 2026, so buy it from another distributor.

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
node pcb/check_board.mjs  # the board's copper: pins, connections, gaps, antenna area, voltage drop
python3 pcb/check_fab.py  # the exported Gerber, drill, placement and test netlist files
```

`pcb/build.sh` makes the whole board again in EasyEDA Pro from `place.py` (positions), `copper.py` (power, USB and
battery copper drawn by hand) and `finish.py` (clean-up and ground vias); the remaining signals are autorouted. It works on
the author's project and needs an EasyEDA command-line session, so change the project number to use it elsewhere.

`netlist.py` lists every part and the net on every pin, written by hand from the datasheets. `sheets.py` and
`draw.py` describe the drawing. After changing the schematic in EasyEDA, export its netlist over the `.enet`
file and run `check_export.py`.
