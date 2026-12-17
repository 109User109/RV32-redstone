"""Precarga RV32 por la entrada de datos. Pulsa el botón real y relee ambas mitades."""

import argparse
import json
from pathlib import Path

from verificar import HERE, Bench  # isort: split

from TILE.pruebas_frente import lamps, preview

FONT = [
    "####.  #...#  ####.  .###.",
    "#...#  #...#  ....#  #...#",
    "####.  #...#  .###.  ....#",
    "#.#..  #...#  ....#  ..##.",
    "#..#.  .#.#.  ....#  .#...",
    "#...#  ..#..  ####.  #####",
    ".....  .....  .....  .....",
    "############  ############",
]


def image():
    return [sum((ch == "#") << i for i, ch in enumerate(s.center(32))) for s in FONT]


def run(motor, mode, save=None, read=None):
    t = Bench(motor, HERE, mode, "laboratorio")
    meta = json.loads((HERE / "pines.json").read_text())["laboratorio"]
    if save or read:
        if mode != "normal":
            raise ValueError("Usar normal con una parcela")
        offset = list(map(str, meta["origen_mundial"]))
        offset[0] = str(int(offset[0]) % 512)
        t.command = (
            [motor, read, "lectura"]
            if read
            else [motor, t.command[1], "precarga", save]
        ) + offset
    rows = image()
    for word in rows:
        print("".join("██" if word >> i & 1 else "  " for i in range(32)))

    def check(row, phase):
        t.sample(
            t.probes["PIX"], phase, sum(word << (32 * i) for i, word in enumerate(rows))
        )
        for bus in (t.probes, t.pins):
            t.sample(bus["Q"], (row, phase), rows[row])
        t.sample(t.probes["CLK"], phase, 0)

    def button():
        x, y, z = t.pins["CLK"][0]
        t.lines.append(f"press {x} {y} {z} 1")
        t.tick(180)

    t.tick(300)
    if not read:
        t.drive("WE", 1)
        t.drive("BE", 15)
        for row, word in enumerate(rows):
            t.drive("WD", word)
            t.drive("ROW", row)
            t.tick(160)
            button()
            t.sample(t.probes["Q"], row, word)
        t.drive("BE", 6)
        t.tick(128)
    else:
        for k, val in [("WE", 1), ("BE", 6), ("ROW", 7), ("WD", rows[7])]:
            for i in range(len(t.pins[k])):
                t.state[k, i] = (val >> i) & 1
            t.sample(t.pins[k], k, val)
    check(7, "precarga")
    t.sample(lamps(t.probes["PIX"]), "visor", None)
    base = rows[7]
    assert not base & (3 << 15)
    for i in (1, 3, 2, 0):
        next_word = base | (i << 15)
        t.drive("WD", next_word)
        t.tick(100)
        check(7, "palancas")
        button()
        rows[7] = next_word
        check(7, "botón")
    for row in range(8):
        t.drive("ROW", row)
        t.tick(128)
        check(row, "lectura")
    traces = t.run()
    if read:
        preview(HERE, lamps(t.probes["PIX"]), traces["visor"][0])
    print(mode, save or read or "esquema", "1.024 lámparas y 32 retornos correctos")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor")
    parser.add_argument("modo", choices=["normal", "redpiler"])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--guardar", type=Path)
    group.add_argument("--leer", type=Path)
    a = parser.parse_args()
    run(a.motor, a.modo, a.guardar, a.leer)
