"""Prueba física de direccionamiento, máscara y flanco de CLK."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ADD.verificar import Bench


def write(t, a, data, mask=15, enable=1):
    for signal, value in (("AW", a), ("WD", data), ("BE", mask), ("WE", enable)):
        t.drive(signal, value)
    t.tick(192)
    t.drive("CLK", 1)
    t.tick(192)
    t.drive("CLK", 0)
    t.tick(192)


def test(t, count):
    ram = [0] * (64 * count)

    def read(a):
        t.drive("AW", a)
        t.tick(512)
        t.sample(t.probes["Q"], f"palabra {a}", ram[a])

    def store(a, data, mask=15, enable=1):
        write(t, a, data, mask, enable)
        bits = sum(255 << (8 * i) for i in range(4) if mask >> i & 1 and enable)
        ram[a] = (ram[a] & ~bits) | (data & bits)
        read(a)

    t.tick(512)
    store(63, 0x11223344)
    store(64, 0x89ABCDEF)
    store(64, 0xFEDCBA98, 5)
    read(63)
    read(64)
    store(64, 0, 15, 0)
    store(63, 0, 0)
    store(31, 0xAA55AA55)
    store(32, 0x55AA55AA)
    read(31)
    for i in range(7, len(t.pins["AW"])):
        store(1 << i, 0x1010101 * i)
    store(0, 0xFFFFFFFF)
    store(len(ram) - 1, 0xF00FF00F)
    read(0)
    read(63)
    read(64)
    for i in range(7, len(t.pins["AW"])):
        read(1 << i)
    read(len(ram) - 1)
    reads = len(t.samples)

    def trace(label, expect, clock=None):
        for _ in range(512):
            t.tick(1)
            t.sample(t.probes["Q"], (label, expect), None)
            if clock is not None:
                t.sample(t.probes["CLK"], ("reloj " + label, clock), None)

    t.drive("WE", 1)
    t.drive("BE", 15)
    for a in (0, len(ram) - 1):
        t.drive("AW", a)
        for val in (0, 0xFFFFFFFF):
            t.drive("WD", val)
            t.tick(256)
            t.drive("CLK", 1)
            trace(f"CLK {a} {val}", val, 15)
            t.drive("CLK", 0)
            t.tick(192)
    write(t, 63, 0)
    write(t, 64, 0xFFFFFFFF)
    t.tick(512)
    for a in (63, 64):
        t.drive("AW", a)
        trace(f"AW {a}", 0 if a == 63 else 0xFFFFFFFF)
    # Cada bit alto debe poder seleccionar su propio banco sin alias de la fila cero.
    for i in range(6, len(t.pins["AW"])):
        a = 1 << i
        write(t, a, 0x1020304 * i)
    for i in range(6, len(t.pins["AW"])):
        t.drive("AW", 1 << i)
        t.tick(512)
        t.sample(t.probes["Q"], f"AW[{i}]", 0x1020304 * i)
        reads += 1
    t.drive("AW", 0)
    t.tick(512)
    t.sample(t.probes["Q"], "cero", 0xFFFFFFFF)
    if t.command[2] == "redpiler":
        for j in range(count):
            write(t, j * 64 + 7, 0x3010201 * (j + 1))
        for j in reversed(range(count)):
            t.drive("AW", j * 64 + 7)
            t.tick(512)
            t.sample(t.probes["Q"], f"banco {j}", 0x3010201 * (j + 1))
            reads += 1
    traces = t.run()
    times = {}
    for (label, final), values in traces.items():
        assert values[-32:] == [final] * 32, (label, hex(values[-1]))
        times[label] = max(
            (i + 2 for i, v in enumerate(values) if v != final), default=0
        )
        if label.startswith("reloj"):
            assert set(values) == {0, 15}, label
    return {"lecturas": reads + 1, "ticks": times}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor")
    parser.add_argument("modo", choices=["normal", "redpiler"])
    parser.add_argument("carpeta", type=Path, nargs="?", default=HERE)
    args = parser.parse_args()
    count = json.loads((args.carpeta / "pines.json").read_text())["bancos"]
    report = test(Bench(args.motor, args.carpeta, args.modo), count)
    (args.carpeta / f"tiempos_{args.modo}.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(report)
