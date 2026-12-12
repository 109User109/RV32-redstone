"""Secuencia visible en el panel y aislamiento de los tres puentes."""

import json
import sys
from pathlib import Path
from generar import HERE
from ADD.verificar import Bench


def test(engine, mode):
    t = Bench(engine, HERE, mode, "laboratorio")
    p = json.loads((HERE / "pines.json").read_text())["laboratorio"]["puertos"]
    t.tick(1400)

    def check(pc, tmp, nxt):
        t.sample(p["PC"], "PC", pc)
        t.sample(t.pins["TMP"], "TMP", tmp)
        t.sample(t.pins["NEXT"], "NEXT", nxt)

    def step(flags, old, new):
        for i, k in enumerate(("EXEC_EN", "RETIRE", "RESET")):
            t.drive(k, flags >> i & 1)
        t.tick(100)
        check(*old)
        for v in (1, 0):
            t.drive("CLK", v)
            t.tick(120)
            check(*new)
        t.tick(1000)

    old = (0, 0, 0)
    for flags, new in [
        (1, (0, 4, 12)),
        (0, (0, 4, 12)),
        (2, (12, 4, 12)),
        (1, (12, 16, 24)),
        (2, (24, 16, 24)),
        (7, (0, 16, 24)),
        (1, (0, 4, 12)),
    ]:
        step(flags, old, new)
        old = new
    t.run()
    print(mode, "panel JAL correcto")


if __name__ == "__main__":
    test(Path(sys.argv[1]), sys.argv[2])
