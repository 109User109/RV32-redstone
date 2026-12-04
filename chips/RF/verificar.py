"""Comprueba el circuito pegado, con estímulos en las entradas y cargas en ambos buses."""

import argparse
import json
import random
import subprocess
from pathlib import Path


class Bench:
    def __init__(self, folder, engine, mode):
        meta = json.loads((folder / "pines.json").read_text())
        test = meta["ensayo"]
        self.pins = test["pines"]
        self.outputs = test["sondas"]
        self.lock = test["bloqueo_extremo"]
        self.inhibit_we = test["inhibicion_we_extrema"]
        self.n = meta["registros"]
        self.command = [engine, folder / "ensayo.schem", mode]
        self.lines = []
        self.reads = []
        self.state = [0] * self.n

    def drive(self, name, value):
        for bit, (x, y, z) in enumerate(self.pins[name]):
            self.lines.append(f"set {x} {y} {z} {value >> bit & 1}")

    def tick(self, ticks=80):
        self.lines.append(f"tick {ticks}")

    def sample(self, points, label, expected=None):
        self.reads.append((label, expected, len(points)))
        for x, y, z in points:
            self.lines.append(f"read {x} {y} {z} 0")

    def check(self, a, b, label):
        for name, address in (("A", a), ("B", b)):
            self.sample(
                self.pins[name], f"{label} {name} x{address}", self.state[address]
            )

    def select(self, a, b):
        self.drive("RS1", a)
        self.drive("RS2", b)

    def write(self, rd, value, a, b, enabled=True):
        self.select(a, b)
        for pin, v in (("RD", rd), ("WD", value), ("WE", enabled)):
            self.drive(pin, v)
        self.tick()
        self.check(a, b, "antes del flanco")
        self.drive("CLK", 1)
        for port, addr in (("A", a), ("B", b)):
            self.sample(
                self.outputs[port], f"pin {port} en el flanco x{addr}", self.state[addr]
            )
        self.tick()
        if rd and enabled:
            self.state[rd] = value
        self.check(a, b, "después del flanco")
        self.drive("CLK", 0)
        self.tick()

    def run(self):
        result = subprocess.run(
            self.command,
            input="\n".join(self.lines),
            text=True,
            capture_output=True,
            check=True,
        )
        bits = iter(map(int, result.stdout.split()))
        traces, count = {}, 0
        for label, expected, width in self.reads:
            value = sum(next(bits) << i for i in range(width))
            if expected is None:
                traces.setdefault(label, []).append(value)
            else:
                if expected != value:
                    raise AssertionError(
                        f"{label}: esperado {expected:08X}, salió {value:08X}"
                    )
                count += 1
        assert next(bits, None) is None
        return count, traces


def functional(b):
    rng = random.Random(505)
    for rd in range(b.n):
        b.write(rd, rng.getrandbits(32), rd, rd)
    for a in range(b.n):
        for other in range(b.n):
            b.select(a, other)
            b.tick()
            b.check(a, other, "dos lecturas")
    for rd in reversed(range(b.n)):
        b.write(rd, rng.getrandbits(32), rd, (rd + 1) % b.n)
        b.write(rd, rng.getrandbits(32), (rd + 1) % b.n, rd)
        b.write(rd, ~b.state[rd] & 0xFFFFFFFF, rd, rd, False)
    b.drive("CLK", 1)
    b.tick()
    for rd in range(b.n):
        b.select(rd, rd)
        b.drive("RD", rd)
        b.drive("WD", b.state[rd] ^ 0xFFFFFFFF)
        b.drive("WE", 1)
        b.tick()
        b.check(rd, rd, "reloj sostenido")
    return b.run()[0]


def margin(b, setup, hold):
    rng = random.Random(5005)
    for cycle in range(4 * b.n):
        rd = (cycle * 19) % b.n
        data = rng.getrandbits(32)
        we = cycle < b.n or cycle % 5 != 0
        b.select(rd, rd)
        for key, value in (("RD", rd), ("WE", we), ("WD", data)):
            b.drive(key, value)
        b.tick(setup)
        for port in ("A", "B"):
            b.sample(b.outputs[port], "valor anterior en " + port, b.state[rd])
        b.drive("CLK", 1)
        b.tick(hold)
        b.drive("RD", rd ^ (b.n - 1))
        b.drive("WD", data ^ 0xFFFFFFFF)
        b.drive("WE", not we)
        b.tick(8)
        b.drive("CLK", 0)
        b.tick(8)
        if rd and we:
            b.state[rd] = data
        if cycle % b.n == b.n - 1:
            for a in range(b.n):
                other = b.n - 1 - a
                b.select(a, other)
                b.tick()
                b.check(a, other, "lectura con margen")
    return b.run()[0]


def times(b):
    last = b.n - 1
    ones = 0xFFFFFFFF
    b.write(last, ones, last, last)
    expected = {}

    def trace(label, targets, lock=False):
        for n in range(70):
            b.tick(1)
            for port, wanted in targets.items():
                key = label + " " + port
                expected[key] = wanted
                b.sample(b.outputs[port], key)
            if lock:
                b.sample([b.lock], "bloqueo " + label)

    b.select(0, 0)
    trace("lectura bajada", {"A": 0, "B": 0})
    b.select(last, last)
    trace("lectura subida", {"A": ones, "B": ones})
    for value, edge in [(0, "bajada"), (ones, "subida")]:
        b.drive("WD", value)
        b.tick()
        b.drive("CLK", 1)
        trace("escritura " + edge, {"A": value, "B": value}, lock=True)
        b.drive("CLK", 0)
        b.tick()
    for we in (0, 1):
        b.drive("WE", we)
        label = f"WE={we} hasta inhibición de x{last}"
        expected[label] = 1 - we
        for _ in range(70):
            b.tick(1)
            b.sample([b.inhibit_we], label)
    _, series = b.run()
    report = {}
    for key, values in series.items():
        if key.startswith("bloqueo"):
            open_ticks = [i + 1 for i, value in enumerate(values) if value == 0]
            assert open_ticks and open_ticks == list(
                range(min(open_ticks), max(open_ticks) + 1)
            )
            report[key] = [min(open_ticks), max(open_ticks) + 1]
        else:
            target = expected[key]
            assert values[-1] == target
            report[key] = max(
                (t + 2 for t, value in enumerate(values) if value != target), default=1
            )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("carpeta", type=Path)
    parser.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    parser.add_argument(
        "--prueba", choices=("funcional", "tiempos", "margen"), default="funcional"
    )
    parser.add_argument("--pre", type=int, default=32)
    parser.add_argument("--post", type=int, default=32)
    args = parser.parse_args()
    b = Bench(args.carpeta, args.motor, args.modo)
    if args.prueba == "margen":
        result = margin(b, args.pre, args.post)
    elif args.prueba == "tiempos":
        result = times(b)
    else:
        result = functional(b)
    print(json.dumps(result, ensure_ascii=False))
