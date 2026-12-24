#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Draw the two GPS test setups as they are wired, antennas included:

* docs/images/bench-esp32.svg: the three ESP32 nodes, one per receiver, on
  one 4-way antenna splitter.
* docs/images/bench-rpiz-gps.svg: the two LC29H(AA) boards on rpiz-gps's own
  header, on a second splitter, and the USB hub the nodes hang off.

These record a bench, not a recommended hook-up: docs/wiring.md has that.
What is on which port is set by the constants below; change them when the
bench changes. The boards, pads and ESP32 wires come from gps_modules.py and
supermini.py, so they cannot drift from the wiring diagrams.

Everything is drawn as plain shapes and text. The boards are not to scale.
"""

from __future__ import annotations

import dataclasses
import itertools
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import supermini as sm  # noqa: E402
from draw_wiring import LANE, NC, Layout, Pt, best_layout, draw_divider, draw_module, draw_pads, draw_supermini, simplify, tangle  # noqa: E402
from gps_modules import LC29H, MAXM10S, UBLOX7, Module  # noqa: E402
from svgdraw import INK, MUTED, S, View, page  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "images"

# --- The ESP32 bench ---------------------------------------------------------
BENCH_DATE = "2026-12-24"
# (splitter port, node name, receiver), top to bottom.
NODES = (
    ("RF1+DC", "esp32-gps-lc29h", LC29H),
    ("RF2", "esp32-gps-max-m10s", MAXM10S),
    ("RF3", "esp32-gps-gt-u7", UBLOX7),
)
DIVIDER_FITTED = False  # the LC29H's two resistors on R1 (docs/wiring.md)

# --- rpiz-gps ----------------------------------------------------------------
# (board, pad, Pi header pin, Pi signal, colour name, seen working on 2026-12-24)
PI_WIRES = (
    ("A", "V", 2, "5V", "red", False),
    ("A", "G", 6, "GND", "brown", False),
    ("A", "R1", 8, "GPIO14 (TXD)", "yellow", True),
    ("A", "T1", 10, "GPIO15 (RXD)", "orange", True),
    ("A", "P", 12, "GPIO18", "purple", True),
    ("B", "V", 4, "5V", "red", False),
    ("B", "G", 14, "GND", "brown", False),
    ("B", "T1", 16, "GPIO23", "orange", True),
    ("B", "P", 18, "GPIO24", "purple", True),
    ("B", "R1", 22, "GPIO25", "yellow", True),
)
# Which splitter port each board is on, tested on 2026-12-24.
PI_PORTS = {"A": "RF1+DC", "B": "RF2"}
PI_FILL = {"red": "#d81e1e", "brown": "#8d5524", "orange": "#f28c1e", "yellow": "#f2d21e", "purple": "#8b5cf6"}

COAX = "#4a4f5a"
POWER = "#c39bff"  # the band behind a coax that also carries the antenna's supply
GOLD = "#d9b44a"
PORTS = ("RF1+DC", "RF2", "RF3", "RF4")
PORT_PITCH = 6.0
SPLITTER_H = 13.0


def coax(v: View, pts: list[Pt], power: bool = False) -> None:
    if power:
        v.wire(pts, POWER, width=2.2, crimps=False)
    d = "M " + " L ".join(f"{x * S:.1f} {y * S:.1f}" for x, y in pts)
    for stroke, width in ((POWER if power else "#ffffff", 1.15), (COAX, 0.75)):  # the rim shows it over a dark board
        v.items.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width * S:.1f}" stroke-linejoin="round" stroke-linecap="round"/>')


def flow(v: View, x: float, y: float, way: str) -> None:
    """A small arrow on a coax: the way the antenna's supply flows."""
    d = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[way]
    tip, base = (x + d[0] * 0.8, y + d[1] * 0.8), (x - d[0] * 0.6, y - d[1] * 0.6)
    side = (d[1] * 0.8, d[0] * 0.8)
    pts = [tip, (base[0] + side[0], base[1] + side[1]), (base[0] - side[0], base[1] - side[1])]
    v.items.append(f'<polygon points="{" ".join(f"{px * S:.1f},{py * S:.1f}" for px, py in pts)}" fill="#ffffff" stroke="{INK}" stroke-width="{0.12 * S:.2f}"/>')


def plug(v: View, x: float, y0: float, y1: float) -> None:
    """An SMA connector on a vertical axis."""
    v.rect(x - 0.9, y0, x + 0.9, y1, fill=GOLD, stroke=INK, width=0.1, rx=0.2)
    n = 3
    for i in range(1, n):
        y = y0 + (y1 - y0) * i / n
        v.line(x - 0.9, y, x + 0.9, y, width=0.06)


def port_x(x0: float, port: str) -> float:
    return x0 + 4.5 + PORTS.index(port) * PORT_PITCH


def draw_splitter(v: View, x0: float, y0: float, model: str, used: tuple[str, ...]) -> tuple[float, float]:
    """The splitter, receiver ports along the bottom; returns its antenna port."""
    w = 2 * 4.5 + 3 * PORT_PITCH
    ax = x0 + w / 2
    plug(v, ax, y0 - 2.0, y0)
    for p in PORTS:
        plug(v, port_x(x0, p), y0 + SPLITTER_H, y0 + SPLITTER_H + 2.0)
    v.rect(x0, y0, x0 + w, y0 + SPLITTER_H, fill="#dfe2e7", stroke=INK, width=0.2, rx=0.6)
    v.text(ax, y0 + 1.6, "antenna", size=0.95)
    v.text(ax, y0 + 5.0, "4-way splitter", size=1.3, weight="bold")
    v.text(ax, y0 + 7.0, model, size=0.95)
    for p in PORTS:
        v.text(port_x(x0, p), y0 + SPLITTER_H - 1.4, p, size=1.0, weight="bold", fill=INK if p in used else MUTED)
    return ax, y0 - 2.0


def draw_helical(v: View, x: float, y0: float) -> tuple[float, float]:
    """A helical antenna standing on its SMA plug; returns the plug's end."""
    plug(v, x, y0 + 11.0, y0 + 13.0)
    v.rect(x - 4.6, y0, x + 4.6, y0 + 9.0, fill="#26262e", stroke=INK, width=0.2, rx=1.6)
    v.rect(x - 5.2, y0 + 7.2, x + 5.2, y0 + 11.0, fill="#33343e", stroke=INK, width=0.2, rx=0.6)
    v.text(x, y0 + 4.2, "helical", size=1.1, weight="bold", fill="#ffffff")
    v.text(x, y0 + 9.1, "L1 L2 L5", size=0.9, fill="#ffffff")
    return x, y0 + 13.0


def antenna_run(v: View, plug_end: Pt, port: Pt, between: float, power: bool) -> None:
    """The coax from the splitter's antenna port to the antenna's plug."""
    (px, py), (sx, sy) = plug_end, port
    top = sy - 2.4
    coax(v, [(sx, sy), (sx, top), (between, top), (between, py + 2.2), (px, py + 2.2), (px, py)], power)
    if power:
        flow(v, (sx + between) / 2, top, "left")
        flow(v, (px + between) / 2, py + 2.2, "left")


def ufl_run(lay: Layout, lane: float) -> list[Pt]:
    """The coax from a board's U.FL connector to a lane right of the board,
    round the parts drawn on it. Board frame, plus the layout's offset."""
    mx, my, key = lay.mx, lay.my, lay.mod.key
    if key == "max-m10s":  # on the back, under the PPS end of the module
        y = my + lay.h - 3.1
        return [(mx + lay.mod.width, y), (lane, y)]
    f = next(f for f in lay.mod.features if f.label == "U.FL antenna")
    x, y = mx + f.x, my + f.y
    if key == "lc29h":  # between the LDO and the POWER LED, then along the foot
        foot = my + lay.h - 1.35
        return [(x, y), (mx + 17.7, y), (mx + 17.7, foot), (lane, foot)]
    return [(x, y), (lane, y)]


def draw_back_ufl(v: View, lay: Layout) -> None:
    """The MAX-M10S breakout's U.FL, seen through the board."""
    x, y = lay.mx + lay.mod.width - 1.5, lay.my + lay.h - 3.1
    v.line(x, y, lay.mx + lay.mod.width, y, stroke="#ffffff", width=0.3, dash="4 3")
    v.rect(x - 1.1, y - 1.1, x + 0.4, y + 1.1, fill="none", stroke="#ffffff", width=0.15, dash="4 3")


def warn(v: View, x: float, y: float, r: float = 1.0) -> None:
    v.circle(x, y, r, fill=NC, stroke="#ffffff", width=0.2)
    v.text(x, y + 0.05, "!", size=1.5, weight="bold", fill="#ffffff")


def callout(v: View, x: float, y: float, w: float, title: str, lines: tuple[str, ...], warning: bool = True) -> float:
    """A boxed note; returns its bottom."""
    h = 3.6 + 1.6 * len(lines)
    v.rect(x, y, x + w, y + h, fill="#ffffff", stroke=NC if warning else MUTED, width=0.2, rx=0.5)
    if warning:
        warn(v, x + 1.7, y + 1.8, 0.9)
    v.text(x + (3.2 if warning else 1.0), y + 1.8, title, size=1.0, anchor="start", weight="bold")
    for i, line in enumerate(lines):
        v.text(x + 1.0, y + 3.9 + 1.6 * i, line, size=0.95, anchor="start")
    return y + h


def swatch(v: View, x: float, y: float, fill: str) -> None:
    v.rect(x, y - 0.55, x + 3.6, y + 0.55, fill=fill, stroke=INK, width=0.1, rx=0.45)


def notes(v: View, x: float, y: float, lines: tuple[str, ...]) -> float:
    for line in lines:
        v.circle(x + 0.5, y, 0.3, fill=INK, stroke="none")
        v.text(x + 1.7, y, line, size=1.05, anchor="start")
        y += 2.0
    return y


def coax_key(v: View, x: float, y: float, supplier: str) -> None:
    coax(v, [(x, y), (x + 4.5, y)], power=True)
    v.text(x + 6.2, y, "coax that also carries the antenna's supply,", size=1.05, anchor="start")
    v.text(x + 6.2, y + 1.6, supplier, size=1.05, anchor="start")
    coax(v, [(x, y + 4.4), (x + 4.5, y + 4.4)])
    v.text(x + 6.2, y + 4.4, "coax, signal only", size=1.05, anchor="start")


def write(name: str, w: float, h: float, v: View) -> None:
    path = OUT / name
    path.write_text(page(w, h, [v.svg_group(0, 0)]))
    print(f"wrote {path.relative_to(path.parents[2])}")


# --- The ESP32 bench ---------------------------------------------------------
def as_wired(mod: Module) -> Module:
    return mod if DIVIDER_FITTED or not mod.divider else dataclasses.replace(mod, divider=None)


def draw_esp32_bench() -> None:
    w, sx = 100.0, 70.5
    v = View(w, 0)
    v.text(w / 2, 3.2, "The ESP32 GPS bench: three receivers on one antenna", size=1.9, weight="bold")
    v.text(w / 2, 6.0, f"As wired on {BENCH_DATE}. Boards seen from their component side, not to scale.", size=1.1)

    used = tuple(p for p, _, _ in NODES)
    ant = draw_splitter(v, sx, 14.5, "WGF-4-1100/1700-SMA", used)
    supplier = next(n for p, n, _ in NODES if p == "RF1+DC")
    coax_key(v, 4.0, 11.5, f"from {supplier} on RF1+DC")
    v.text(41.0, 22.0, "Active helical antenna,", size=1.05, anchor="end")
    v.text(41.0, 23.6, "SMA plug in its base", size=1.05, anchor="end")
    antenna_run(v, draw_helical(v, 48.5, 12.0), ant, 60.5, power=True)

    top = 36.5
    for port, node, mod in NODES:
        mod = as_wired(mod)
        lay = best_layout(mod)
        ox, oy = 4.0, top + max(4.4, 6.0 - lay.my)
        v.text(ox, top, f"{node}, on {port}", size=1.45, anchor="start", weight="bold")
        g = View(0, 0)
        draw_module(g, lay)
        draw_supermini(g, {x.pin for x in mod.wires})
        if mod.key == "max-m10s":
            draw_back_ufl(g, lay)
        for x in mod.wires:
            g.wire(lay.routes[x.pad], sm.WIRES[x.pin][1])
        if mod.divider:
            draw_divider(g, lay)
        draw_pads(g, lay)
        bottom = max(sm.BOARD_H, lay.my + lay.h)
        if mod.key == "lc29h" and not DIVIDER_FITTED:
            px, py = lay.pad_xy("R1")
            warn(g, px - 3.6, py)
            bottom = max(bottom, callout(g, 0, sm.BOARD_H + 1.6, 19.5, "Two resistors not fitted yet", (
                "R1 needs 1 kΩ in line and 5.6 kΩ", "to ground. GPIO4 drives 3.3 V and", "R1's maximum is 3.08 V.")))
        lane = port_x(sx, port)
        run = [(x + ox, y + oy) for x, y in ufl_run(lay, lane - ox)]
        v.items.append(g.svg_group(ox, oy))
        coax(v, [*run, (lane, 14.5 + SPLITTER_H + 2.0)], power=port == "RF1+DC")
        if port == "RF1+DC":
            flow(v, lane, (run[-1][1] + 14.5 + SPLITTER_H + 2.0) / 2, "up")
        if mod.key == "max-m10s":
            v.text(lane - 1.2, run[-1][1] + 1.6, "U.FL is on the back of this board", size=0.95, anchor="end")
        top = oy + bottom + 4.6

    y = top - 0.6
    v.text(4.0, y, "Wires", size=1.2, anchor="start", weight="bold")
    keys = (("3V3", "3V3 to VCC (GT-U7, MAX-M10S)"), ("5V", "5V to V (LC29H)"), ("G", "G to ground"),
            ("4", "GPIO4 to the receiver's RX"), ("3", "GPIO3 from the receiver's TX"), ("1", "GPIO1 from PPS"))
    for i, (pin, what) in enumerate(keys):
        colour, fill = sm.WIRES[pin]
        x, yy = 4.0 + (i // 3) * 46.0, y + 2.5 + (i % 3) * 2.2
        swatch(v, x, yy, fill)
        v.text(x + 4.6, yy, colour, size=1.05, anchor="start", weight="bold")
        v.text(x + 10.6, yy, what, size=1.05, anchor="start")
    y = notes(v, 4.0, y + 10.6, (
        "Only RF1 is taken to pass DC, as on other splitters with these port names; no data sheet was found for this one.",
        "With the node on RF1+DC off, the antenna has no supply and every receiver loses its signal.",
        "RF4 is free. Each node's USB-C goes to rpiz-gps through a USB hub.",
    ))
    write("bench-esp32.svg", w, y + 0.6, v)


# --- rpiz-gps ----------------------------------------------------------------
PI_W, PI_H = 30.0, 65.0
PI_X = 4.0


def pi_pin(n: int, y0: float) -> Pt:
    """Header pin centre. The Pi is turned a quarter turn clockwise, so the
    header is its right edge, pin 1 at the top, even pins outermost."""
    row = (n - 1) // 2
    return PI_X + PI_W - (2.23 if n % 2 == 0 else 4.77), y0 + (PI_H - 19 * 2.54) / 2 + row * 2.54


class Block(Layout):
    """An LC29H board placed by hand, for its geometry only."""

    def __init__(self, mod: Module, mx: float, my: float):
        self.mod, self.mx, self.my, self.cols, self.routes = mod, mx, my, 1, {}
        self.h = mod.top + max(p.row for p in mod.pads) * mod.pitch + mod.foot


def pi_routes(blocks: dict[str, Block], y0: float) -> dict[str, list[Pt]]:
    """One lane per wire. Each board's lane order is searched in turn, the
    other's held, until neither changes: fewest clashes, then crossings."""
    x0 = PI_X + PI_W + 3.0

    def build(lanes: dict[str, int]) -> dict[str, list[Pt]]:
        out = {}
        for b, pad, pin, *_ in PI_WIRES:
            (xs, ys), (px, py), lx = pi_pin(pin, y0), blocks[b].pad_xy(pad), x0 + lanes[b + pad] * LANE
            out[b + pad] = simplify([(xs, ys), (lx, ys), (lx, py), (px, py)])
        return out

    def key(lanes: dict[str, int]) -> tuple:
        r = build(lanes)
        length = sum(abs(x1 - x0_) + abs(y1 - y0_) for p in r.values() for (x0_, y0_), (x1, y1) in zip(p, p[1:]))
        return (*tangle(r), round(length, 3), tuple(lanes.values()))

    best = None
    for first in ("A", "B"):
        other = "B" if first == "A" else "A"
        names = {b: [b + w[1] for w in PI_WIRES if w[0] == b] for b in "AB"}
        lanes = {n: i for i, n in enumerate(names[first] + names[other])}
        while True:
            before = key(lanes)
            for b, base in ((first, 0), (other, 5)):
                lanes = min(({**lanes, **{n: base + k for n, k in zip(names[b], order)}} for order in itertools.permutations(range(5))), key=key)
            if key(lanes) == before:
                break
        if best is None or key(lanes) < key(best):
            best = lanes
    clash, cross = tangle(build(best))
    print(f"rpiz-gps: {cross} crossings, {clash} clashes")
    return build(best)


def draw_pi(v: View, y0: float) -> None:
    v.rect(PI_X, y0, PI_X + PI_W, y0 + PI_H, fill="#2f7d4a", stroke=INK, width=0.25, rx=2.4)
    for x in (PI_X + 3.5, PI_X + PI_W - 3.5):
        for y in (y0 + 3.5, y0 + PI_H - 3.5):
            v.circle(x, y, 2.2, fill="#e8c25a", stroke=INK, width=0.1)
            v.circle(x, y, 1.3, fill="#ffffff", stroke=INK, width=0.08)
    v.text(PI_X + 3.2, y0 + PI_H / 2 + 9.0, "Raspberry Pi", size=1.5, anchor="start", weight="bold", fill="#ffffff")
    v.text(PI_X + 3.2, y0 + PI_H / 2 + 11.2, "Zero W", size=1.5, anchor="start", weight="bold", fill="#ffffff")
    v.text(PI_X + 3.2, y0 + PI_H / 2 + 13.8, "rpiz-gps", size=1.2, anchor="start", fill="#ffffff")
    used = {w[2]: w[3] for w in PI_WIRES}
    for n in range(1, 41):
        x, y = pi_pin(n, y0)
        v.pad(x, y, used=n in used, square=n == 1)
        if n in used:
            v.text(PI_X + PI_W - 6.6, y, str(n), size=1.05, anchor="end", fill="#ffffff", weight="bold")
            v.text(PI_X + PI_W - 9.4, y, used[n], size=1.05, anchor="end", fill="#ffffff")


def draw_rpiz_gps() -> None:
    w, sx = 110.0, 79.5
    v = View(w, 0)
    v.text(w / 2, 3.2, "rpiz-gps: two LC29H(AA) receivers on a Raspberry Pi", size=1.9, weight="bold")
    v.text(w / 2, 6.0, f"As wired on {BENCH_DATE}. Boards seen from their component side, not to scale.", size=1.1)
    ant = draw_splitter(v, sx, 14.5, "a second one", tuple(PI_PORTS.values()))
    v.text(48.0, 22.0, "A second active helical antenna,", size=1.05, anchor="end")
    v.text(48.0, 23.6, "SMA plug in its base", size=1.05, anchor="end")
    antenna_run(v, draw_helical(v, 55.5, 12.0), ant, 68.0, power=True)
    coax_key(v, 4.0, 11.5, "from board A on RF1+DC")

    foot = 14.5 + SPLITTER_H + 2.0
    lanes = {"A": (99.0, foot + 5.4), "B": (103.5, foot + 2.7)}  # (lane, height it leaves its port at)
    y0 = 42.0
    mod = dataclasses.replace(LC29H, divider=None)
    mx = PI_X + PI_W + 3.0 + 9 * LANE + 3.0 + 2.6
    blocks = {"A": Block(mod, mx, y0 - 0.6), "B": Block(mod, mx, y0 + 38.4)}
    for b, blk in blocks.items():
        (lane, across), port = lanes[b], PI_PORTS[b]
        px = port_x(sx, port)
        run = [*ufl_run(blk, lane), (lane, across), (px, across), (px, foot)]
        head = f"board {b}, on {port}"
        blk.mod = dataclasses.replace(mod, heading=f"LC29H(AA), {head}")
        draw_module(v, blk)
        coax(v, run, power=port == "RF1+DC")
        if port == "RF1+DC":
            flow(v, lane, (across + blk.my + blk.h) / 2, "up")
            flow(v, (lane + px) / 2, across, "left")

    draw_pi(v, y0)
    routes = pi_routes(blocks, y0)
    for b, pad, _, _, colour, _ in PI_WIRES:
        v.wire(routes[b + pad], PI_FILL[colour])
    for blk in blocks.values():
        draw_pads(v, blk)
    ax, ay = blocks["A"].pad_xy("R1")
    warn(v, ax - 4.0, ay)
    bx, by = blocks["B"].pad_xy("R1")
    v.rect(bx - 5.6, by - 0.65, bx - 2.4, by + 0.65, fill="#ffffff", stroke=INK, width=0.14, rx=0.15)
    v.text(bx - 4.0, by, "1 kΩ", size=0.85, weight="bold")

    y = max(y0 + PI_H, blocks["B"].my + blocks["B"].h) + 3.5
    callout(v, 4.0, y, 49.0, "Board A's R1 has no resistor recorded", (
        "GPIO14 drives 3.3 V and R1's maximum is 3.08 V, so it needs", "one in line, as board B has, or R1 left off."))
    callout(v, 57.0, y, 49.0, "Board B's 1 kΩ has not been checked", (
        "It is recorded for R1, but not confirmed on the board itself.",), warning=False)

    y += 10.4
    v.text(4.0, y, "Wires", size=1.2, anchor="start", weight="bold")
    v.text(57.0, y, "Seen working", size=1.2, anchor="start", weight="bold")
    for colour, what in (("red", "V: 5 V supply"), ("brown", "G: ground"), ("yellow", "R1: the Pi's TX to the receiver"),
                         ("orange", "T1: the receiver to the Pi's RX"), ("purple", "P: one pulse per second")):
        y += 2.3
        swatch(v, 4.0, y, PI_FILL[colour])
        v.text(8.6, y, colour, size=1.05, anchor="start", weight="bold")
        v.text(15.0, y, what, size=1.05, anchor="start")
        seen = all(x[5] for x in PI_WIRES if x[4] == colour)
        v.text(57.0, y, f"on both boards, {BENCH_DATE}" if seen else "recorded, but not checked directly", size=1.05, anchor="start")
    y += 4.2
    # What hangs off the Pi's USB.
    v.text(4.0, y, "USB", size=1.2, anchor="start", weight="bold")
    boxes = ((4.0, 26.0, "PoE / Ethernet / USB HAT", "under the Pi"), (36.0, 18.0, "USB hub", "Genesys Logic"))
    y += 2.4
    mid = y + 6.6
    for x, bw, a, b in boxes:
        v.rect(x, mid - 2.6, x + bw, mid + 2.6, fill="#eef0f3", stroke=INK, width=0.15, rx=0.5)
        v.text(x + bw / 2, mid - 0.8, a, size=1.1, weight="bold")
        v.text(x + bw / 2, mid + 1.1, b, size=0.95)
    coax(v, [(30.0, mid), (36.0, mid)])
    for i, (_, node, m) in enumerate(NODES):
        yy = mid + (i - 1) * 4.6
        coax(v, [(54.0, mid), (60.0, mid), (60.0, yy), (66.0, yy)])
        v.rect(66.0, yy - 1.8, 106.0, yy + 1.8, fill="#eef0f3", stroke=INK, width=0.15, rx=0.5)
        v.text(67.4, yy, node, size=1.1, anchor="start", weight="bold")
        v.text(84.0, yy, {"lc29h": "LC29H(AA)", "max-m10s": "MAX-M10S", "ublox7": "GT-U7"}[m.key], size=1.05, anchor="start")
    y = notes(v, 4.0, mid + 9.6, (
        "Board A sets the Pi's clock and, on RF1+DC, powers the antenna for both. Board B is the second receiver.",
        "The colours here mark signals. They may not be the real wire colours, and they differ from the ESP32 diagrams.",
        "This splitter's model and port names are not recorded: it is drawn like the ESP32 bench's, and only RF1 is taken to pass DC.",
    ))
    write("bench-rpiz-gps.svg", w, y + 0.6, v)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    draw_esp32_bench()
    draw_rpiz_gps()


if __name__ == "__main__":
    main()
