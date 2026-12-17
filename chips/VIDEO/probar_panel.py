"""Carga el dibujo con el botón del visor y prueba cada combinación de ojos."""

import argparse
import json
from pathlib import Path

from verificar import HERE, WAIT, Bench  # isort: split

from laboratorio import EYES

ROW = 13
ADDR = 2 * ROW


def drawing():
    # Mitad izquierda con un robot, derecha con la inscripción RV32.
    robot = [
        "                                ",
        "               ##               ",
        "              ####              ",
        "               ##               ",
        "               ##               ",
        "       ##################       ",
        "      ##                ##      ",
        "     ##                  ##     ",
        "     #    ############    #     ",
        "     #                    #     ",
        "  ####  ################  ####  ",
        "  #  # ##              ## #  #  ",
        "  #  # #                # #  #  ",
        "  #  # #                # #  #  ",
        "  #  # #                # #  #  ",
        "  #  # ##              ## #  #  ",
        "  ####  ################  ####  ",
        "     #                    #     ",
        "     #    #          #    #     ",
        "     ##    ##########    ##     ",
        "      ##                ##      ",
        "       ##################       ",
        "            #      #            ",
        "        ################        ",
        "      ###              ###      ",
        "    ###    ##########    ###    ",
        "   ##      #        #      ##   ",
        "   #   #   # ##  ## #   #   #   ",
        "   #   #   #        #   #   #   ",
        "   #   #   ##########   #   #   ",
        "       #                #       ",
        "                                ",
    ]
    logo = [
        "####.  #...#  ####.  .###.",
        "#...#  #...#  ....#  #...#",
        "#...#  #...#  ....#  ....#",
        "####.  #...#  .###.  ...#.",
        "#.#..  #...#  ....#  ..#..",
        "#..#.  .#.#.  ....#  .#...",
        "#...#  ..#..  ####.  #####",
    ]
    right = [[" "] * 32 for _ in robot]
    for y, s in enumerate(logo, 12):
        right[y][3:29] = s
    for sign in (1, -1):
        for x in range(2, 30):
            y = 9 if 7 <= x < 25 else 7
            right[y if sign == 1 else 31 - y][x] = "#"
        for x in (7, 24):
            right[8 if sign == 1 else 23][x] = "#"
        for x in (3, 9, 15, 21, 27):
            y = 4 if sign == 1 else 27
            right[y][x] = "#"
    assert len(robot) == 32
    words = []
    for left, row in zip(robot, right, strict=True):
        for s in (left, row):
            assert len(s) == 32
            words.append(sum((c == "#") << i for i, c in enumerate(s)))
    return words


def preview(word):
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="528" viewBox="0 0 1040 528">
<title>VIDEO · 2.048 lámparas leídas en la parcela 17</title>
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
        if word >> i & 1:
            svg.append(
                f'<use href="#on" x="{16 + 16 * (i % 64)}" y="{16 + 16 * (i // 64)}"/>'
            )
    (HERE / "visor.svg").write_text("\n".join([*svg, "</svg>", ""]))


def run(motor, mode, save, read):
    meta = json.loads((HERE / "pines.json").read_text())["laboratorio"]
    t = Bench(motor, HERE, mode, "laboratorio")
    if save or read:
        assert mode == "normal"
        x, y, z = meta["origen_mundial"]
        t.command = (
            [motor, read, "lectura"]
            if read
            else [motor, t.command[1], "precarga", save]
        ) + list(map(str, (x % 512, y, z % 512)))
    words = drawing()
    masks = [sum(1 << i for i in group) for group in EYES]
    base = words[ADDR]
    assert not base & (masks[0] | masks[1])

    def check(a, phase):
        t.sample(
            t.probes["PIX"], phase, sum(v << (i * 32) for i, v in enumerate(words))
        )
        t.sample(t.probes["CLK"], phase, 0)
        for d in (t.pins, t.probes):
            t.sample(d["Q"], (a, phase), words[a])

    def button():
        x, y, z = t.pins["CLK"][0]
        t.lines.append(f"press {x} {y} {z} 1")
        t.tick(320)

    t.tick(400)
    if not read:
        t.drive("WE", 1)
        t.drive("BE", 15)
        for a, v in enumerate(words):
            t.drive("AW", a)
            t.drive("WD", v)
            t.tick(WAIT)
            button()
            t.sample(t.probes["Q"], a, v)
        t.drive("AW", ADDR)
        t.drive("WD", base)
        t.drive("BE", 6)
        t.tick(WAIT)
    else:
        for key, val in {"WE": 1, "BE": 6, "AW": ADDR, "WD": base, "OJOS": 3}.items():
            for i in range(len(t.pins[key])):
                t.state[key, i] = val >> i & 1
            t.sample(t.pins[key], key, val)
        words[ADDR] = base | masks[0] | masks[1]
        t.sample(t.probes["PIX"], "visor", None)
    check(ADDR, "inicial")
    for value in [1, 2, 0, 3]:
        t.drive("OJOS", value)
        t.tick(WAIT)
        check(ADDR, "palancas")
        button()
        words[ADDR] = base | sum(m for i, m in enumerate(masks) if value >> i & 1)
        check(ADDR, "botón")
    for a in [*range(64), ADDR]:
        t.drive("AW", a)
        t.tick(WAIT)
        check(a, "lectura")
    traces = t.run()
    if read:
        preview(traces["visor"][0])
    print(
        mode,
        save or read or "esquema",
        "64 palabras, 2.048 luces y cuatro combinaciones correctas",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor")
    p.add_argument("modo", choices=["normal", "redpiler"])
    g = p.add_mutually_exclusive_group()
    g.add_argument("--guardar", type=Path)
    g.add_argument("--leer", type=Path)
    a = p.parse_args()
    run(a.motor, a.modo, a.guardar, a.leer)
