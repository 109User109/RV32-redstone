"""Aplica operandos a las palancas y lee la palabra en MCHPRS y Redpiler."""

import argparse
import json
import random
import subprocess
from pathlib import Path


class Bench:
    def __init__(self, engine, folder, mode, kind="ensayo"):
        meta = json.loads((folder / "pines.json").read_text())
        self.width = meta["ancho"]
        self.mask = (1 << self.width) - 1
        self.command = [engine, folder / (kind + ".schem"), mode]
        self.pins = meta[kind]["pines"]
        self.probes = meta[kind]["sondas"]
        self.lines = []
        self.samples = []
        self.state = {}

    def inputs(self, a, b, sub):
        for key, value in (("A", a), ("B", b), ("SUB", sub)):
            self.drive(key, value)

    def drive(self, key, value):
        for i, (x, y, z) in enumerate(self.pins[key]):
            v = value >> i & 1
            if self.state.get((key, i), 0) != v:
                self.lines.append(f"set {x} {y} {z} {v}")
                self.state[key, i] = v

    def sample(self, points, label, target):
        self.samples.append((label, target, len(points)))
        for x, y, z in points:
            self.lines.append(f"read {x} {y} {z} 0")

    def tick(self, n=160):
        self.lines.append(f"tick {n}")

    def run(self):
        r = subprocess.run(
            self.command,
            input="\n".join(self.lines),
            text=True,
            capture_output=True,
            check=True,
        )
        bits = iter(map(int, r.stdout.split()))
        traces = {}
        for label, target, width in self.samples:
            word = sum(next(bits) << i for i in range(width))
            if target is None:
                traces.setdefault(label, []).append(word)
            elif word != target:
                raise AssertionError(
                    f"{label}: esperado {target:08X}, obtenido {word:08X}"
                )
        assert next(bits, None) is None
        return traces


def functional(t):
    mask = t.mask

    def check(a, b, s):
        t.inputs(a, b, s)
        t.tick()
        t.sample(
            t.pins["Y"], f"A={a:08X} B={b:08X} SUB={s}", (a - b if s else a + b) & mask
        )

    if t.width == 4:
        for a in range(16):
            for b in range(16):
                for s in (0, 1):
                    check(a, b, s)
    else:
        for i in range(t.width):
            for a, b in (
                (1 << i, 1 << i),
                ((1 << i) - 1, 1),
                (1 << i, 1),
                (0, 1 << i),
                (mask, 1 << i),
            ):
                for s in (0, 1):
                    check(a, b, s)
        rng = random.Random(6032)
        for _ in range(512):
            a, b = rng.getrandbits(t.width), rng.getrandbits(t.width)
            for s in (0, 1):
                check(a, b, s)
    t.run()
    return len(t.samples)


def timing(t):
    mask = t.mask
    targets = {}
    cases = [
        ("acarreo", (mask, 0, 0), (mask, 1, 0)),
        ("signo", (mask >> 1, 0, 0), (mask >> 1, 1, 0)),
        ("préstamo", (0, 0, 1), (0, 1, 1)),
        ("control SUB", (0, 0, 0), (0, 0, 1)),
        ("cambio de operación", (mask >> 1, 1, 0), (mask >> 1, 1, 1)),
    ]
    for case, lo, hi in cases:
        t.inputs(*lo)
        t.tick()
        for label, operands in (("ida", hi), ("vuelta", lo)):
            a, b, s = operands
            key = case + " " + label
            targets[key] = (a - b if s else a + b) & mask
            t.inputs(*operands)
            for _ in range(140):
                t.tick(1)
                t.sample(t.probes, key, None)
    traces = t.run()
    out = {}
    for key, values in traces.items():
        final = targets[key]
        assert values[-1] == final, (key, hex(values[-1]), hex(final))

        out[key] = {}
        for label, bitmask in (("Y", mask), ("MSB", 1 << (t.width - 1))):
            out[key][label] = max(
                (i + 2 for i, v in enumerate(values) if (v ^ final) & bitmask),
                default=0,
            )
    return out


def paired(t):
    rng = random.Random(602)
    sign = 0
    for cycle in range(128):
        if cycle < 4:
            a, b, c = t.mask, 1, 1
        else:
            a, b, c = (rng.getrandbits(t.width) for _ in range(3))
        sub1, sub2 = cycle & 1, (cycle >> 1) & 1
        first = (a - b if sub1 else a + b) & t.mask
        answer = (first - c if sub2 else first + c) & t.mask
        en = cycle % 5 != 0
        for key, value in (
            ("A1", a),
            ("B1", b),
            ("B2", c),
            ("SUB1", sub1),
            ("SUB2", sub2),
            ("EN", en),
        ):
            t.drive(key, value)
        t.tick(320)
        t.sample(t.pins["Y"], f"pareja {cycle}", answer)
        t.sample(t.pins["SIGNO"], "retenido antes del flanco", sign)
        t.drive("CLK", 1)
        t.tick(48)
        if en:
            sign = answer >> (t.width - 1)
        t.sample(t.pins["SIGNO"], "captura habilitada", sign)
        t.drive("CLK", 0)
        t.tick(48)
    t.run()
    return len(t.samples)


def pair_timing(t):
    targets = {}
    for a in (t.mask, t.mask - 1):
        t.drive("A1", a)
        t.drive("B1", 0)
        t.drive("B2", 1)
        t.tick(320)
        for b in (1, 0):
            key = f"A1={a:08X}, B1={b}"
            targets[key] = (a + b + 1) & t.mask
            t.drive("B1", b)
            for _ in range(200):
                t.tick(1)
                t.sample(t.probes, key, None)
    out = {}
    for key, words in t.run().items():
        target = targets[key]
        assert words[-1] == target
        out[key] = max((i + 2 for i, w in enumerate(words) if w != target), default=0)
    return out


def sweep(t):
    # Cambiar un solo bit de B en cualquier posición y observar todo el bus durante el transitorio.
    targets = {}
    for i in range(t.width):
        for mode, a in ((0, t.mask), (1, 0)):
            t.inputs(a, 0, mode)
            t.tick()
            for label, b in (("ida", 1 << i), ("vuelta", 0)):
                name = f"{mode}/{i}/{label}"
                t.inputs(a, b, mode)
                targets[name] = (a - b if mode else a + b) & t.mask
                for _ in range(112):
                    t.tick(1)
                    t.sample(t.probes, name, None)
    trace = t.run()
    maxima = {"subida": (0, ""), "bajada": (0, "")}
    for name, words in trace.items():
        target = targets[name]
        assert words[-1] == target
        for key, mask in (("subida", target), ("bajada", t.mask ^ target)):
            tick = max(
                (i + 2 for i, w in enumerate(words) if (w ^ target) & mask), default=0
            )
            maxima[key] = max(maxima[key], (tick, name))
    return maxima


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("motor", type=Path)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    p.add_argument(
        "--prueba",
        choices=("funcional", "tiempos", "pareja", "barrido", "tiempos-pareja"),
        default="funcional",
    )
    args = p.parse_args()
    t = Bench(
        args.motor,
        args.carpeta,
        args.modo,
        "pareja" if args.prueba in ("pareja", "tiempos-pareja") else "ensayo",
    )
    tests = {
        "funcional": functional,
        "tiempos": timing,
        "pareja": paired,
        "barrido": sweep,
        "tiempos-pareja": pair_timing,
    }
    print(json.dumps(tests[args.prueba](t), ensure_ascii=False))
