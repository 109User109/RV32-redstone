"""Comprueba el paso vertical de TILE y la retención en dos parejas contiguas."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from verificar import HERE, Bench  # isort: split

sys.path.insert(0, str(HERE.parent / "EX"))
from EX.generar import macro
from ROM256.sponge import Mundo


def stack(folder, destination):
    info = json.loads((folder / "pines.json").read_text())
    layout = info["integracion"]
    cells, _ = macro(str(folder.resolve()), "integracion")
    m = Mundo()
    pins, probes = {}, {}
    for j in range(2):

        def move(p, j=j):
            x, y, z = p
            return x, y + 32 * j, z

        for pos, block in cells.items():
            pt = move(pos)
            assert pt not in m.blocks
            m.put(*pt, block)
        for source, target in ((layout["pines"], pins), (layout["sondas"], probes)):
            for key, bus in source.items():
                target[key + str(j)] = list(map(move, bus))
    box = m.save(destination / "pila.schem")
    (destination / "pines.json").write_text(
        json.dumps({"ancho": 32, "pila": {"pines": pins, "sondas": probes}})
    )
    return box


def run(motor, mode, folder):
    with TemporaryDirectory() as tmp:
        box = stack(folder, Path(tmp))
        t = Bench(motor, Path(tmp), mode, "pila")
        state = [[0] * 8 for _ in range(2)]
        t.tick(256)
        for i in range(32):
            row = (i * 5) & 7
            for j in (0, 1):
                value = ((0x3179A041 * (i + 1)) ^ (0xFFFFFFFF * j)) & 0xFFFFFFFF
                be = (15, 5, 10, 15)[i // 8]
                mask = sum(255 << (8 * b) for b in range(4) if be >> b & 1)
                state[j][row] = (state[j][row] & ~mask) | (value & mask)
                for key, val in (("ROW", row), ("WD", value), ("BE", be), ("WE", 1)):
                    t.drive(key + str(j), val)
            t.tick(24)
            for j in (0, 1):
                t.drive("CLK" + str(j), 1)
            t.tick(24)
            for j in (0, 1):
                for key, val in (("WD", 0), ("WE", 0), ("ROW", row ^ 7), ("BE", 0)):
                    t.drive(key + str(j), val)
            t.tick(24)
            for j in (0, 1):
                t.drive("CLK" + str(j), 0)
                t.drive("ROW" + str(j), row)
            t.tick(128)
            for j in (0, 1):
                t.sample(
                    t.probes["PIX" + str(j)],
                    (i, j, "pantalla"),
                    sum(v << (32 * k) for k, v in enumerate(state[j])),
                )
                t.sample(t.pins["Q" + str(j)], (i, j, "Q"), state[j][row])
        t.run()
    return {
        "caja": box,
        "pares": 2,
        "flancos_por_pareja": 32,
        "estabilidad_antes_y_despues": 24,
    }


if __name__ == "__main__":
    folder = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE
    report = run(sys.argv[1], sys.argv[2], folder)
    (folder / f"pila_{sys.argv[2]}.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(report)
