"""Carga el dibujo con el botón del visor y prueba cada combinación de ojos."""

import argparse
import json
from pathlib import Path

from verificar import HERE, WAIT, Bench  # isort: split

from laboratorio import EYES
from TILE.pruebas_frente import lamps, preview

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
        t.sample(lamps(t.probes["PIX"]), "visor", None)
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
        preview(HERE, lamps(t.probes["PIX"]), traces["visor"][0])
    print(
        mode,
        save or read or "esquema",
        "64 palabras, 8.192 luces y cuatro combinaciones correctas",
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
