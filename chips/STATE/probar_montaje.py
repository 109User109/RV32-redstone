"""Ejecuta lecturas reales y captura de STORE, JAL y suma. Flanco de RF independiente."""

import sys
import json
from pathlib import Path
from generar import HERE
from ADD.verificar import Bench


def run(engine, mode):
    t = Bench(engine, HERE, mode, "integracion")
    meta = json.loads((HERE / "pines.json").read_text())["integracion"]
    p = meta["puertos"]
    regs = [0, 0x21, 2, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555, 0x80000000]

    def pulse(ctrl):
        t.drive(ctrl, 1)
        t.tick(80)
        t.drive(ctrl, 0)
        t.tick(80)

    t.drive("RESET", 1)
    t.tick(1200)
    pulse("CLK")
    t.drive("RESET", 0)
    t.drive("WE", 1)
    for i, d in enumerate(regs[1:], 1):
        t.drive("WD", d)
        t.drive("RD", i)
        t.tick(100)
        pulse("CLK_RF")
    t.drive("WE", 0)
    pc = 0
    for n, (op, ir, ra, rb) in enumerate(
        [
            (5, 0x00C000EF, 0, 4),
            (3, 0xFE112E23, 1, 5),
            (0, 0, 2, 3),
            (0, 0, 1, 6),
            (0, 0, 4, 5),
            (0, 0, 0, 3),
            (5, 0x00C000EF, 0, 0),
        ]
    ):
        for k, v in (
            ("OP", op),
            ("OP_IMM", op),
            ("IR_IMM", ir),
            ("IR_IN", ir),
            ("RS1", ra),
            ("RS2", rb),
        ):
            t.drive(k, v)
        t.drive("FETCH_EN", 1)
        t.tick(80)
        pulse("CLK")
        t.drive("FETCH_EN", 0)
        t.drive("EXEC_EN", 1)
        t.tick(1050)
        b = regs[rb]
        y = (pc + 4 if op == 5 else regs[ra] + (-4 if op == 3 else b)) & 0xFFFFFFFF
        npc = pc + (12 if op == 5 else 4)
        for k, v in (("PC", pc), ("IR", ir), ("B", b), ("NPC", npc), ("Y", y)):
            t.sample(p[k], (n, k, "antes"), v)
        t.sample(meta["rf"]["B"], (n, "RF.B"), b)
        pulse("CLK")
        t.drive("EXEC_EN", 0)

        def check(label):
            for k, v in (("TMP", y), ("NEXT", npc), ("SD", b)):
                t.sample(p[k], (n, k, label), v)
                t.sample(t.pins[k], (n, k, label, "carga"), v)

        check("EXEC")
        t.drive("RS1", 0)
        t.drive("RS2", int(rb == 0))
        t.drive("OP", 0)
        t.drive("RETIRE", 1)
        reset = int(n == 5)
        t.drive("RESET", reset)
        t.tick(1050)
        check("cambio")
        t.sample(p["PC"], (n, "previo"), pc)
        pulse("CLK")
        pc = 0 if reset else npc
        t.sample(p["PC"], (n, "retiro"), pc)
        check("COMMIT")
        t.drive("RETIRE", 0)
        t.drive("RESET", 0)
    # Detectar incluso permutaciones que conserven los patrones alternados.
    ex_b = json.loads((HERE.parent / "EX/pines.json").read_text())["pines"]["B"]
    for k, v in (("RD", 7), ("RS2", 7), ("WE", 1), ("EXEC_EN", 1)):
        t.drive(k, v)
    for i in range(32):
        word = 1 << i
        t.drive("WD", word)
        t.tick(100)
        pulse("CLK_RF")
        t.tick(140)
        for name, bus in (("RF", meta["rf"]["B"]), ("EX", ex_b), ("STATE", p["B"])):
            t.sample(bus, (name, i), word)
        pulse("CLK")
        t.sample(p["SD"], ("SD", i), word)
    t.run()
    print(mode, n + 1, "ciclos FETCH/EXEC/COMMIT y 32 bits de B")


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2])
