"""Escrituras por flanco, conservación de bytes y tiempos del camino RAM64 → LD."""

import json
import random
import sys
from pathlib import Path

from verificar import HERE, MASK, WORD, Bench, oracle


def integrated(engine, mode, folder):
    t = Bench(engine, folder, mode, "integracion")
    compute = oracle()
    ram = [0] * 64
    writes = loads = 0

    def sample(label, a, off, f, sd):
        nonlocal loads
        want = compute(off, f, sd, ram[a])
        for name in ("WD", "BE", "Q", "LD"):
            t.sample(
                t.probes[name],
                (label, a, off, f, name),
                ram[a] if name == "Q" else want[name],
            )
        t.sample(t.pins["LD"], (label, a, off, f, "lámparas"), want["LD"])
        loads += 1

    def setup(a, off, f, sd, enable):
        for name, v in (("A", a), ("OFF", off), ("F3", f), ("SD", sd), ("WE", enable)):
            t.drive(name, v)
        t.tick(180)

    def write(a, off, f, sd, enable=1):
        nonlocal writes
        setup(a, off, f, sd, enable)
        sample("antes", a, off, f, sd)
        t.drive("CLK", 1)
        t.tick(180)
        if enable:
            size = 8 << f
            bits = (1 << size) - 1
            shift = 8 * off
            ram[a] = (ram[a] & ~(bits << shift)) | ((sd & bits) << shift)
            writes += 1
        sample("después", a, off, f, sd)
        t.drive("CLK", 0)
        t.tick(48)

    def read(a, off, f):
        setup(a, off, f, 0, 0)
        sample("lectura", a, off, f, 0)

    write(0, 0, 2, WORD)
    for f in (0, 1, 2, 4, 5):
        for off in range(0, 4, 1 << (f & 3)):
            read(0, off, f)
    write(63, 0, 2, 0x11223344)
    write(63, 2, 0, 0xAABBCCDD)
    assert ram[63] == 0x11DD3344
    write(63, 0, 1, 0x8210)
    assert ram[63] == 0x11DD8210
    # Simular la inhibición de WE que corresponde a CTRL ante desalineación.
    for f, off in ((1, 1), (1, 3), (2, 1), (2, 2), (2, 3), (0, 2)):
        write(63, off, f, MASK, 0)
    rng = random.Random(153264)
    for a in range(64):
        write(a, 0, 2, rng.getrandbits(32))
    for a in reversed(range(64)):
        write(a, a % 4, 0, rng.getrandbits(32))
        write(a, a % 2 * 2, 1, rng.getrandbits(32))
    for a in range(64):
        read(a, 0, 2)
    # Cambiar de dirección manteniendo las demás entradas de lectura fijas.
    write(0, 0, 2, 0)
    write(63, 0, 2, MASK)
    windows = []
    for f in (0, 1, 2, 4, 5):
        for off in range(0, 4, 1 << (f & 3)):
            read(0, off, f)
            for addr in (63, 0):
                t.drive("A", addr)
                key = (f, off, addr)
                windows.append((key, compute(off, f, 0, ram[addr])["LD"]))
                for _ in range(170):
                    t.tick(1)
                    t.sample(t.probes["LD"], key, None)
    tr = t.run()
    times = {"subida": 0, "bajada": 0}
    for key, target in windows:
        assert tr[key][-1] == target
        tick = max((j + 2 for j, v in enumerate(tr[key]) if v != target), default=1)
        direction = "subida" if target else "bajada"
        times[direction] = max(times[direction], tick)
    result = {
        "escrituras": writes,
        "inhibidas": 6,
        "lecturas": loads,
        "transiciones": len(windows),
        "ticks_A_LD": times,
    }
    print(mode, result, flush=True)
    (folder / f"ram_{mode}.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    integrated(
        Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else HERE
    )
