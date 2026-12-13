"""Carga dos palabras con las palancas y prueba el panel antes de guardar la parcela."""

import json
import sys
from pathlib import Path

from verificar import HERE, WORD, Bench, oracle


def run(motor, mode, path=None, saved=False):
    t = Bench(motor, HERE, mode, "laboratorio")
    if path:
        t.command = (
            [motor, path]
            if saved
            else [motor, HERE / "laboratorio.schem", "precarga", path, "4", "8", "4"]
        )
    meta = json.loads((HERE / "pines.json").read_text())["laboratorio"]
    for n, val in meta["inicial"].items():
        for bit, pt in enumerate(t.pins[n]):
            t.state[n, bit] = val >> bit & 1
    compute = oracle()

    def check(a, off, f, expected):
        for k, v in (("A", a), ("OFF", off), ("F3", f)):
            t.drive(k, v)
        t.tick(228)
        t.sample(t.probes["Q"], ("RAM", a), expected)
        goal = compute(off, f, WORD, expected)["LD"]
        for bus in (t.probes, t.pins):
            t.sample(bus["LD"], (a, off, f), goal)

    t.tick(1000)
    if not saved:
        for a, v in ((1, 0x01237F00), (0, WORD)):
            t.drive("SD", v)
            t.drive("WE", 1)
            check(a, 0, 2, 0)
            t.drive("CLK", 1)
            t.tick(180)
            t.drive("CLK", 0)
            t.drive("WE", 0)
            check(a, 0, 2, v)
    for a, word in [(1, 0x01237F00), (0, WORD)]:
        for f in (0, 1, 2, 4, 5):
            for off in range(0, 4, 1 << (f & 3)):
                check(a, off, f, word)
    check(0, 3, 4, WORD)
    check(0, 3, 0, WORD)
    t.tick(500)
    t.run()
    print(mode, "panel y RAM correctos", flush=True)


if __name__ == "__main__":
    run(
        Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else None
    )
