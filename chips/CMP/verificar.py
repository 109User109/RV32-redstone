"""Comprueba los tres resultados leyendo los bloques físicos de cada Schematic."""

import argparse
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ADD.verificar import Bench as Motor

sys.path.insert(0, str(HERE.parents[1] / "referencia"))
from red import Red, number

from chips import cmp32

MASK = (1 << 32) - 1
OUT = ("EQ", "LT", "LTU")


def expected(a, b):
    return (
        int(a == b)
        | (int((a ^ 0x80000000) < (b ^ 0x80000000)) << 1)
        | (int(a < b) << 2)
    )


class Bench(Motor):
    def __init__(self, engine, folder, mode, kind):
        info = json.loads((folder / "pines.json").read_text())[kind]
        self.command = [engine, folder / (kind + ".schem"), mode]
        self.pins = info["pines"]
        self.probes = [info["sondas"][k][0] for k in OUT]
        self.lamps = [self.pins[k][0] for k in OUT]
        self.lines = []
        self.samples = []
        self.state = {}

    def operands(self, a, b):
        self.drive("A", a)
        self.drive("B", b)


def vectors():
    yield from [
        (0, 0),
        (MASK, 1),
        (0x80000000, 0x7FFFFFFF),
        (0x7FFFFFFF, 0x80000000),
        (1, MASK),
        (MASK, MASK),
    ]
    rng = random.Random(732)
    for i in range(32):
        for j in range(i + 1):
            # El bit más alto decide, aunque uno más bajo dé la respuesta contraria.
            a, b = (1 << i), (1 << j) if i != j else 0
            yield a, b
            yield b, a
    for i in range(32):
        for _ in range(8):
            a = rng.getrandbits(32)
            yield a, a
            yield a, a ^ (1 << i)
    for shift in range(0, 32, 4):
        high = 0xA5A5A5A5 & ~((1 << (shift + 4)) - 1)
        low = (1 << shift) - 1
        for nibble_a in range(16):
            for nibble_b in range(16):
                yield high | (nibble_a << shift) | low, high | (nibble_b << shift)
    for _ in range(1024):
        yield rng.getrandbits(32), rng.getrandbits(32)


def functional(t):
    model = Red()
    outputs = cmp32(model, model.input("A", 32), model.input("B", 32))
    for a, b in vectors():
        reference = number(model.evaluate({}, A=a, B=b), outputs)
        assert reference == expected(a, b)
        t.operands(a, b)
        t.tick(90)
        t.sample(t.lamps, f"{a:08X} frente a {b:08X}", reference)
    t.run()
    return len(t.samples)


def timing(t):
    targets = {}
    for i in range(32):
        for a, b, label in ((0, 1 << i, "B"), (1 << i, 0, "A")):
            t.operands(0, 0)
            t.tick(90)
            for edge, pair in (("ida", (a, b)), ("vuelta", (0, 0))):
                key = f"{i}/{label}/{edge}"
                targets[key] = expected(*pair)
                t.operands(*pair)
                for _ in range(80):
                    t.tick(1)
                    t.sample(t.probes, key, None)
    traces = t.run()
    summary = {}
    for label, words in traces.items():
        target = targets[label]
        assert words[-1] == target, (label, words[-1], target)
        for j, name in enumerate(OUT):
            n = max(
                (k + 2 for k, v in enumerate(words) if (v ^ target) & (1 << j)),
                default=0,
            )
            if n:
                edge = "subida" if target & (1 << j) else "bajada"
                for scope in ["bit0", "total"] if label.startswith("0/") else ["total"]:
                    key = f"{scope} {name} {edge}"
                    summary[key] = max(summary.get(key, 0), n)
    return summary


def registers(t):
    rng = random.Random(7032)
    bank = [0] * 32

    def check(a, b):
        word = expected(a, b)
        lamps = t.lamps + [t.pins[k][0] for k in ("NE", "GE", "GEU")]
        t.sample(lamps, f"RF {a:08X}/{b:08X}", word | ((word ^ 7) << 3))

    for i in range(32):
        data = {1: MASK, 2: 1, 3: 0x80000000, 4: 0x7FFFFFFF}.get(i, rng.getrandbits(32))
        for pin, val in (("RD", i), ("WD", data), ("WE", 1), ("RS1", i), ("RS2", 0)):
            t.drive(pin, val)
        t.tick(120)
        check(bank[i], 0)
        t.drive("CLK", 1)
        t.tick(120)
        if i:
            bank[i] = data
        check(bank[i], 0)
        t.drive("CLK", 0)
        t.tick(60)
    t.drive("WE", 0)
    for i in range(32):
        t.drive("RS1", i)
        for j in range(32):
            t.drive("RS2", j)
            t.tick(110)
            check(bank[i], bank[j])
    t.run()
    return len(t.samples)


def link_timing(t):
    for name, value in (("RD", 1), ("WD", 1), ("WE", 1)):
        t.drive(name, value)
    t.tick(90)
    t.drive("CLK", 1)
    t.tick(90)
    t.drive("CLK", 0)
    t.tick(90)
    cases = [("RS2 sube", 1, 6), ("RS2 baja", 0, 1)]
    for label, b, target in cases:
        t.drive("RS2", b)
        for _ in range(110):
            t.tick(1)
            t.sample(t.probes, label, None)
    traces = t.run()
    results = {}
    for label, _, target in cases:
        words = traces[label]
        assert words[-1] == target
        results[label] = max(
            (i + 2 for i, v in enumerate(words) if v != target), default=0
        )
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("motor", type=Path)
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    ap.add_argument(
        "--prueba",
        choices=("funcional", "tiempos", "registros", "tiempos-rf"),
        default="funcional",
    )
    a = ap.parse_args()
    t = Bench(
        a.motor,
        a.carpeta,
        a.modo,
        "integracion" if a.prueba in ("registros", "tiempos-rf") else "ensayo",
    )
    tests = {
        "funcional": functional,
        "tiempos": timing,
        "registros": registers,
        "tiempos-rf": link_timing,
    }
    print(json.dumps(tests[a.prueba](t), ensure_ascii=False))
