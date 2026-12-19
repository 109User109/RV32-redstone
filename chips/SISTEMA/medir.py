"""Comparar el margen de lectura y la respuesta de lámparas de las dos placas."""

import argparse
import json
from pathlib import Path

from verificar import DELAY, HERE, START  # isort: split

from ADD.verificar import Bench
from SISTEMA.programas import MASCARA


def measure(engine, mode, folder):
    period = json.loads((folder / "pines.json").read_text())["periodo"]
    t = Bench(engine, folder, mode, "laboratorio")
    t.tick(1600)
    t.drive("BOTONES", 0xA5)
    t.drive("RUN", 1)
    t.tick(START + DELAY)
    pos = 0

    def trace(n, length, key, points):
        nonlocal pos
        origin = (n - 1) * period
        t.tick(origin - pos)
        for _ in range(length):
            t.tick(1)
            t.sample(points, key, None)
        pos = origin + length

    pt = [t.probes["PIX"][-1]]
    trace(9, 220, "subida", pt)
    trace(15, 220, "bajada", pt)
    for n in (53, 56, 59):
        trace(n, period, n, t.probes["WD"])
    t.tick(400)
    t.sample(t.probes["x5"], "registro", None)
    v = t.run()
    for key in ("subida", "bajada", 53, 56, 59):
        seq = v[key]
        transitions = [i for i in range(1, len(seq)) if seq[i] != seq[i - 1]]
        print(
            key,
            "último cambio",
            transitions[-1] + 1 if transitions else 0,
            "valor al final",
            hex(seq[-1]),
        )
    print(mode, period, "x5", hex(v["registro"][0]), "esperado", hex(MASCARA))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor", type=Path)
    p.add_argument("modo", choices=["normal", "redpiler"])
    p.add_argument("--directorio", type=Path, default=HERE)
    a = p.parse_args()
    measure(a.motor, a.modo, a.directorio)
