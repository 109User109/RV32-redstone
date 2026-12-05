"""Comprueba todos los pines externos en MCHPRS contra la referencia lógica."""

import argparse
import json
import random
import sys
from pathlib import Path

from generar import HERE, PORTS

ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "referencia"), str(ROOT / "pruebas")]
from ADD.verificar import Bench
from chips import decode
from red import Red
import logica

NAMES = ("R", "I", "L", "S", "B", "J", "JR", "U", "AU", "F")
SIZES = (4, 3, 5, 5, 5, 1, 1, 2)


def oracle():
    g = Red()
    ir = g.input("IR", 32)
    op, _, legal = decode(g, ir)
    # SYSTEM se reconoce por palabra completa, como en referencia/placa.py.
    ecall = g.isval(ir, 0x73)
    ebreak = g.isval(ir, 0x100073)

    def expected(word):
        v = g.evaluate({}, IR=word)
        syscode = v[ecall] + 2 * v[ebreak]
        cls = (
            10
            if syscode
            else next((i for i, k in enumerate(NAMES) if v[legal] and v[op[k]]), 15)
        )
        fields = (
            cls,
            word >> 12,
            word >> 15,
            word >> 20,
            word >> 7,
            word >> 30,
            int(cls == 15),
            syscode,
        )
        out = 0
        for value, size in zip(reversed(fields), reversed(SIZES), strict=True):
            out = out << size | value & ((1 << size) - 1)
        return out

    return expected


def project_words():
    # Lee las instrucciones que la regresión de la placa efectivamente ejecuta.
    words = []

    def trace(frame, event, arg):
        if (
            event == "call"
            and frame.f_code.co_name == "execute"
            and frame.f_globals is vars(logica)
        ):
            words.append(frame.f_locals["instr"])
        return None

    previous = sys.gettrace()
    try:
        sys.settrace(trace)
        logica.checks()
    finally:
        sys.settrace(previous)
    return words


def cases():
    rng = random.Random(9032)
    for opcode in range(128):
        for f3 in range(8):
            for f7 in (0, 32, 1, 127):
                yield (
                    (rng.getrandbits(32) & 0x01FF8F80)
                    | opcode
                    | (f3 << 12)
                    | (f7 << 25)
                )
    for opcode in (0x13, 0x33):
        for f7 in range(128):
            for f3 in range(8):
                yield f7 << 25 | f3 << 12 | opcode
    for word in (0x73, 0x100073):
        yield word
        for i in range(32):
            yield word ^ (1 << i)
    for _ in range(2048):
        yield rng.getrandbits(32)


def run(engine, folder, mode, words):
    t = Bench(engine, folder, mode)
    pins = [point for name in PORTS for point in t.pins[name]]
    expected = oracle()
    for word in words:
        t.drive("IR", word)
        target = expected(word)
        t.tick(59)
        t.sample(t.probes, f"pin IR={word:08x}", target)
        t.tick(1)
        t.sample(t.probes, f"pin siguiente IR={word:08x}", target)
        t.sample(pins, f"lámparas IR={word:08x}", target)
    t.run()
    return len(t.samples) // 3


def timing(engine, folder, mode):
    t = Bench(engine, folder, mode)
    expected = oracle()
    targets = {}
    for label, a, b in [
        ("opcode", 0x33, 0x13),
        ("funct7", 0x33, 0x02000033),
        ("funct3", 0x23, 0x3023),
        ("SYS", 0x73, 0x100073),
        ("reservado SYS", 0x100073, 0x1000F3),
        ("campos", 0, 0xFFFFFFFF),
        ("cambio completo", 0x100073, 0x40FADB33),
    ]:
        t.drive("IR", a)
        t.tick(80)
        for edge, word in (("ida", b), ("vuelta", a)):
            key = label + " " + edge
            targets[key] = expected(word)
            t.drive("IR", word)
            for _ in range(60):
                t.tick(1)
                t.sample(t.probes, key, None)
    times = {}
    slow_rise = slow_fall = 0
    for k, vals in t.run().items():
        target = targets[k]
        assert vals[-1] == target, (k, hex(vals[-1]), hex(target))
        times[k] = max((i + 2 for i, v in enumerate(vals) if v != target), default=0)
        for i, v in enumerate(vals):
            if target & ~v:
                slow_rise = max(slow_rise, i + 2)
            if v & ~target:
                slow_fall = max(slow_fall, i + 2)
    times.update(subida=slow_rise, bajada=slow_fall)
    return times


def registers(engine, folder, mode):
    t = Bench(engine, folder, mode, "integracion")
    state = [0] * 32
    words = [(i * 0x9E3779B1 + 0xA5243769) & 0xFFFFFFFF for i in range(32)]

    def check(a, b):
        t.sample(t.pins["A"] + t.pins["B"], f"RF x{a}/x{b}", state[a] | state[b] << 32)

    for rd, word in enumerate(words):
        other = (rd + 1) % 32
        t.drive("IR", 0x33 | rd << 7 | rd << 15 | other << 20)
        t.drive("WD", word)
        t.drive("WE", 1)
        t.tick(80)
        check(rd, other)
        t.drive("CLK", 1)
        t.tick(80)
        if rd:
            state[rd] = word
        check(rd, other)
        t.drive("CLK", 0)
        t.tick(50)
    t.drive("WE", 0)
    for a in range(32):
        for b in range(32):
            t.drive("IR", 0x33 | a << 15 | b << 20)
            t.tick(80)
            check(a, b)
    sample_count = len(t.samples)
    # Cronometra los 64 pines de salida con cambios simultáneos en ambos puertos.
    t.drive("IR", 0x33 | 31 << 7)
    t.drive("WD", 0xFFFFFFFF)
    t.drive("WE", 1)
    t.tick(80)
    t.drive("CLK", 1)
    t.tick(80)
    t.drive("CLK", 0)
    t.drive("WE", 0)
    t.tick(80)
    for address, label in ((31, "subida"), (0, "bajada")):
        t.drive("IR", 0x33 | address << 15 | address << 20)
        for _ in range(80):
            t.tick(1)
            t.sample(t.probes, label, None)
    times = {}
    for label, values in t.run().items():
        target = (1 << 64) - 1 if label == "subida" else 0
        assert values[-1] == target, (label, values[-1], target)
        times[label] = max(
            (i + 2 for i, v in enumerate(values) if v != target), default=0
        )
    return {"lecturas": sample_count, "ticks_IR_a_RF": times}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("motor", type=Path)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    p.add_argument(
        "--prueba",
        choices=("funcional", "proyecto", "tiempos", "registros"),
        default="funcional",
    )
    p.add_argument(
        "--texto", type=Path, help="Sección .text binaria RV32I, little-endian."
    )
    a = p.parse_args()
    if a.prueba == "tiempos":
        result = timing(a.motor, a.carpeta, a.modo)
    elif a.prueba == "registros":
        result = registers(a.motor, a.carpeta, a.modo)
    else:
        words = list(cases()) if a.prueba == "funcional" else project_words()
        if a.texto:
            data = a.texto.read_bytes()
            if len(data) % 4:
                p.error(".text debe contener palabras completas")
            words.extend(
                int.from_bytes(data[i : i + 4], "little")
                for i in range(0, len(data), 4)
            )
        result = run(a.motor, a.carpeta, a.modo, words)
    print(json.dumps(result, ensure_ascii=False))
