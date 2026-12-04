"""Pruebas sobre bloques reales del Sponge mediante el motor MCHPRS de ROM256."""

import argparse
import json
import random
import subprocess
from pathlib import Path


class Bench:
    def __init__(self, engine, folder, mode):
        self.command = [str(engine.resolve()), str(folder / "cascada.schem"), mode]
        info = json.loads((folder / "pines.json").read_text())
        self.pins = info["montaje"]["pines"]
        self.width = info["ancho"]
        self.mask = (1 << self.width) - 1
        self.lines = []
        self.samples = []

    def drive(self, name, value):
        ports = self.pins[name] if name == "D" else [self.pins[name]]
        for i, (x, y, z) in enumerate(ports):
            self.lines.append(f"set {x} {y} {z} {value >> i & 1}")

    def tick(self, ticks):
        if ticks:
            self.lines.append(f"tick {ticks}")

    def read(self, name, label, expect=None):
        for x, y, z in self.pins[name]:
            self.lines.append(f"read {x} {y} {z} 0")
        self.samples.append((label, expect))

    def check(self, a, b, label):
        self.read("pinQA", label + " A", a & self.mask)
        self.read("pinQB", label + " B", b & self.mask)

    def run(self):
        result = subprocess.run(
            self.command, input="\n".join(self.lines), capture_output=True, text=True
        )
        if result.returncode:
            raise RuntimeError(result.stderr)
        bits = iter(map(int, result.stdout.split()))
        trace = []
        for label, expected in self.samples:
            value = sum(next(bits) << i for i in range(self.width))
            if expected is None:
                trace.append(value)
            elif value != expected:
                raise AssertionError(f"{label}: {value:08X} != {expected:08X}")
        assert next(bits, None) is None
        return trace


def acceptance(t):
    rnd = random.Random(3202)
    a = b = 0

    def rise():
        t.drive("CLK", 1)
        t.tick(16)

    def fall():
        t.drive("CLK", 0)
        t.tick(16)

    for d in [0xAAAAAAAA, 0x55555555]:
        t.drive("D", d)
        t.tick(16)
        t.check(0, 0, "CLK detenido")
    for i, d in enumerate(
        [0xAAAAAAAA, 0x55555555]
        + [1 << k for k in range(t.width)]
        + [rnd.getrandbits(t.width) for _ in range(48)]
    ):
        ea, eb = (1, 1) if i < 2 + t.width else (rnd.randrange(2), rnd.randrange(2))
        t.drive("ENA", ea)
        t.drive("ENB", eb)
        t.drive("D", d)
        t.tick(16)
        t.check(a, b, "antes del flanco")
        rise()
        a, b = (d if ea else a), (a if eb else b)
        t.check(a, b, f"captura {i}")
        t.drive("ENA", 1 - ea)
        t.drive("ENB", 1 - eb)
        t.drive("D", ~d)
        t.tick(16)
        t.check(a, b, "cambio de EN y D con CLK alto")
        fall()
        t.check(a, b, "flanco descendente")
    for ctrl in ("ENA", "ENB"):
        t.drive(ctrl, 0)
    t.tick(16)
    for i in range(100):
        t.drive("D", rnd.getrandbits(t.width))
        rise()
        t.check(a, b, f"retención alta {i}")
        fall()
        t.check(a, b, f"retención baja {i}")
    t.run()


def timing(t):
    for ctrl in ("ENA", "ENB"):
        t.drive(ctrl, 1)
    t.drive("D", t.mask)
    t.tick(20)
    window = 20
    for d in (t.mask, 0, 0):
        t.drive("D", d)
        t.tick(16)
        t.drive("CLK", 1)
        for _ in range(window):
            t.tick(1)
            for sig in ("pinQA", "pinQB", "QA", "QB"):
                t.read(sig, "tiempo")
        t.drive("CLK", 0)
        t.tick(16)
    trace = t.run()
    metrics = {}
    for name, cycle, sig, level in [
        ("A_subida", 0, 0, 1),
        ("A_bajada", 1, 0, 0),
        ("B_subida", 1, 1, 1),
        ("B_bajada", 2, 1, 0),
        ("lampara_subida", 1, 3, 1),
        ("lampara_bajada", 2, 3, 0),
    ]:
        series = trace[4 * window * cycle + sig : 4 * window * (cycle + 1) : 4]
        assert series[-1] == level * t.mask
        times = [
            1
            + max(
                (i + 1 for i, q in enumerate(series) if (q >> bit) & 1 != level),
                default=0,
            )
            for bit in range(t.width)
        ]
        metrics[name] = dict(
            primero=min(times), ultimo=max(times), bit0=times[0], bit_final=times[-1]
        )
    return metrics


def frequency(t, high, low):
    t.drive("ENA", 1)
    t.drive("ENB", 1)
    t.drive("D", t.mask)
    t.tick(24)
    last = 0
    for i in range(32):
        data = t.mask if i % 2 == 0 else 0
        t.drive("CLK", 1)
        t.tick(high)
        t.drive("CLK", 0)
        t.drive("D", ~data)
        t.tick(low)
        t.check(data, last, "tren alternante")
        last = data
    t.run()


def mixed_train(t, half):
    rng = random.Random(0x32)
    a = b = 0
    # D y ambas habilitaciones se preparan en cada fase baja.
    for i in range(128):
        d = rng.getrandbits(t.width)
        ea, eb = rng.randrange(2), rng.randrange(2)
        t.drive("D", d)
        t.drive("ENA", ea)
        t.drive("ENB", eb)
        t.tick(half)
        t.check(a, b, f"tren mixto {i}")
        t.drive("CLK", 1)
        a, b = (d if ea else a), (a if eb else b)
        t.tick(half)
        t.drive("CLK", 0)
    t.tick(half)
    t.check(a, b, "última captura")
    t.run()


def aperture(t, setup, hold, signal):
    # Ambas transiciones del dato y los dos sentidos de habilitación.
    old = 0
    for i in range(8):
        d = t.mask if i % 2 == 0 else 0
        enabled = i % 4 in (0, 1)
        t.drive("D", ~d if signal == "D" else d)
        t.drive("ENA", not enabled if signal == "EN" else 1)
        t.tick(24)
        t.drive("D", d)
        t.drive("ENA", enabled if signal == "EN" else 1)
        t.tick(setup)
        t.drive("CLK", 1)
        t.tick(hold)
        if signal == "D":
            t.drive("D", ~d)
        else:
            t.drive("ENA", not enabled)
        t.tick(24)
        if signal == "D" or enabled:
            old = d
        t.check(old, 0, "ventana " + signal)
        t.drive("CLK", 0)
        t.tick(24)
    t.run()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("motor", type=Path)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    args = p.parse_args()

    def bench():
        return Bench(args.motor, args.carpeta, args.modo)

    acceptance(bench())
    result = {"aceptacion": "OK", "tiempo": timing(bench())}
    for signal in ("D", "EN"):
        for name, s, h in [("setup", None, 16), ("hold", 16, None)]:
            passed = []
            for value in range(0, 9):
                try:
                    aperture(
                        bench(),
                        value if s is None else s,
                        value if h is None else h,
                        signal,
                    )
                except AssertionError:
                    continue
                passed.append(value)
            result[signal + "_" + name] = passed
    for signal in ("D", "EN"):
        aperture(bench(), 3, 2, signal)
    result["ventana_conjunta_3_2"] = "OK"
    result["semiperiodos_OK"] = []
    for step in range(2, 13):
        try:
            frequency(bench(), step, step)
        except AssertionError:
            continue
        result["semiperiodos_OK"].append(step)
    candidate = result["semiperiodos_OK"][0]
    mixed_train(bench(), candidate)
    result["tren_mixto_128_periodo"] = candidate * 2
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
