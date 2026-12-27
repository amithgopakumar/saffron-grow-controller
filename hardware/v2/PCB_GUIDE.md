# Recommendations for the v2 PCB

The layout in `pcb/` follows these points; the last section lists where it differs. Track widths are from the IPC-2221 formula for outer layers with a 20 °C rise (`calc.py`), sized for
the fuse rather than the load.

## Stack-up and power copper

| Path | 1 oz copper | 2 oz copper |
| --- | --- | --- |
| J1, F1, Q7, V12 (15 A fuse) | 8.3 mm | 4.1 mm |
| Each output: fuse, J17, terminal, MOSFET, ground (7.5 A fuse) | 3.2 mm | 1.6 mm |
| 5V_BUCK, 5V_IN, VSYS (1.5 A) | 0.3 mm; use 1 mm or more to keep the voltage drop low | 0.2 mm; same |

* Prefer 4 layers with an unbroken ground plane, and 2 oz outer copper. With 2 layers use pours on both sides for V12
  and the output returns.
* Keep the 12 V return current away from the ESP32 and the sensors: outputs and J1 at one end, sensors at the other.

## Placement

* **Input**: J1, F1, Q7, D1, C20 and C21 in that order. D1 close to J1, with a short path to ground.
* **Fan output**: C20 or C21 close to F3 and Q2; D12 next to Q2 and J12.
* **U1**: C3, then C1 and C2, right at VIN and GND. Small SW area. R1, R2 and C14 at the FB pin, away from L1.
* **U8**: C25 and C26 right at VOUT and GND, L2 close, small SW area.
* **U5**: thermal pad with at least 5 vias to the ground plane. C17, C18 and C19 at their pins.
* **Q1 to Q4, Q7**: drain pad on a wide pour with vias. Do not route their gate tracks next to SW nodes.
* **U3**: antenna over or beyond the board edge, no copper on any layer beneath it, and 15 mm of clear space around it.
  C9, C10 and C11 at pin 2.
* **USB**: U4 at J2, R29 and R30 at U3, D+ and D− as a 90 Ω pair over unbroken ground.
* **ESD parts U9, U10** at their connectors, before anything else on the line.
* **Sense dividers**: C15 and C27 at the ESP32 pins.
* **Battery**: J16, U6 and U7 together. BAT_N is not ground: keep the pour away from it.
* **SD card**: C13 and C30 at the socket.

## Connectors, marks and tests

* Print pin names, not just numbers, at every connector: J9 and J15 differ from v1. Print + and − at J1 and J16.
* Print the fuse value next to each holder, and "12 V ONLY" at J1.
* Terminals and fuse holders at the board edge, with room for fingers. J17 next to J11.
* Bare test pads: V12, 5V_BUCK, 5V_IN, VSYS, VBAT, 3V3, 3V3_EXT, 5V_DISP, G1 to G4, GND.
* Green LEDs (KT-0603G): pin 1 is the cathode in the library symbol, while on the red ones it is the anode. Check the
  marks in the assembly preview.
* M3 holes H1 to H4 are joined to ground: keep metal stand-offs away from other nets.
* Coat the finished board: a grow box is humid. Leave connectors, buttons and the SD socket free.

## How the layout in `pcb/` compares

| Point | On the board |
| --- | --- |
| 15 A path, 8.3 mm | J1 to F1: 6.9 mm on both outer layers. F1 to Q7: 11 mm on both. V12 bus: 7.5 mm on top with the same shape on inner layer 2 |
| Outputs, 3.2 mm | 3.8 mm or more in the load path, on the top layer |
| 5 V paths, 1 mm or more | 1.4 mm for 5V_IN, 2 mm for VSYS, 1.5 mm for USB power; narrower near the chips and to J15 (0.8 mm) |
| Drain pads of Q1 to Q4 with vias | **Without vias**: the layers below are kept whole for the ground return. The drain area is the whole output track |
| ESP32 antenna | At the board edge, not beyond it; 15 mm clear on both sides, on all layers |
| USB pair | 0.30 mm tracks, 0.20 mm apart, 40 mm long, no vias, over unbroken ground. About 89 Ω by formula for a 0.21 mm layer distance |
| Terminals at the edge | All six along the bottom edge, 11 to 12 mm from centre to centre. The fuse holders start about 16 mm from the edge, 5 mm behind the terminals |
| 2 oz copper | Not planned: some gaps are 0.196 mm and EasyEDA's rule for 2 oz is 0.203 mm |
