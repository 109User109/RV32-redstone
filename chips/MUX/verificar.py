"""Lee las salidas del Sponge con el motor MCHPRS v0.5.2 del proyecto."""

import argparse
import json
import random
import subprocess
from pathlib import Path


class Test:
    def __init__(self, folder, kind, motor, mode):
        info = json.loads((folder / "pines.json").read_text())
        self.p = info[kind]["pines"]
        self.ins = ["A", "B"] if kind == "aislado" else ["I0", "I1", "I2", "I3"]
        self.sel = ["S"] if kind == "aislado" else ["S0", "S1"]
        self.width = info["ancho"]
        self.mask = (1 << self.width) - 1
        self.cmd = [
            motor,
            folder / ("ensayo.schem" if kind == "aislado" else "arbol4.schem"),
            mode,
        ]
        self.lines = []
        self.samples = []

    def drive(self, name, value):
        ports = self.p[name] if name in self.ins else [self.p[name]]
        for i, (x, y, z) in enumerate(ports):
            self.lines.append(f"set {x} {y} {z} {value >> i & 1}")

    def select(self, k):
        for i, key in enumerate(self.sel):
            self.drive(key, k >> i)

    def tick(self, ticks=32):
        self.lines.append(f"tick {ticks}")

    def sample(self, label, expect=None, port="pinY"):
        for x, y, z in self.p[port]:
            self.lines.append(f"read {x} {y} {z} 0")
        self.samples.append((label, expect))

    def run(self):
        result = subprocess.run(
            self.cmd,
            input="\n".join(self.lines),
            capture_output=True,
            text=True,
            check=True,
        )
        it = iter(map(int, result.stdout.split()))
        traces = {}
        checked = 0
        for name, expect in self.samples:
            word = sum(next(it) << i for i in range(self.width))
            if expect is None:
                traces.setdefault(name, []).append(word)
            else:
                if word != expect & self.mask:
                    raise AssertionError(
                        f"{name}: {word:08X} != {expect & self.mask:08X}"
                    )
                checked += 1
        assert next(it, None) is None
        return checked, traces

    def verify(self):
        rng = random.Random(303)
        constants = [0, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555]
        for step in range(4 + 2 * self.width):
            if step < 4:
                data = [constants[(step + i) % 4] for i in range(len(self.ins))]
            elif step < 4 + self.width:
                data = [(1 << ((step + i) % self.width)) for i in range(len(self.ins))]
            else:
                data = [rng.getrandbits(self.width) for _ in self.ins]
            for k, name in enumerate(self.ins):
                self.drive(name, data[k])
            for k, name in enumerate(self.ins):
                self.select(k)
                self.tick()
                label = f"ronda {step}, entrada {k}"
                self.sample(label, data[k])
                self.sample(label + " lámparas", data[k], "Y")
                for j, other in enumerate(self.ins):
                    if j != k:
                        self.drive(other, ~data[j])
                # Comprobar también que no aparece un pulso mientras cambian las descartadas.
                for _ in range(16):
                    self.tick(1)
                    self.sample(label + " aislamiento", data[k])
                for j, other in enumerate(self.ins):
                    if j != k:
                        self.drive(other, data[j])
        return self.run()[0]

    def measure(self):
        window = 24

        def trace(label):
            for _ in range(window):
                self.tick(1)
                self.sample(label)
                self.sample(label + " lampara", port="Y")

        def init(words, k):
            for name, word in zip(self.ins, words):
                self.drive(name, word)
            self.select(k)
            self.tick()

        for k, name in enumerate(self.ins):
            init([0] * len(self.ins), k)
            for mark, val in [("subida", self.mask), ("bajada", 0)]:
                self.drive(name, val)
                trace(f"dato {k} {mark}")
        for a in range(len(self.ins)):
            for b in range(len(self.ins)):
                if a == b:
                    continue
                for mark in ["subida", "bajada"]:
                    words = [0] * len(self.ins)
                    words[b if mark == "subida" else a] = self.mask
                    init(words, a)
                    self.select(b)
                    trace(f"seleccion {a}-{b} {mark}")
        _, traces = self.run()
        out = {}
        for label, series in traces.items():
            parts = label.split()
            target = self.mask if "subida" in parts else 0
            assert series[-1] == target, (label, hex(series[-1]))
            times = [
                max(
                    (t + 2 for t, q in enumerate(series) if (q ^ target) >> bit & 1),
                    default=1,
                )
                for bit in range(self.width)
            ]
            key = " ".join([parts[0]] + parts[2:])
            metrics = out.setdefault(key, dict(maximo=0, ultimo_bit=0, desfase=0))
            metrics["maximo"] = max(metrics["maximo"], max(times))
            metrics["ultimo_bit"] = max(metrics["ultimo_bit"], times[-1])
            metrics["desfase"] = max(metrics["desfase"], max(times) - min(times))
        return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("carpeta", type=Path)
    parser.add_argument("--modo", choices=["redpiler", "normal"], default="redpiler")
    args = parser.parse_args()
    results = {}
    for kind in ["aislado", "arbol"]:

        def bench():
            return Test(args.carpeta, kind, args.motor.resolve(), args.modo)

        results[kind] = dict(comprobaciones=bench().verify(), tiempo=bench().measure())
    print(json.dumps(results))


if __name__ == "__main__":
    main()
