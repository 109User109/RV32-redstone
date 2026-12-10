"""Compara las salidas físicas con los inmediatos del modelo RV32I."""

import argparse
import random
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "referencia")]
from ADD.verificar import Bench
from red import Red

from chips import decode, imm

NAMES = ("R", "I", "L", "S", "B", "J", "JR", "U", "AU", "F")
ACCEPT = (
    (0xFFF00093, 1, 0xFFFFFFFF),
    (0xFE112E23, 3, 0xFFFFFFFC),
    (0xFE000EE3, 4, 0xFFFFFFFC),
    (0x008000EF, 5, 8),
    (0xABCDE0B7, 7, 0xABCDE000),
)


def oracle():
    g = Red()
    ir = g.input("IR", 32)
    code = g.input("OP", 4)
    selectors = {name: g.isval(code, i) for i, name in enumerate(NAMES)}
    result = imm(g, ir, selectors)
    classes, _, legal = decode(g, ir)

    def expected(word, op=None):
        vals = g.evaluate({}, IR=word, OP=op or 0)
        if op is None:
            op = next(
                (i for i, k in enumerate(NAMES) if vals[legal] and vals[classes[k]]), 15
            )
            vals = g.evaluate({}, IR=word, OP=op)
        if not 1 <= op <= 8:
            return 0
        return sum(vals[bit] << i for i, bit in enumerate(result))

    return expected


def cases():
    rng = random.Random(1032)
    for w, op, _ in ACCEPT:
        yield w, op
    for op in range(16):
        for w in (0, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555):
            yield w, op
        for bit in range(32):
            yield 1 << bit, op
            yield 0xFFFFFFFF ^ (1 << bit), op
        for _ in range(64):
            yield rng.getrandbits(32), op


def words():
    rng = random.Random(3210)
    for w, _, _ in ACCEPT:
        yield w
    for field in range(4096):
        # ADDI y SW cubren -2048..2047. BEQ cubre -4096..4094, de dos en dos.
        yield field << 20 | 0x93
        yield (field >> 5) << 25 | (field & 31) << 7 | 0x2023
        offset = field << 1
        yield (
            (offset >> 12) << 31
            | ((offset >> 5) & 63) << 25
            | ((offset >> 1) & 15) << 8
            | ((offset >> 11) & 1) << 7
            | 0x63
        )
    for opcode in (0x13, 0x03, 0x23, 0x63, 0x6F, 0x67, 0x37, 0x17):
        for pattern in (0, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555, 0x80000000, 0x7FFFFFFF):
            yield pattern & 0xFFFF8F80 | opcode
        for bit in range(7, 32):
            yield (1 << bit) | opcode
            yield 0xFFFF8F80 & ~(1 << bit) | opcode
        for _ in range(128):
            yield rng.getrandbits(32) & 0xFFFFFF80 | opcode
    for opcode in range(128):
        yield rng.getrandbits(32) & 0xFFFFFF80 | opcode
    yield from (0x73, 0x100073, 0x2000033, 0x0F, 0xFFFFFFFF)


def run(engine, folder, mode, kind, program=None):
    t = Bench(engine, folder, mode, kind)
    expected = oracle()
    for w, op, v in ACCEPT:
        assert expected(w, op) == v
    if kind == "ensayo":
        vectors = cases()
    else:
        instructions = (
            words()
            if program is None
            else (w for (w,) in struct.iter_unpack("<I", program))
        )
        vectors = ((w, None) for w in instructions)
    for w, op in vectors:
        t.drive("IR", w)
        if op is not None:
            t.drive("OP", op)
        v = expected(w, op)
        t.tick(129)
        t.sample(t.probes, f"IR={w:08x} OP={op}", v)
        t.tick(1)
        t.sample(t.probes, "estabilidad", v)
        t.sample(t.pins["I"], "lámparas", v)
    t.run()
    return len(t.samples) // 3


def timing(engine, folder, mode, kind):
    t = Bench(engine, folder, mode, kind)
    expected = oracle()

    def drive(point):
        word, op = point
        t.drive("IR", word)
        if op is not None:
            t.drive("OP", op)

    if kind == "ensayo":
        pairs = [
            ((0, op), (mask, op))
            for op in range(1, 9)
            for mask in (0x80000000, 0x7FFFFFFF, 0xFFFFFFFF)
        ]
        classes = (0, 1, 2, 3, 4, 5, 6, 7, 8, 15)
        pairs.extend(
            ((word, op), (word, to))
            for i, op in enumerate(classes)
            for to in classes[i + 1 :]
            for word in (0xA56359A5, 0x5A9CA65A)
        )
    else:
        examples = [w for w, _, _ in ACCEPT] + [
            0x80008067,
            0x80010003,
            0x43210817,
            0x73,
            0xFFFFFFFF,
        ]
        pairs = [
            ((a, None), (b, None))
            for i, a in enumerate(examples)
            for b in examples[i + 1 :]
        ]
    targets = {}
    for i, (a, b) in enumerate(pairs):
        drive(a)
        t.tick(100)
        for direction, point in enumerate((b, a)):
            label = (i, direction)
            targets[label] = expected(*point)
            drive(point)
            for _ in range(120):
                t.tick(1)
                t.sample(t.probes, label, None)
    rise = fall = 0
    for key, values in t.run().items():
        target = targets[key]
        assert values[-1] == target, (key, values[-1], target)
        for n, value in enumerate(values, 2):
            if target & ~value:
                rise = max(rise, n)
            if value & ~target:
                fall = max(fall, n)
    return {"transiciones": len(targets), "subida": rise, "bajada": fall}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("motor", type=Path)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    p.add_argument(
        "--montaje", choices=("ensayo", "integracion", "laboratorio"), default="ensayo"
    )
    group = p.add_mutually_exclusive_group()
    group.add_argument("--tiempos", action="store_true")
    group.add_argument(
        "--texto",
        type=Path,
        help="Comprueba solo las palabras de una sección .text RV32I en el montaje con DEC.",
    )
    a = p.parse_args()
    if a.tiempos:
        print(timing(a.motor, a.carpeta, a.modo, a.montaje))
    else:
        program = a.texto.read_bytes() if a.texto else None
        if program is not None and (
            a.montaje == "ensayo" or not program or len(program) % 4
        ):
            p.error(
                "--texto requiere un montaje con DEC y un binario de palabras completas"
            )
        print(run(a.motor, a.carpeta, a.modo, a.montaje, program))
