"""Prueba exhaustiva de la celda de 2 × 2 lámparas en una matriz de 3 × 3."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from generar import HERE, LEVER, Panel  # isort: split

from ADD.verificar import Bench
from frente import lamps, pixel


def test(motor, mode):
    m = Panel()
    controls = []
    points = []
    for row in range(3):
        for col in range(3):
            x, y = 4 - 2 * col, 5 - 2 * row
            pixel(m, x, y)
            m.on(x, y, 10, LEVER)
            controls.append((x, y, 10))
            points.append((x, y, 0))
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        print(m.save(folder / "ensayo.schem"), len(m.blocks))
        meta = {
            "ancho": 9,
            "ensayo": {"pines": {"D": controls}, "sondas": {"PIX": points}},
        }
        (folder / "pines.json").write_text(json.dumps(meta))
        t = Bench(motor, folder, mode)
        face = lamps(points)
        for value in range(512):
            t.drive("D", value)
            t.tick(16)
            t.sample(
                face, value, sum(15 << (4 * i) for i in range(9) if value >> i & 1)
            )
        for goal in (0, 511):
            t.drive("D", goal)
            for _ in range(16):
                t.tick(1)
                t.sample(face, goal, None)
        for goal, values in t.run().items():
            expected = (1 << 36) - 1 if goal else 0
            assert values[-1] == expected
            assert set(values) == {0, (1 << 36) - 1}
            print(
                mode, goal, "todos los grupos en", values.index(expected) + 1, "ticks"
            )
    m.save(HERE / "matriz.schem")
    print(mode, "512 combinaciones correctas")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor")
    p.add_argument("modo", choices=["normal", "redpiler"])
    a = p.parse_args()
    test(a.motor, a.modo)
