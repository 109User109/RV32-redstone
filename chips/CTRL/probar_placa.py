"""Programa los mandos de datos. Sólo STEP o RUN hacen avanzar la placa."""

import sys
from pathlib import Path

from generar import HERE  # isort: split

from ADD.verificar import Bench


def pulse(t):
    x, y, z = t.pins["STEP"][0]
    t.lines.append(f"press {x} {y} {z} 1")


def test(engine, mode):
    t = Bench(engine, HERE, mode, "integracion")
    n = retired = pc = reg = tmp = nxt = sd = ir = 0

    def check(**values):
        for key, value in values.items():
            t.sample(t.pins[key], (n, key), value)

    def setup(op, word, wd=0, ok=1, bad=0, system=0, align=0, error=0):
        for key, value in {
            "OP": op,
            "OP_IMM": op,
            "IR_IMM": word,
            "IR_IN": word,
            "WD": wd,
            "FETCH_OK": ok,
            "BAD": bad,
            "SYS": system,
            "ALIGN_ERR": align,
            "MAP_ERR": error,
        }.items():
            t.drive(key, value)
        t.tick(1100)
        check(entrada_OP=op)

    def state(phase, cause=0):
        check(
            PH=phase,
            CAUSE=cause,
            HALT=int(phase == 3),
            PC=pc,
            B=reg,
            TMP=tmp,
            NEXT=nxt,
            SD=sd,
            IR=ir,
        )

    def step(phase, cause=0, inhibit=False):
        nonlocal n
        pulse(t)
        if inhibit:
            for tick in range(768):
                t.tick(1)
                for key in ("STORE", "RETIRE", "RF_WE"):
                    t.sample(t.probes[key], (n, key, tick), 0)
                t.sample(t.pins["entrada_WE"], (n, "WE", tick), 0)
        else:
            t.tick(768)
        n += 1
        state(phase, cause)

    def reset():
        nonlocal pc
        t.drive("RESET", 1)
        t.tick(120)
        check(FETCH_EN=0, EXEC_EN=0, RF_WE=0, STORE=0, RETIRE=0, entrada_WE=0)
        pc = 0
        step(0, inhibit=True)
        t.drive("RESET", 0)
        t.tick(120)

    def fetch(word):
        nonlocal ir
        state(0)
        check(FETCH_EN=1, RETIRE=0, RF_WE=0, STORE=0)
        ir = word
        step(1)

    def execute(y, target):
        nonlocal tmp, nxt, sd
        check(EXEC_EN=1, FETCH_EN=0, RETIRE=0, RF_WE=0, STORE=0)
        tmp, nxt, sd = y, target, reg
        step(2)

    def commit(op, value):
        nonlocal retired, pc, reg
        write = op not in (3, 4, 9)
        check(RETIRE=1, RF_WE=write, STORE=op == 3, entrada_WE=write)
        pc = nxt
        if write:
            reg = value
        step(0)
        retired += 1

    t.drive("RD", 31)
    t.drive("RS2", 31)
    t.tick(1300)
    reset()
    # RF.WD se mantiene como carga de prueba hasta montar la selección de LD/TMP.
    for op, word, value in [
        (0, 0x33, 0x21),
        (1, 0x00500013, 0x55555555),
        (2, 0x03, 0),
        (3, 0x23, 123),
        (4, 0x00000463, 123),
        (5, 0x00C000EF, 4),
        (6, 0x02000067, 12),
        (7, 0x12345037, 33),
        (8, 0x00001017, 0xA5A5A5A5),
        (9, 0x0F, 777),
    ]:
        setup(op, word, value, align=op == 9, error=op == 9)
        fetch(word)
        y = [reg, 5, 0, 0, 0, pc + 4, pc + 4, 0x12345000, pc + 4096, 0][op]
        target = {4: pc + 8, 5: pc + 12, 6: 32}.get(op, pc + 4)
        execute(y, target)
        commit(op, value)
    for code, op, word, options in [
        (1, 0, 0x33, {"ok": 0}),
        (2, 10, 0x73, {"system": 1}),
        (3, 10, 0x100073, {"system": 2}),
        (4, 15, 0xFFFFFFFF, {"bad": 1}),
        (5, 5, 0x002000EF, {}),
        (6, 3, 0x23, {"align": 1, "error": 1}),
        (7, 2, 0x03, {"error": 1}),
        (7, 3, 0x23, {"error": 1}),
    ]:
        if not pc:
            setup(5, 0x00C000EF, 0x55555555)
            fetch(0x00C000EF)
            execute(4, 12)
            commit(5, 0x55555555)
        setup(op, word, 0xDEADBEEF, **options)
        if code == 1:
            check(FETCH_EN=0)
        else:
            fetch(word)
            if code == 5:
                check(entrada_NPC=2)
            if code >= 6:
                execute(0, pc + 4)
            else:
                check(EXEC_EN=0)
        check(RETIRE=0, RF_WE=0, STORE=0)
        step(3, code, True)
        setup(3, 0x23, 0xDEADBEEF)
        step(3, code, True)
        reset()
    for op, word in [(3, 0x23), (2, 0x03)]:
        setup(op, word, 0xDEADBEEF)
        fetch(word)
        execute(0, 4)
        check(STORE=op == 3, RF_WE=op == 2, RETIRE=1)
        reset()
    t.run()
    print(
        mode,
        n,
        "flancos",
        retired,
        "retiros. Fallos, retención y RESET correctos",
        flush=True,
    )


def demo(engine, mode):
    t = Bench(engine, HERE, mode, "laboratorio")
    t.tick(1200)
    for i in range(19):
        if i < 6:
            pulse(t)
        elif i == 6:
            t.drive("RUN", 1)

        phase = i % 3
        for j in range(1, 769):
            t.tick(1)
            for name in ("CLK", "entrada_STATE", "entrada_RF", "entrada_CTRL"):
                start = 17 if name == "CLK" else 42
                t.sample(t.pins[name], (i, j, name), start <= j < start + 384)
            if i == 18 and j == 100:
                t.drive("RUN", 0)
            if j == 42:
                for k, val in {
                    "PH": phase,
                    "RETIRE": phase == 2,
                    "FETCH_EN": phase == 0,
                    "EXEC_EN": phase == 1,
                    "STORE": 0,
                    "RF_WE": phase == 2,
                    "entrada_WE": phase == 2,
                }.items():
                    t.sample(t.pins[k], (i, k), val)
        for k, val in {
            "PH": (i + 1) % 3,
            "PC": 12 * ((i + 1) // 3),
            "HALT": 0,
            "CAUSE": 0,
            "IR": 0x00C0006F,
            "TMP": 0 if i == 0 else 4 + 12 * ((i - 1) // 3),
            "NEXT": 12 * ((i + 2) // 3),
        }.items():
            t.sample(t.pins[k], (i, k), val)
    t.tick(1050)
    t.sample(t.pins["PC"], "parado", 72)
    t.sample(t.pins["PH"], "sin pulsos extra", 1)
    t.run()
    print(mode, "6 STEP y 13 RUN, 6 retiros. CLK común +25 ticks", flush=True)


if __name__ == "__main__":
    {"integracion": test, "laboratorio": demo}[sys.argv[3]](
        Path(sys.argv[1]), sys.argv[2]
    )
