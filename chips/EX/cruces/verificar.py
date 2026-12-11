"""Comprueba independencia por bit en MCHPRS normal y en Redpiler."""

import argparse
import json
import random
import subprocess
from pathlib import Path


def verificar(engine, folder, width, mode):
    name = f"cruce{width}_ensayo"
    pins = json.loads((folder / "pines.json").read_text())[name]["pines"]
    if width <= 4:
        # El código Gray prueba cada combinación cambiando una sola entrada.
        states = [i ^ (i >> 1) for i in range(1 << (2 * width))]
    else:
        rng = random.Random(3232)
        states = [1 << i for i in range(64)] + [rng.getrandbits(64) for _ in range(128)]
    mask = (1 << (2 * width)) - 1
    states.extend([mask, 0, mask, mask >> width, mask ^ (mask >> width), 0])
    if width == 1:
        states.extend(v for a in range(4) for b in range(4) for v in (a, b))
    cmds = []
    inputs = pins["X_IN"] + pins["Z_IN"]
    outputs = pins["X_OUT"] + pins["Z_OUT"]
    # Sondas en el último repetidor de cada vía. Excluyen el retardo de apagado de las lámparas.
    last = 3 + 2 * (width - 1)
    gates = [(last, 2, z) for x, y, z in pins["X_OUT"]] + [
        (x, 1, last - 1) for x, y, z in pins["Z_OUT"]
    ]
    values = []

    def sample(points, want):
        for p in points:
            cmds.append("read %d %d %d 0" % tuple(p))
        values.append(want)

    old = 0
    for state in states:
        for i, p in enumerate(inputs):
            if (old ^ state) >> i & 1:
                cmds.append("set %d %d %d %d" % (*p, state >> i & 1))
        if old != state:
            cmds.append(f"tick {width - 1}")
            sample(gates, old)
            cmds.append("tick 1")
            sample(gates, state)
        cmds.append("tick 5")
        sample(outputs, state)
        old = state
    result = subprocess.run(
        [engine, folder / (name + ".schem"), mode],
        input="\n".join(cmds),
        capture_output=True,
        text=True,
        check=True,
    )
    bits = list(map(int, result.stdout.split()))
    assert len(bits) == len(values) * len(inputs)
    for i, v in enumerate(values):
        group = bits[i * len(inputs) : (i + 1) * len(inputs)]
        got = sum(bit << j for j, bit in enumerate(group))
        assert got == v, (width, mode, i, hex(v), hex(got))
    print(f"{mode}: {width} × {width}, {len(states)} estímulos, {width} ticks por vía")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor", type=Path)
    p.add_argument(
        "carpeta", type=Path, nargs="?", default=Path(__file__).resolve().parent
    )
    args = p.parse_args()
    for mode in ("normal", "redpiler"):
        for width in (1, 4, 32):
            verificar(args.motor, args.carpeta, width, mode)
