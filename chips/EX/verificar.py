"""Pruebas físicas en cada bit de Y y NPC."""

import sys
import random
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ADD.verificar import Bench

MASK = 0xFFFFFFFF


def signed(n):
    return n - (1 << 32) if n >> 31 else n


def expected(a, b, pc, imm, op, f, alt):
    d = b if op == 0 else imm
    pc4 = (pc + 4) & MASK
    y = 0
    npc = pc4
    if op in (0, 1):
        y = (
            a - d if op == 0 and alt else a + d,
            a << (d & 31),
            int(signed(a) < signed(d)),
            int(a < d),
            a ^ d,
            (signed(a) if alt else a) >> (d & 31),
            a | d,
            a & d,
        )[f]
    elif op in (2, 3):
        y = a + imm
    elif op == 4:
        taken = {
            0: a == b,
            1: a != b,
            4: signed(a) < signed(b),
            5: signed(a) >= signed(b),
            6: a < b,
            7: a >= b,
        }
        if taken.get(f):
            npc = pc + imm
    elif op == 5:
        y = pc4
        npc = pc + imm
    elif op == 6:
        y = pc4
        npc = (a + imm) & ~1
    elif op == 7:
        y = imm
    elif op == 8:
        y = pc + imm
    return (y & MASK) | ((npc & MASK) << 32)


def cases(n):
    yield from [
        (0, 0, 0x40, 12, 5, 0, 0),
        (0x21, 0, 0x40, 0, 6, 0, 0),
        (1, 2, 0x40, 2, 4, 0, 0),
    ]
    r = random.Random(1132)
    for op in range(16):
        for f in range(8):
            for alt in (0, 1):
                yield (*(r.getrandbits(32) for _ in range(4)), op, f, alt)
    for i in range(32):
        for f in (0, 1, 2, 3, 4, 5, 6, 7):
            yield 1 << i, i, 0xFFFFFFFC, 1, 0, f, i % 2
        for a, b in ((0, 0), (MASK, 0), (0, MASK), (1 << 31, 0), (0, 1 << 31)):
            yield a, b, 0x40, 2, 4, (0, 1, 4, 5, 6, 7)[i % 6], 0
    for _ in range(n):
        yield (
            *(r.getrandbits(32) for _ in range(4)),
            r.randrange(11),
            r.randrange(8),
            r.randrange(2),
        )


def run(motor, folder, mode, smoke):
    t = Bench(motor, folder, mode)
    names = ("A", "B", "PC", "I", "OP", "F3", "ALT")
    for i, v in enumerate(cases(128)):
        if smoke and i >= 8:
            break
        for n, value in zip(names, v):
            t.drive(n, value)
        t.tick(1800)
        t.sample(t.probes, str(v), expected(*v))
        t.tick(1)
        t.sample(t.pins["Y"] + t.pins["NPC"], str(v), expected(*v))
    t.run()
    print(len(t.samples) // 2)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("motor", type=Path)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    p.add_argument("--rapida", action="store_true")
    a = p.parse_args()
    run(a.motor, a.carpeta, a.modo, a.rapida)
