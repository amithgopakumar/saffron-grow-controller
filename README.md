# Saffron Grow Controller

ESP32-S3 climate controller for growing saffron (*Crocus sativus*) indoors in a grow box or a small room.
It reads air temperature and humidity, corm-tray temperature and light, and drives a heater, a fan, a mister,
an LED grow light and two relay channels to follow the saffron growth stages. A small model learns how the
box responds and plans heater, fan and cooler use ten minutes ahead.

> **Status: untested prototype.** The firmware compiles for the ESP32-S3, and the control code has only run
> in a PC simulation (numbers below). The v1 carrier board is designed, routed and DRC-clean in EasyEDA Pro,
> but it has **not been fabricated or tested yet**. Treat the stage targets as starting points, not a
> proven growing recipe.
>
> **Do not build the v1 board.** A review found that it puts 12 V on the enable pin of the 5 V converter, which is
> rated for 7 V, along with other faults ([list](hardware/v2/ISSUES.md)). A corrected **v2** with 5 A outputs,
> battery backup and a heater cut-out terminal is in [`hardware/v2/`](hardware/v2/README.md), with its own 4-layer board.
> The v2 board passes its design checks but has not been built or tested either.

![PCB, top view](docs/images/pcb_top_3d.png)

## What is in this repository

| Folder | Contents |
| --- | --- |
| `firmware/` | Arduino/PlatformIO firmware for the ESP32-S3-WROOM-1-N16R8, plus a PC simulation of the controller |
| `hardware/fab/` | Gerber zip, BOM, pick-and-place file, 3D STEP model (zipped), PCB PDF, EasyEDA Pro project (`.epro2`) |
| `hardware/schematic/` | Schematic as a 4-page PDF, with parts moved closer together for reading and the same connections, plus the original EasyEDA sheets as SVG and PNG |
| `hardware/` | The scripts that generated the board in EasyEDA Pro: netlist, placement, power pre-routing |
| `hardware/v2/` | Corrected v2 schematic and 4-layer board (EasyEDA Pro project, Gerbers, PDF), issue report, change log, checks, parts list |
| `docs/images/` | Board renders and screenshots |

## Hardware: carrier board v1

* 100 × 71 mm, 2 layers, 1 oz copper, four M3 mounting holes (3.2 mm) 3.8 mm in from each corner.
* **ESP32-S3-WROOM-1-N16R8** (16 MB flash, 8 MB PSRAM). The antenna sits over the top edge with a copper
  keep-out on both layers.
* **12 V input** on a 5.08 mm screw terminal: 5 A resettable fuse (SMD2920P500TF), SMAJ15A TVS diode and an
  SS34 reverse-polarity diode in front of the 5 V buck converter.
* **5 V buck**: TPS54202 (2 A) with a 10 µH inductor. **3.3 V**: AMS1117-3.3 from the 5 V rail.
* **USB-C** for programming and power (native USB on GPIO19/20): USBLC6-2SC6 ESD protection, 5.1 kΩ CC
  resistors, B5819W diode from VBUS into the 5 V rail, so USB and 12 V can be connected at the same time.
* **Four low-side 12 V outputs** (heater, fan, mister, light): AO3400A MOSFETs with 100 Ω gate resistors and
  100 kΩ pull-downs, SS34 flyback diodes and a green LED per channel. Fan and light are PWM capable.
* **Two relay-module inputs** driven by 2N7002 transistors (pulls the module input low when the GPIO is high).
* Headers for the DHT22, DS18B20 and BH1750 sensors (4.7 kΩ pull-ups on board), a Nextion display,
  a Qwiic/STEMMA QT I²C port, microSD (SPI), UART0 and four spare GPIOs. RESET and BOOT buttons.
* The 12 V paths (input, output terminals, MOSFET drains) are 1.0–1.5 mm wide tracks, the buck loop and the
  5 V/3.3 V trunks 0.5–1.0 mm; the signals are 0.25 mm. Ground pour on both layers with stitching vias next to
  every power part. Smallest track 0.127 mm, clearance 0.152 mm, vias 0.3/0.6 mm.

The output channels have not been measured. The AO3400A in SOT-23 should handle about 2 A per channel
continuously with 3.3 V gate drive; check the temperature of the MOSFETs with your real loads before
leaving the box unattended. The fuse limits the total 12 V current to 5 A.

### Connectors

| Ref | Label | Pins (1 → n) |
| --- | --- | --- |
| J1 | 12V IN | + 12 V, GND |
| J11 | HEAT | + 12 V, − (switched to GND by Q1, GPIO10) |
| J12 | FAN | + 12 V, − (Q2, GPIO11, PWM 25 kHz) |
| J13 | MIST | + 12 V, − (Q3, GPIO12) |
| J14 | LIGHT | + 12 V, − (Q4, GPIO13, PWM 2 kHz) |
| J15 | RELAY | 5 V, GND, IN1 (GPIO14), IN2 (GPIO21). Check your relay module's pin order. |
| J5 | DHT22 | 3.3 V, DATA (GPIO4), GND |
| J6 | DS18B20 | 3.3 V, DATA (GPIO5), GND |
| J7 | BH1750 | 3.3 V, GND, SCL (GPIO9), SDA (GPIO8), ADDR (GND). Matches the GY-302 module. |
| J8 | QWIIC | GND, 3.3 V, SDA, SCL (JST SH 1.0 mm) |
| J9 | NEXTION | 5 V, GND, pin 3 to the display's TX (GPIO18), pin 4 to the display's RX (GPIO17) |
| J3 | UART | GND, TX0, RX0 |
| J4 | EXPANSION | 3.3 V, GND, GPIO1, GPIO2, GPIO42, GPIO48 |
| J10 | microSD | CS GPIO38, SCK GPIO39, MOSI GPIO40, MISO GPIO41 |
| J2 | USB-C | native USB, GPIO19 (D−) / GPIO20 (D+) |

Status LED: GPIO47. BOOT button: GPIO0 (also the user button).

### Schematic and layout

| | |
| --- | --- |
| ![Schematic, power](hardware/schematic/sheet_1_Power_crop.png) | ![Schematic, outputs](hardware/schematic/sheet_4_Outputs_crop.png) |
| ![PCB, top copper and silkscreen](docs/images/pcb_top_2d.png) | ![PCB, bottom copper](docs/images/pcb_bottom_2d.png) |

The schematic uses net labels, one sheet per block: power, MCU and USB, sensors and display, outputs.

### Ordering the board

**Do not order v1 as it is**: see the warning at the top. The files in `hardware/fab/` are in the format JLCPCB asks for: upload the Gerber zip, and for assembly the
BOM and pick-and-place files (the BOM lists LCSC part numbers). The screw terminals, pin headers, USB-C and
microSD connector can also be hand-soldered. This board has not been ordered yet, so check the footprints,
especially J2, J8 and J10, against the parts you buy.

## Firmware

Built with PlatformIO (`firmware/platformio.ini`) or the Arduino IDE: board "ESP32S3 Dev Module",
USB CDC On Boot "Enabled", Flash 16 MB, PSRAM "OPI PSRAM".

```bash
cd firmware
pio run -t upload
```

Copy `saffron_controller/secrets_example.h` to `secrets.h` and fill in Wi-Fi and MQTT if you want them;
leave `WIFI_SSID` empty to run offline. The default build is for the v2 board. A v1 board needs
`pio run -e saffron_v1 -t upload`, or `BOARD_REV` set to 1 in `config.h`: its supply sense pins are not connected, so the
v2 build would see no 12 V and keep every output off. Pins, timing, safety limits and the stage table are in
`saffron_controller/config.h`.

### Growth stages

Starting points for an indoor, soil-free cycle. Edit them in `config.h` to match your corms and sources.

| Stage | Day / night °C | RH % | Light |
| --- | --- | --- | --- |
| Dormant | 25 / 25 | 40–55 | off |
| Flowering | 17 / 15 | 55–70 | off |
| Vegetative | 16 / 10 | 50–65 | 15 000 lx, 10 h |
| Senescence | 20 / 16 | 40–55 | 10 000 lx, 12 h |

Short press on BOOT moves to the next stage; holding it for 3 s puts every output back to automatic.
The stage is kept in flash across restarts.

### How the control works

* **Rules** first: hysteresis on the heater and mister, the fan for overheating and high humidity, and the
  cooler relay held at least 2 minutes on and 5 minutes off. During the light period the LED duty is trimmed
  to hold the target lux on the BH1750 (fixed 70 % if there is no light sensor).
* **Learned model**: every minute a recursive least-squares fit updates how air temperature changes with the
  heater, fan, cooler and light, and how humidity changes with the mister and fan. After an hour of data, and
  once its one-minute prediction error is under 0.15 °C, the controller tries the heater, fan and cooler combinations for the next
  10 minutes and keeps the one with the lowest cost: temperature error outside a ±0.3 °C band plus a small
  energy cost. It only plans with an actuator it has seen working; the rest stay on the rules. The humidity
  model decides the mister the same way. If a model stops making sense, the rules take over again.
* **Safety** overrides both: heater off and fan on above 32 °C, heater on below 2 °C, mister off above 90 % RH.
  With no valid air reading for 60 s the heater, mister and cooler switch off and the fan runs at 30 %.

### Power cuts (v2 board)

The v2 board measures its 12 V supply and its battery, and the firmware acts on both. This part has only been
compiled and tested on a PC, not on a board.

| Situation | What the firmware does |
| --- | --- |
| 12 V under 9 V for 0.3 s | All outputs and relays off, manual settings too. Learning pauses. The display dims, the cut is logged and sent over MQTT. Sensors, display, log and Wi-Fi run on |
| 12 V back over 10.2 V for 10 s | Control goes on with the settings from before the cut. If the cooler was running, it first rests for 5 minutes. It also rests after every start |
| Battery under 3.5 V for 30 s | Last log row and MQTT message, then display off and deep sleep. Every 60 s it looks at the supply, and starts again when 12 V is back or the battery is over 3.7 V |

* After a sleep, manual settings are back to automatic and the model learns from the start. Stage and clock are kept.
* It does not sleep while a computer is connected by USB. If it is already asleep, press RESET.
* On USB power alone there is no 12 V, so the outputs stay off.
* Asleep, the display still draws about 15 mA (datasheet), so unplug the battery for storage.
* Limits and times are in `config.h` under "supply".

### Interfaces

* **Serial (115200) and MQTT** take the same commands: `stage=0..3`, `stage+`, `stage-`, `auto`,
  `heat|fan|mist|light|cool=0..100|auto`, `aux=on|off`, `time=HH:MM`, `status`.
* **MQTT** topics: `saffron/<DEVICE_ID>/state` (JSON, every 30 s, retained) and `saffron/<DEVICE_ID>/cmd`.
  On the v2 board the state also has `power` (`12V`, `backup` or `low`), `v12` and `vbat`. `low` is the last message
  before the board sleeps.
* **Nextion**: the firmware writes text components `tStage`, `tAir`, `tRh`, `tTray`, `tLux`, `tOut`, `tMode`,
  `tTime` and `tNet` on page 0. A button can send any command above as text followed by a carriage return,
  for example `prints "stage+",0` then `printh 0D`.
* **microSD**: one CSV per day (`/log_YYYYMMDD.csv`), one row per minute. The v2 board adds the columns
  `power`, `v12` and `vbat`, and an extra row when the supply changes.
* **Status LED**: slow blink is normal, fast blink means no air reading, a short flash every 2 s means no 12 V.

## Simulation

`firmware/test/sim_control.cpp` runs the real `control.cpp` against a simple grow-box model (heat leak to a
room that swings 19–25 °C, heater, fan, cooler, mister) for four days and scores days 2–4:

```bash
cd firmware
c++ -std=c++17 -O2 -Itest/shim -Isaffron_controller test/sim_control.cpp saffron_controller/control.cpp -o sim && ./sim
```

| Stage | Mode | Mean \|T − target\| | Energy (assumed loads) |
| --- | --- | --- | --- |
| Dormant | rules only | 0.19 °C | 858 Wh/day |
| Dormant | with model | 0.45 °C | 765 Wh/day |
| Flowering | rules only | 0.72 °C | 1876 Wh/day |
| Flowering | with model | 0.28 °C | 2985 Wh/day |

These are simulation results from a made-up box, not measurements. They show the trade-off the energy
weight sets: in the dormant stage the model saves energy and holds temperature less tightly, and in the
flowering stage it holds temperature closer but uses more energy. Run `./sim sweep` to see other weights.

`firmware/test/test_power.cpp` checks the power-cut limits, times and controller reactions (45 checks), then runs the
same box for four days with power cuts:

```bash
c++ -std=c++17 -O2 -Itest/shim -Isaffron_controller test/test_power.cpp saffron_controller/control.cpp saffron_controller/power.cpp -o sim && ./sim
```

| Stage | Cuts per day | Ignoring the cuts | Sensing the cuts |
| --- | --- | --- | --- |
| Dormant | 4 of 15 min | 0.47 °C, 756 Wh/day, model used 93 % | 0.48 °C, 741 Wh/day, model used 96 % |
| Dormant | 4 of 60 min | 0.25 °C, 743 Wh/day, model used 0 % | 0.51 °C, 695 Wh/day, model used 94 % |
| Dormant | 2 of 180 min | 0.22 °C, 661 Wh/day, model used 0 % | 0.46 °C, 598 Wh/day, model used 90 % |
| Flowering | 4 of 15 min | 0.29 °C, 2891 Wh/day, model used 100 % | 0.34 °C, 2810 Wh/day, model used 100 % |
| Flowering | 4 of 60 min | 0.69 °C, 1863 Wh/day, model used 43 % | 0.47 °C, 2517 Wh/day, model used 100 % |
| Flowering | 2 of 180 min | 0.77 °C, 1490 Wh/day, model used 15 % | 0.38 °C, 2062 Wh/day, model used 100 % |

The temperature error counts only the time with 12 V. A controller that ignores long cuts learns wrong data and drops
its model. With sensing the model stays in use. That does not always mean a closer temperature: in the dormant stage
the model again saves energy and holds temperature less tightly than the rules.

## How the board was made

The hardware scripts build the design in EasyEDA Pro through its script API (Advanced → Run Script):

1. `design.py` lists every part with its LCSC number and pin-to-net map (`design.json`).
2. `gen.py` writes the schematic scripts; `check.py` compares EasyEDA's netlist with the design.
3. `place.py` places the parts on the 100 × 71 mm board (`layout.json`).
4. `usb_fanout.py` draws the USB-C pad fan-out, and `preroute.py` routes the power tracks with a small grid
   search at the widest width that fits, then adds ground vias.
5. EasyEDA's autorouter routes the signals, then ground pours on both layers and DRC.

## License

MIT, see [LICENSE](LICENSE).
