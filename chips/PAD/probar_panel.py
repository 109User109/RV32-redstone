"""Precarga por las palancas de VIDEO. Prueba el recorrido cerrado sin control externo."""

import argparse
import json
from pathlib import Path

from verificar import HERE, Bench  # isort: split

from laboratorio import HALF

ROW = 15
ADDR = 2 * ROW
PERIOD = 2 * HALF


def drawing():
    left = [
        "                                ",
        "    ####.  #...#  .###.  .###.  ",
        "    #...#  #...#  ....#  #...#  ",
        "    #...#  #...#  ....#  ....#  ",
        "    ####.  #...#  .###.  ...#.  ",
        "    #.#..  #...#  ....#  ..#..  ",
        "    #..#.  .#.#.  ....#  .#...  ",
        "    #...#  ..#..  ####.  #####  ",
        "                                ",
        "                                ",
        " .############################. ",
        " #                            # ",
        " #  .   .   .   .   .   .   . # ",
        " #                            # ",
        "                                ",
        "#                               ",
        "                                ",
        " #                            # ",
        " #  .   .   .   .   .   .   . # ",
        " #                            # ",
        " .############################. ",
        "                                ",
        "                                ",
        "   #    #    #    #    #    #   ",
        "    #    #    #    #    #    #  ",
        "     #    #    #    #    #    # ",
        "    #    #    #    #    #    #  ",
        "   #    #    #    #    #    #   ",
    ]
    right = [
        "                                ",
        "            ####                ",
        "           #    #               ",
        "                #               ",
        "                #               ",
        "     ######################     ",
        "    ##                    ##    ",
        "   ##                      ##   ",
        "   #    ##             ##   #   ",
        "   #    ##             ##   #   ",
        "   #  ######                #   ",
        "  ##  ######       ##       ##  ",
        "  #     ##         ##        #  ",
        "  #     ##                   #  ",
        "  #          ##  ##          #  ",
        " ##                          ## ",
        " #       ##############       # ",
        " #      ##            ##      # ",
        " #     ##              ##     # ",
        " #    ##                ##    # ",
        "  ####                    ####  ",
        "                                ",
        "                                ",
        "   ####   .##.   ###.    .##.   ",
        "   #..#   #..#   #..#    #..#   ",
        "   ####   ####   #..#    .##.   ",
        "   #...   #..#   #..#    #..#   ",
        "   #...   #..#   ###.    .##.   ",
    ]
    words = [0] * 64
    for r, pair in enumerate(zip(left, right, strict=True)):
        for half, line in enumerate(pair):
            assert len(line) == 32, (r, line)
            words[2 * r + half] = sum((ch == "#") << i for i, ch in enumerate(line))
    assert words[ADDR] == 1
    return words


def preview(frame):
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="528" viewBox="0 0 1040 528">
<title>PAD · Lectura del visor en la parcela 18</title>
<defs>
<pattern id="off" width="16" height="16" patternUnits="userSpaceOnUse" x="8" y="8"><rect x="6" y="6" width="4" height="4" fill="#563932"/></pattern>
<radialGradient id="glow"><stop stop-color="#ffbe52" stop-opacity=".8"/><stop offset="1" stop-color="#ff8316" stop-opacity="0"/></radialGradient>
<g id="on"><circle r="11" fill="url(#glow)"/><rect x="-2" y="-2" width="4" height="4" fill="#fff2be"/></g>
</defs>
<rect width="1040" height="528" fill="#167782"/>
<rect x="4" y="4" width="1032" height="520" fill="#40454d"/>
<rect x="8" y="8" width="1024" height="512" fill="#101015"/>
<rect x="8" y="8" width="1024" height="512" fill="url(#off)"/>"""
    ]
    for i in range(2048):
        if frame >> i & 1:
            svg.append(
                f'<use href="#on" x="{16 + 16 * (i % 64)}" y="{16 + 16 * (i // 64)}"/>'
            )
    (HERE / "visor.svg").write_text("\n".join([*svg, "</svg>", ""]))


def test(motor, mode, save, read):
    t = Bench(motor, HERE, mode, "laboratorio")
    meta = json.loads((HERE / "pines.json").read_text())["laboratorio"]
    if save or read:
        assert mode == "normal"
        x, y, z = meta["origen_mundial"]
        t.command = (
            [motor, read, "lectura"]
            if read
            else [motor, t.command[1], "precarga", save]
        ) + list(map(str, (x % 512, y, z % 512)))
    words = drawing()
    t.tick(400)
    if not read:
        t.drive("BE", 15)
        t.drive("WE", 1)
        for i, v in enumerate(words):
            if v == 0:
                continue
            t.drive("AW", i)
            t.drive("WD", v)
            t.tick(224)
            t.drive("CLK", 1)
            t.tick(200)
            t.sample(t.probes["Q"], i, v)
            t.drive("CLK", 0)
            t.tick(80)
        t.drive("WD", 0)
        t.drive("AW", ADDR)
        t.drive("ROTAR", 1)
        t.tick(400)
    for k, v in {
        "BE": 15,
        "WE": 1,
        "CLK": 0,
        "ROTAR": 1,
        "WD": 0,
        "AW": ADDR,
        "BOTONES": 0,
    }.items():
        t.sample(t.pins[k], k, v)

    def check(index):
        words[ADDR] = 1 << (index % 32)
        t.sample(t.probes["Q"], ("cursor", index), words[ADDR])
        t.sample(
            t.probes["PIX"],
            ("pantalla", index),
            sum(w << (32 * i) for i, w in enumerate(words)),
        )

    check(0)
    if read:
        t.sample(t.probes["PIX"], "visor", None)

    def select(value):
        t.drive("BOTONES", value)
        t.tick(12)
        for name in ("KEYS", "TESTIGOS"):
            t.sample(t.probes[name], (name, value), value)

    for value in (2, 4, 8, 16, 32, 64, 128, 192, 254):
        select(value)
        t.tick(PERIOD - 12)
        check(0)
    # Cada tramo arranca con la misma fase. Comprobar que al detener
    # RUN no entra una escritura adicional y que se conserva el fondo.
    index = 0
    for keys, steps in ((1, 5), (17, 24), (255, 3)):
        select(keys)
        t.tick(PERIOD - 12)
        for j in range(steps):
            if j:
                t.tick(PERIOD)
            index += 1
            check(index)
        select(keys & 254)
        t.tick(PERIOD * 2 - 12)
        check(index)
        t.sample(t.probes["CLK"], index, 0)
        t.sample(t.probes["WD"], index, 1 << ((index + 1) % 32))
    select(0)
    t.tick(400)
    check(32)
    traces = t.run()
    if read:
        preview(traces["visor"][0])
    print(
        mode,
        read or save or "esquema",
        "32 avances, tres pausas, retorno al inicio y 2048 luces correctos",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor")
    p.add_argument("modo", choices=["normal", "redpiler"])
    group = p.add_mutually_exclusive_group()
    group.add_argument("--guardar", type=Path)
    group.add_argument("--leer", type=Path)
    a = p.parse_args()
    test(a.motor, a.modo, a.guardar, a.leer)
