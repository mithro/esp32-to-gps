# Wiring an ESP32-C3 SuperMini to a GPS receiver

Every supported receiver uses the same three signal pins on the SuperMini.
Only the supply pin and the pad names on the receiver change.

> [!WARNING]
> None of this wiring has been tested on an ESP32 yet. The pad orders and
> voltages come from bench notes made while these receivers were wired to a
> Ten64 and to Raspberry Pis. See [Where this comes from](#where-this-comes-from).

## Pin assignment

![SuperMini pin assignment](images/pinout-supermini-gps.svg)

| SuperMini pin | Wire | Role |
|---|---|---|
| 5V | orange | 5 V supply, LC29H board only |
| G | black | ground |
| 3V3 | red | 3.3 V supply, u-blox boards |
| GPIO4 | yellow | ESP32 TX to GPS RX: commands and RTCM corrections |
| GPIO3 | blue | ESP32 RX from GPS TX: NMEA and UBX |
| GPIO1 | green | PPS input |

Everything is on the right-hand header, so one 8-way connector carries the
supply and all the signals.

Pins kept free:

* **GPIO2, GPIO8, GPIO9** are boot straps. A receiver holding one of them at
  the wrong level at reset stops the ESP32 booting.
* **GPIO20, GPIO21** are UART0. The ROM prints its boot log on GPIO21 at
  reset, which would otherwise be sent into the receiver's RX pin.

The UART is always crossed: the ESP32's TX (GPIO4) goes to the receiver's RX
pad, and the receiver's TX pad goes to the ESP32's RX (GPIO3).

## Reading the wire tables

Each receiver below has one table listing **every** pad on its header, in
the order the pads have on the board. A pad is either wired to a SuperMini
pin or marked **leave disconnected**, with what the pad is and why. Those
pads are crossed out in red on the diagram.

`scripts/gps_modules.py` holds the same record and refuses to load a
receiver that has a pad neither wired nor marked as disconnected.

## At a glance

| Receiver | Supply pin | Default baud | Level shifting | Corrections it accepts |
|---|---|---|---|---|
| [u-blox 7 board](#u-blox-7-board) | 3V3 | 9600 | none | RTCM 2.3 |
| [MAX-M10S breakout](#u-blox-max-m10s-breakout) | 3V3 | 38400 | none | RTCM 3 (not yet seen working) |
| [LC29H(AA) board](#quectel-lc29haa-board) | **5V** | 115200 | divider on GPIO4 | untested |
| [LEA-M8T on WD22UGRC](#u-blox-lea-m8t-on-the-huawei-wd22ugrc-card) | **3V3 only** | 9600 | none | untested |

## u-blox 7 board

This is the receiver the project calls "GT-U7": the u-blox 7 board that ran
on ten64 until 2026-09-06.

![SuperMini to the u-blox 7 board](images/wiring-ublox7.svg)

| Board pad | What the pad is | Wire | Connect to |
|---|---|---|---|
| PPS | one pulse per second | green | GPIO1 |
| TXD | serial output: NMEA and UBX | blue | GPIO3 |
| RXD | serial input: commands and RTCM corrections | yellow | GPIO4 |
| GND | ground | black | G |
| VCC | supply input, 3.3 V | red | 3V3 |

All five pads are wired. None is left disconnected.

* Every pin is 3.3 V logic, so no level shifting.
* This is the GoouuuTech GT-U7. Its header runs along the top edge of the
  board; the diagram turns the board a quarter turn anticlockwise so the
  header faces the SuperMini. Seen from above the pins in the diagram's
  orientation, the order is PPS, TXD, RXD, GND, VCC: green, blue, yellow,
  black, red.
* It accepts RTCM 2.3 corrections only.

## u-blox MAX-M10S breakout

![SuperMini to the MAX-M10S breakout](images/wiring-max-m10s.svg)

| Board pad | What the pad is | Wire | Connect to |
|---|---|---|---|
| VCC | supply input, 3.3 V | red | 3V3 |
| GND | ground | black | G |
| TX | serial output (the module's TX): NMEA and UBX | blue | GPIO3 |
| RX | serial input (the module's RX): commands and RTCM corrections | yellow | GPIO4 |
| PPS | one pulse per second; the square pad | green | GPIO1 |

All five pads are wired. None is left disconnected.

* Supply is 3.3 V (2.7 to 3.6 V). Never use the 5V pin.
* TX is the module's output and RX its input. If the module is silent, check
  these two wires first.
* With the header on the left, the silkscreen reads VCC, GND, TX, RX, PPS
  from the top; PPS has the square pad. The U.FL antenna connector and the
  backup cell are on the back.
* The module has no flash. The firmware has to send its configuration at
  every boot.

## Quectel LC29H(AA) board

![SuperMini to the LC29H(AA) board](images/wiring-lc29h.svg)

| Board pad | What the pad is | Wire | Connect to |
|---|---|---|---|
| P | one pulse per second, rising edge | green | GPIO1 |
| T2 | UART2 output: the same debug port as R2, 3 000 000 baud by default. 1.8 V logic. | none | **leave disconnected**: debug output only, and 1.8 V is below the ESP32's 2.48 V input-high threshold |
| R2 | UART2 input. UART2 is a second serial port that carries system debugging data only. 1.8 V logic, 1.98 V absolute maximum. | none | **leave disconnected**: the ESP32's 3.3 V exceeds its rating, and nothing the firmware needs is on UART2 |
| R1 | UART1 input: commands and RTCM corrections. 2.8 V logic, 3.08 V absolute maximum. | yellow | GPIO4, through the divider |
| T1 | UART1 output: NMEA, RTCM and PQTM. 2.8 V logic. | blue | GPIO3 |
| G | ground | black | G |
| V | supply input to the board's own regulator, 5 V | orange | 5V |
| ENT | test point beside the header, not on it. What it carries has not been identified. | none | **leave disconnected**: a probe pad, not a connection |
| R3, T3 | test points beside the header, not on it. Not a third serial port: the LC29H has only two UARTs. What they carry has not been identified. | none | **leave disconnected**: probe pads, not connections |

* **V takes 5 V.** The board has its own regulator. This was inferred from
  the regulator next to the POWER LED, not read from a datasheet, so check
  your board's listing before powering it.
* **R1 needs a divider.** UART1 is a 2.8 V domain with a 3.08 V absolute
  maximum, and the ESP32 drives 3.3 V. Put 1 kΩ in series with GPIO4 and
  5.6 kΩ from the R1 side of it to ground: 3.3 V × 5.6 / 6.6 = 2.8 V.
* T1 needs nothing. Its 2.8 V output is above the ESP32-C3's input-high
  threshold of 0.75 × 3.3 V = 2.48 V.
* With the header on the left, as in the diagram, the silkscreen reads
  P, T2, R2, R1, T1, G, V from the top: P is the end beside the PPS LED and
  ENT / R3 / T3, V the end beside the POWER LED and the regulator. The
  diagram's layout follows a photo of the board.

## u-blox LEA-M8T on the Huawei WD22UGRC card

![SuperMini to the LEA-M8T card](images/wiring-lea-m8t.svg)

| J2 pin | What the pin is | Wire | Connect to |
|---|---|---|---|
| 1, VANT | antenna bias input: the supply the card passes up the antenna cable to power an active antenna. The card does not generate it. | red link | J2 pin 2 (V+) for a 3.3 V active antenna. **Leave disconnected** for a passive antenna. |
| 2, V+ | supply input, fed straight to the module: 3.3 V only | red | 3V3 |
| 3, TxD | serial output: NMEA and UBX | blue | GPIO3 |
| 4 | unused connector position: no net in the reverse-engineered schematic | none | **leave disconnected**: it leads nowhere on the card |
| 5, RxD | serial input: commands and RTCM corrections | yellow | GPIO4 |
| 6, 1PPS | one pulse per second | green | GPIO1 |
| 7 | unused connector position: no net in the schematic | none | **leave disconnected**: it leads nowhere on the card |
| 8, GND | ground | black | G |

* **3.3 V only.** The card has no regulator, so V+ feeds the module directly.
  5 V destroys it.
* **J2 is 2 x 4, pins 1 to 8.** (Earlier notes said 2 x 5: the photos and
  the schematic both show 8 pins.) The reverse-engineered component layout
  marks pin 1. With J2 on the left, as in the diagram and the photos, pin 1
  is the top pin of the column at the card's edge; the odd pins run down that
  column and the even pins down the inner one.
* **Check pin 1 with a meter before powering anything:** the pinout is
  reverse-engineered and the card itself has no pin-1 marking. With the card
  unpowered, GND (pin 8) buzzes to the gold corner mounting pads, and VANT
  (pin 1) reads a few ohms to the SMB centre pin.
* **VANT is an input.** It is the antenna bias you supply. Link it to V+ for
  a 3.3 V active antenna and leave it open for a passive one.
* The rest of the diagram follows the photos and the component layout:
  the LEA-M8T module in the middle, the SMB antenna connector on the right
  edge, the 6V8 TVS diode below it, the "- +" pads below the module, and a
  gold mounting pad in each corner.

## The test benches

These two drawings record what is wired on the bench, antennas included, as
of 2026-12-24. They are not extra hook-ups to copy: the sections above are.

Each bench has one active helical antenna (L1, L2 and L5) feeding a 4-way
splitter. The antenna gets its supply through the splitter from whichever
receiver is on RF1+DC, so every receiver on that splitter loses its signal
when that one is off.

### The ESP32 nodes

![The ESP32 GPS bench](images/bench-esp32.svg)

| Splitter port | Node | Receiver |
|---|---|---|
| RF1+DC, powers the antenna | `esp32-gps-lc29h` | Quectel LC29H(AA) |
| RF2 | `esp32-gps-max-m10s` | u-blox MAX-M10S |
| RF3 | `esp32-gps-gt-u7` | u-blox 7 (GT-U7) |
| RF4 | none | |

> [!WARNING]
> The LC29H's two divider resistors are **not fitted** on this bench yet, so
> GPIO4 drives R1 at 3.3 V, above its 3.08 V maximum. See
> [Quectel LC29H(AA) board](#quectel-lc29haa-board).

### rpiz-gps's own receivers

![rpiz-gps and its two LC29H(AA) receivers](images/bench-rpiz-gps.svg)

rpiz-gps, a Raspberry Pi Zero W, hosts the three ESP32 nodes over USB and has
two more LC29H(AA) boards on its header. They have their own splitter and
antenna.

| Board | Splitter port | V | G | R1 | T1 | P |
|---|---|---|---|---|---|---|
| A, sets the Pi's clock | first (RF1+DC), powers the antenna | 2 | 6 | 8 (GPIO14) | 10 (GPIO15) | 12 (GPIO18) |
| B | second (RF2) | 4 | 14 | 22 (GPIO25), through 1 kΩ | 16 (GPIO23) | 18 (GPIO24) |

The numbers are header pins. T2 and R2 are not connected on either board.

* **The ports were tested** on 2026-12-24: with the second connector's lead
  off, board B lost its fix and board A kept its own. This splitter's model and
  port names are not recorded, so RF1+DC and RF2 are taken from the other one.
* **R1, T1 and P were seen working** on both boards on 2026-12-24. The V and G
  pins are as recorded, not checked directly.
* **Board A's R1 has no resistor recorded.** GPIO14 drives 3.3 V, above R1's
  3.08 V maximum, so it needs one in line or R1 left off. Board B's 1 kΩ has
  not been checked on the board itself.
* **The colours mark signals.** They may not be the real wire colours, and
  they differ from the ESP32 drawings.

## Where this comes from

| Fact | Source | Checked on an ESP32? |
|---|---|---|
| SuperMini dimensions and pin order | `scripts/generate_supermini.py` in [esp32-to-433mhz](https://github.com/mithro/esp32-to-433mhz) | no ESP32 has been wired yet |
| u-blox 7 (GT-U7) header order | the order seen from above the pins, as given by its owner on 2026-10-08; agrees with the order recorded on ten64 on 2026-08-25 | no |
| u-blox 7 (GT-U7) board layout | the GT-U7's dimensioned drawing (27.6 x 26.6 mm, 2.54 mm header) and product photos, 2026-10-08 | no |
| u-blox 7 3.3 V supply and logic | ten64 bench session, 2026-08-25, where it ran from the Ten64's 3.3 V rail | no |
| MAX-M10S pad names, order and layout | product photos of both sides, 2026-10-08 | no |
| MAX-M10S 3.3 V supply, 38400 baud | ten64 wiring page `maxm10s-wiring.html`; the module ran on ten64 from 2026-09-06 | no |
| LC29H pad order and layout | a photo of the board, 2026-09-27 (ten64 LC29H bring-up session) | no |
| LC29H 5 V supply, 2.8 V UART1, 1.8 V UART2 | ten64 wiring page `lc29h-wiring.html`; the module answered at 115200 baud on a Pi Zero W | no |
| LEA-M8T J2 pinout (2 x 4) and pin 1 | the reverse-engineered WD22UGRC schematic and component layout (`wd22ugrc-lea-m8t-schematic.pdf`, 2025-05-19) | no, and the card has never been powered |
| LEA-M8T card layout | photos of both sides of the two cards, 2026-09-27, and the component layout | no |
| ESP32 bench: splitter ports, antenna, wire colours, divider not fitted | its owner, 2026-12-24 | yes, as wired on the bench |
| rpiz-gps: header pins of its two LC29H(AA) boards | its owner's wiring page, 2026-09-29, and reads of the Pi on 2026-12-24 | not an ESP32 |
| Only RF1 of a splitter passes DC | product pages of two splitters with the same port layout; no data sheet found for the WGF-4-1100/1700-SMA | no |
| GPIO2, GPIO8, GPIO9 are boot straps | the pin rules in esp32-to-433mhz | no |

## Regenerating the drawings

```
uv run scripts/draw_pinout.py
uv run scripts/draw_wiring.py
uv run scripts/draw_bench.py
```

The wiring data is in `scripts/gps_modules.py`, and what is on which antenna
port is at the top of `scripts/draw_bench.py`. CI regenerates every drawing
and fails if the result differs from what is committed.
