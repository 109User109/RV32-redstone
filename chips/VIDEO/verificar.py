"""Escrituras físicas de VIDEO. El oráculo es un arreglo little-endian de bytes."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from TILE.pruebas_frente import Bench

WAIT = 224
ALL = 0xFFFFFFFF


def verify(t):
    count = len(t.probes["PIX"]) // 32
    memory = bytearray(4 * count)
    checks = edges = 0
    targets = {}

    def read(a, phase):
        nonlocal checks
        checks += 1
        tag = (checks, phase, hex(0x20000 + 4 * a))
        value = int.from_bytes(memory[a * 4 : a * 4 + 4], "little")
        t.sample(t.probes["Q"], (tag, "Q"), value)
        t.sample(t.pins["Q"], (tag, "carga"), value)
        t.sample(t.probes["PIX"], (tag, "frente"), int.from_bytes(memory, "little"))

    def scan():
        for a in range(count):
            t.drive("AW", a)
            t.tick(WAIT)
            read(a, "lectura")

    def trace(key, a, target, light):
        targets[key] = target
        for _ in range(WAIT):
            t.tick(1)
            t.sample(t.probes["Q"], (key, "Q"), None)
            if light:
                t.sample(t.probes["PIX"][32 * a : 32 * a + 32], (key, "luz"), None)

    def write(a, v, be=15, we=1, hold=False, key=None):
        nonlocal edges
        for name, value in {"AW": a, "WD": v, "BE": be, "WE": we}.items():
            t.drive(name, value)
        t.tick(WAIT)
        t.drive("CLK", 1)
        edges += 1
        for i, byte in enumerate(v.to_bytes(4, "little")):
            if we and be >> i & 1:
                memory[4 * a + i] = byte
        if key:
            trace(key, a, v, True)
        else:
            t.tick(WAIT)
        read(a, "flanco")
        if hold:
            a ^= count - 1
            t.drive("WD", v ^ ALL)
            t.drive("BE", 15)
            t.drive("WE", 1)
            t.drive("AW", a)
            t.tick(WAIT)
            read(a, "CLK alto")
        t.drive("CLK", 0)
        t.tick(WAIT)
        if hold:
            read(a, "bajada")

    t.tick(400)
    read(0, "inicio")
    write(0, 1 << 31)
    write(1, 1)
    write(0, 0x80018001)
    write(count - 1, 1 << 31)
    write(count - 2, 1)
    scan()
    for a in range(count):
        write(a, (0x11111111 << ((a // 2) % 4)) if a % 4 < 2 else 0)
    scan()
    for a in range(count):
        write(a, ALL // 3 * (1 + ((a // 2) & 1)))
    scan()
    for a in range(count):
        write(a, (a + 1) * 0x1020304 & ALL)
    for i in range(4):
        write(count - 1, 0x93E74C2D, 1 << i, hold=True)
    write(1, 0, be=0, hold=True)
    write(0, 0, we=0, hold=True)
    scan()
    for a in range(count):
        write(a, 0)
    scan()
    for a in range(0, count, 16):
        for addr in (a, a + 15):
            write(addr, ALL, key=f"CLK ↑ {addr}")
            for dest, symbol, val in [(addr ^ (count - 1), "↓", 0), (addr, "↑", ALL)]:
                t.drive("AW", dest)
                trace(f"AW {symbol} {addr}", dest, val, False)
                read(dest, "cambio de dirección")
            write(addr, 0, key=f"CLK ↓ {addr}")
    traces = t.run()
    timing = {}
    for (key, name), seq in traces.items():
        v = targets[key]
        assert seq[-1] == v and seq[0] == ALL ^ v, (key, name)
        duration = max(i for i, x in enumerate(seq, 2) if x != v)
        timing.setdefault(key, {})[name] = duration
    return {"flancos": edges, "estados": checks, "ticks": timing}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor")
    p.add_argument("modo", choices=["normal", "redpiler"])
    p.add_argument("--directorio", type=Path, default=HERE)
    a = p.parse_args()
    meta = json.loads((a.directorio / "pines.json").read_text())
    result = verify(Bench(a.motor, a.directorio, a.modo))
    for k in ("caja", "ocupados", "paso_z", "hileras"):
        result[k] = meta[k]
    out = a.directorio / f"tiempos_{a.modo}.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(out, result)
