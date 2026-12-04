"""Ensayo físico de RAM64 a partir de los esquemas Sponge."""

import argparse
import json
import random
import subprocess
from pathlib import Path

FULL = 0xFFFFFFFF


class Bench:
    def __init__(self, folder, kind, motor, mode):
        self.meta = json.loads((folder / "pines.json").read_text())
        self.p = self.meta[kind]["pines"]
        self.cmd = [motor, folder / (kind + ".schem"), mode]
        self.size = 128 if "BANK" in self.p else 64
        self.lines = []
        self.samples = []
        self.ram = [0] * self.size

    def drive(self, key, value):
        if key == "addr":
            if self.size == 128:
                self.drive("BANK", value >> 6)
            self.drive("A", value)
            return
        pts = self.p[key] if key in ("A", "WD", "BE") else [self.p[key]]
        for j, (x, y, z) in enumerate(pts):
            self.lines.append(f"set {x} {y} {z} {value >> j & 1}")

    def tick(self, n=104):
        self.lines.append(f"tick {n}")

    def read(self, label, expected=None, port="Q"):
        self.samples.append((label, expected))
        for x, y, z in self.p[port]:
            self.lines.append(f"read {x} {y} {z} 0")

    def run(self):
        r = subprocess.run(
            self.cmd,
            input="\n".join(self.lines),
            text=True,
            capture_output=True,
            check=True,
        )
        bits = iter(map(int, r.stdout.split()))
        traces = {}
        checks = 0
        for label, expected in self.samples:
            got = sum(next(bits) << i for i in range(32))
            if expected is None:
                traces.setdefault(label, []).append(got)
            else:
                if got != expected:
                    raise AssertionError(f"{label}: {got:08X} != {expected:08X}")
                checks += 1
        assert next(bits, None) is None
        return checks, traces

    def prepare(self, a, d, mask=15, we=1):
        for name, val in [("addr", a), ("WD", d), ("BE", mask), ("WE", we)]:
            self.drive(name, val)
        self.tick()

    def write(self, a, d, mask=15, we=1):
        self.prepare(a, d, mask, we)
        self.read(f"antes de escribir {a}", self.ram[a])
        self.drive("CLK", 1)
        self.tick()
        if we:
            enabled = sum(255 << (8 * i) for i in range(4) if mask >> i & 1)
            self.ram[a] = (self.ram[a] & ~enabled) | (d & enabled)
        self.read(f"escritura {a}, BE={mask:X}, WE={we}", self.ram[a])
        self.drive("CLK", 0)
        self.tick()

    def inspect(self, a):
        self.drive("addr", a)
        self.tick()
        self.read(f"lectura {a}", self.ram[a])


def acceptance(t):
    rng = random.Random(6404)
    for order in (list(range(t.size)), list(reversed(range(t.size)))):
        for a in order:
            t.write(a, rng.getrandbits(32))
        for a in reversed(order):
            t.inspect(a)
    for base in range(0, t.size, 64):
        for mask in range(16):
            a = base + (mask * 17) % 64
            t.write(a, 0x11223344)
            t.write(a, 0xAABBCCDD, mask)
            t.write(a, FULL ^ t.ram[a], 15, 0)
        t.write(base + 63, 0x11223344)
        t.write(base + 63, 0xAABBCCDD, 4)
        assert t.ram[base + 63] == 0x11BB3344
    # Mantener CLK alto, luego cambiar dirección, datos y habilitaciones.
    t.prepare(0, 0, 0, 0)
    t.drive("CLK", 1)
    t.tick()
    for a in (1, 62, 63, t.size - 1, 0):
        t.prepare(a, t.ram[a] ^ FULL, 15, 1)
        t.read(f"CLK detenido alto, {a}", t.ram[a])
    t.drive("CLK", 0)
    t.tick()
    for a in range(t.size):
        t.inspect(a)
    return t.run()[0]


def timing(t):
    window = 96

    def record(label):
        for _ in range(window):
            t.tick(1)
            t.read(label, port="pinQ")
            t.read(label + " luz")

    # Medir lectura combinacional y escritura en el extremo de cada grupo y en ambos bancos.
    lanes = t.meta["filas"]
    for high in range(lanes - 1, t.size, lanes):
        low = high - 1
        t.write(low, 0)
        t.prepare(high, FULL)
        t.drive("CLK", 1)
        record(f"escritura subida {high}")
        t.drive("CLK", 0)
        t.tick()
        for label, a in [("bajada", low), ("subida", high)]:
            t.drive("addr", a)
            record(f"lectura {label} {high}")
        t.prepare(high, 0)
        t.drive("CLK", 1)
        record(f"escritura bajada {high}")
        t.drive("CLK", 0)
        t.tick()
    for bank in range(t.size // 64):
        offset = bank * 64
        for lo, hi in ((0, 63), (lanes - 1, lanes), (0, lanes - 1)):
            t.write(offset + lo, 0)
            t.write(offset + hi, FULL)
            for edge, a in [("bajada", lo), ("subida", hi)]:
                t.drive("addr", a + offset)
                record(f"lectura {edge} {lo}-{hi}-{bank}")
    if t.size == 128:
        t.write(127, FULL)
        t.write(63, 0)
        for label, a in [("subida", 127), ("bajada", 63)]:
            t.drive("addr", a)
            record(f"banco {label} {a}")
    _, traces = t.run()
    peaks = {}
    for label, series in traces.items():
        kind, edge, addr, *load = label.split()
        target = FULL if edge == "subida" else 0
        assert series[-1] == target, (label, hex(series[-1]))
        times = [
            max(
                (tick + 2 for tick, q in enumerate(series) if (q ^ target) >> bit & 1),
                default=1,
            )
            for bit in range(32)
        ]
        dest = peaks.setdefault(
            " ".join([kind, edge] + load), dict(maximo=0, Q31=0, desfase=0)
        )
        dest["maximo"] = max(dest["maximo"], max(times))
        dest["Q31"] = max(dest["Q31"], times[-1])
        dest["desfase"] = max(dest["desfase"], max(times) - min(times))
    return peaks


def locks(t):
    reports = {}
    for name, probe in t.meta["sondas_locales"].items():
        paired = t.size == 128
        addr = probe["direccion"] + (64 if paired else 0)
        offset = t.meta["pareja"]["instancias"][1]["origen"][0] if paired else 1
        t.prepare(addr, FULL)
        t.drive("CLK", 1)
        for tick in range(1, 81):
            t.tick(1)
            for key in ("bloqueo", "celda"):
                x, y, z = probe[key]
                t.lines.append(f"read {x + offset} {y} {z} 0")
        t.drive("CLK", 0)
        t.tick()
    r = subprocess.run(
        t.cmd, input="\n".join(t.lines), capture_output=True, text=True, check=True
    )
    bits = iter(map(int, r.stdout.split()))
    for name in t.meta["sondas_locales"]:
        window = [(next(bits), next(bits)) for _ in range(80)]
        opened = [i for i, (lock, value) in enumerate(window, 1) if not lock]
        assert opened == list(range(opened[0], opened[-1] + 1))
        reports[name] = dict(
            apertura=opened[0],
            cierre=opened[-1] + 1,
            captura=next(i for i, (_, v) in enumerate(window, 1) if v),
        )
    return reports


def margin(t, setup, hold):
    """Tren de flancos; cambiar todos los controles con CLK todavía alto."""
    rng = random.Random(16404)
    for i in range(t.size * 2):
        a = (i * 53) % t.size
        d = rng.getrandbits(32)
        mask = 15 if i < t.size else rng.randrange(16)
        we = i < t.size or i % 7 != 0
        for key, value in [("addr", a), ("WD", d), ("BE", mask), ("WE", we)]:
            t.drive(key, value)
        t.tick(setup)
        t.drive("CLK", 1)
        t.tick(hold)
        for key, value in [
            ("addr", a ^ (t.size - 1)),
            ("WD", d ^ FULL),
            ("BE", 15 - mask),
            ("WE", not we),
        ]:
            t.drive(key, value)
        t.tick(6)
        t.drive("CLK", 0)
        if we:
            enabled = sum(255 << (8 * j) for j in range(4) if mask >> j & 1)
            t.ram[a] = (t.ram[a] & ~enabled) | (d & enabled)
        if i % t.size == t.size - 1:
            t.tick()
            for check in range(t.size):
                t.inspect(check)
    return t.run()[0]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("motor", type=Path)
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--modo", choices=("redpiler", "normal"), default="redpiler")
    ap.add_argument("--montaje", choices=("pareja", "ensayo"), default="pareja")
    ap.add_argument(
        "--prueba",
        choices=("funcional", "tiempos", "margen", "bloqueo"),
        default="funcional",
    )
    ap.add_argument("--pre", type=int, default=32)
    ap.add_argument("--post", type=int, default=32)
    args = ap.parse_args()
    b = Bench(args.carpeta, args.montaje, args.motor.resolve(), args.modo)
    if args.prueba == "bloqueo":
        result = locks(b)
    elif args.prueba == "margen":
        result = margin(b, args.pre, args.post)
    elif args.prueba == "tiempos":
        result = timing(b)
    else:
        result = acceptance(b)
    print(json.dumps(result))
