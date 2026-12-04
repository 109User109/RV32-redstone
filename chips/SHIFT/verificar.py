"""Lee los 32 pines o sus lámparas en el Schematic con MCHPRS."""

import argparse
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ADD.verificar import Bench

sys.path.insert(0, str(HERE.parents[1] / "referencia"))
from red import Red, number

from chips import shifter

MASK = 0xFFFFFFFF


def expected(a, n, r, s):
    if not r:
        return (a << n) & MASK
    return ((a - (1 << 32) if s and a >> 31 else a) >> n) & MASK


def drive(t, args):
    for key, val in zip(("A", "N", "RIGHT", "ARITH"), args, strict=True):
        t.drive(key, val)


def cases(quick=False):
    for n in (0, 31, 1, 2, 4, 8, 16, 3, 7, 15):
        for r, s in ((0, 0), (1, 0), (1, 1), (0, 1)):
            yield 0x80000001, n, r, s
    if quick:
        return
    rng = random.Random(8032)
    for n in range(32):
        for a in (
            [0, MASK, 0xAAAAAAAA, 0x55555555, 0x80000000, 0x7FFFFFFF]
            + [1 << i for i in range(32)]
            + [rng.getrandbits(32) for _ in range(6)]
        ):
            for r, s in ((0, 0), (1, 0), (1, 1), (0, 1)):
                yield a, n, r, s


def functional(t, quick):
    g = Red()
    out = shifter(
        g,
        g.input("A", 32),
        g.input("N", 5),
        g.input("RIGHT", 1)[0],
        g.input("ARITH", 1)[0],
    )
    for a, n, r, s in cases(quick):
        target = expected(a, n, r, s)
        assert target == number(g.evaluate({}, A=a, N=n, RIGHT=r, ARITH=s), out)
        drive(t, (a, n, r, s))
        t.tick(145)
        t.sample(t.pins["Y"], f"A={a:08x} N={n} RIGHT={r} ARITH={s}", target)
    t.run()
    return len(t.samples)


def timings(t):
    targets = {}

    def pair(label, lo, hi):
        drive(t, lo)
        t.tick(145)
        for transition, args in (("ida", hi), ("vuelta", lo)):
            key = label + " " + transition
            targets[key] = expected(*args)
            drive(t, args)
            for _ in range(125):
                t.tick(1)
                t.sample(t.probes, key, None)

    for name, r, s in (("SLL", 0, 0), ("SRL", 1, 0), ("SRA", 1, 1)):
        for n in (0, 31):
            pair(f"{name} dato N={n}", (0, n, r, s), (0x80000001, n, r, s))
        pair(name + " distancia", (0x80000001, 0, r, s), (0x80000001, 31, r, s))
    pair("relleno ARITH", (0x80000000, 31, 1, 0), (0x80000000, 31, 1, 1))
    pair("dirección", (0x80000001, 31, 0, 0), (0x80000001, 31, 1, 0))
    result = {}
    for key, trace in t.run().items():
        target = targets[key]
        assert trace[-1] == target, (key, hex(trace[-1]), hex(target))
        result[key] = max(
            (i + 2 for i, v in enumerate(trace) if v != target), default=0
        )
    return result


def captured(t):
    rng = random.Random(8033)
    held = 0
    for i in range(256):
        n = i % 32
        # En cada distancia se prueban ambos valores de RIGHT y ARITH.
        args = (rng.getrandbits(32), n, (i // 32) & 1, (i // 64) & 1)
        enable = i % 7 != 0
        drive(t, args)
        t.drive("EN", enable)
        t.tick(64)
        t.sample(t.probes, f"EXEC {i}", expected(*args))
        t.sample(t.pins["Q"], f"antes del flanco {i}", held)
        t.drive("CLK", 1)
        t.tick(32)
        if enable:
            held = expected(*args)
        t.sample(t.pins["Q"], f"después del flanco {i}", held)
        t.drive("CLK", 0)
        t.tick(24)
    t.run()
    return len(t.samples)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("motor", type=Path)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    p.add_argument(
        "--prueba",
        choices=("funcional", "rápida", "tiempos", "captura"),
        default="funcional",
    )
    a = p.parse_args()
    t = Bench(
        a.motor, a.carpeta, a.modo, "captura" if a.prueba == "captura" else "ensayo"
    )
    if a.prueba == "captura":
        result = captured(t)
    elif a.prueba == "tiempos":
        result = timings(t)
    else:
        result = functional(t, a.prueba == "rápida")
    print(json.dumps(result, ensure_ascii=False))
