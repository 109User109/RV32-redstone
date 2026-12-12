"""Capturas en el esquema de la placa. Se acciona sólo RUN o el pulsador de piedra."""

import sys
from pathlib import Path
from generar import HERE
from ADD.verificar import Bench


def press(t):
    x, y, z = t.pins["STEP"][0]
    t.lines.append(f"press {x} {y} {z} 1")


def jal(engine, mode):
    t = Bench(engine, HERE, mode, "laboratorio")
    t.tick(1300)
    pc = tmp = nxt = 0

    def check(i):
        for k, v in (("PC", pc), ("TMP", tmp), ("NEXT", nxt)):
            t.sample(t.pins[k], (i, k), v)

    # Simultáneos para comprobar el valor anterior de NEXT bajo carga.
    for i in range(44):
        check(i)
        if i < 20:
            press(t)
        elif i == 20:
            t.drive("RUN", 1)
        for j in range(1, 769):
            t.tick(1)
            for name, start in (("CLK", 10), ("entrada_RF", 35), ("entrada_STATE", 35)):
                t.sample(t.pins[name], (i, j, name), int(start <= j < start + 384))
            if j == 100:
                pc, tmp, nxt = nxt, pc + 4, pc + 12
                check(i)
                if i == 43:
                    t.drive("RUN", 0)
    t.tick(1200)
    check("parado")
    t.run()
    print(mode, "JAL, 20 STEP y 24 RUN. Ambas ramas +25 ticks.", flush=True)


def test_rf(engine, mode):
    t = Bench(engine, HERE, mode, "integracion")
    # A - B. Cambiar un operando con el mismo flanco que captura el resultado anterior.
    for k, v in (("WE", 1), ("RD", 31), ("RS1", 31), ("EXEC_EN", 1), ("ALT", 1)):
        t.drive(k, v)
    t.tick(1400)
    old = 0
    for i, value in enumerate(
        (0xFFFFFFFF, 0, 0x80000000, 1, 0x55555555, 0xAAAAAAAA, 0)
    ):
        t.drive("WD", value)
        t.tick(64)
        press(t)
        t.tick(110)
        t.sample(t.pins["TMP"], ("TMP", i), old)
        t.tick(594)
        old = value
    t.drive("WE", 0)
    t.drive("ALT", 0)
    t.drive("RS1", 0)
    t.drive("RS2", 31)
    t.tick(1050)
    t.drive("WE", 1)
    for i, value in enumerate((1, 0x80000000, 0xFFFFFFFF, 0)):
        t.drive("WD", value)
        t.tick(64)
        press(t)
        t.tick(110)
        t.sample(t.pins["SD"], ("B anterior", i), old)
        t.sample(t.pins["TMP"], ("B en EX", i), old)
        t.sample(t.pins["B"], ("B nuevo", i), value)
        t.tick(594)
        old = value
    t.run()
    print(mode, "11 escrituras en RF con captura simultánea", flush=True)


def phases(engine, mode):
    """Repetir la serie de STATE usando un único pulsador común."""
    t = Bench(engine, HERE, mode, "integracion")

    def capture(control):
        t.drive(control, 1)
        t.tick(80)
        press(t)
        t.tick(688)
        t.drive(control, 0)

    t.tick(1200)
    capture("RESET")
    regs = (0, 0x21, 2, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555, 0x80000000)
    for rd, value in enumerate(regs[1:], 1):
        t.drive("WD", value)
        t.drive("RD", rd)
        capture("WE")
    pc = 0
    for i, (op, ir, a, b) in enumerate(
        (
            (5, 0x00C000EF, 0, 4),
            (3, 0xFE112E23, 1, 5),
            (0, 0, 2, 3),
            (0, 0, 1, 6),
            (0, 0, 4, 5),
            (0, 0, 0, 3),
            (5, 0x00C000EF, 0, 0),
        )
    ):
        for key, val in (
            ("OP", op),
            ("IR_IN", ir),
            ("IR_IMM", ir),
            ("OP_IMM", op),
            ("RS1", a),
            ("RS2", b),
        ):
            t.drive(key, val)
        capture("FETCH_EN")
        t.sample(t.pins["IR"], ("IR", i), ir)
        capture("EXEC_EN")
        y = (pc + 4 if op == 5 else regs[a] + (-4 if op == 3 else regs[b])) & 0xFFFFFFFF
        npc = pc + (12 if op == 5 else 4)

        def check(phase):
            for k, v in (("TMP", y), ("NEXT", npc), ("SD", regs[b])):
                t.sample(t.pins[k], (i, k, phase), v)

        check("EXEC")
        t.drive("RS1", 0)
        t.drive("RS2", int(b == 0))
        t.drive("OP", 0)
        t.drive("RESET", int(i == 5))
        t.tick(700)
        check("retención")
        t.sample(t.pins["PC"], ("previo", i), pc)
        capture("RETIRE")
        pc = 0 if i == 5 else npc
        t.sample(t.pins["PC"], ("retiro", i), pc)
        check("COMMIT")
        t.drive("RESET", 0)
    t.run()
    print(mode, "7 secuencias con CLK común")


if __name__ == "__main__":
    {"laboratorio": jal, "integracion": test_rf, "fases": phases}[sys.argv[3]](
        Path(sys.argv[1]), sys.argv[2]
    )
