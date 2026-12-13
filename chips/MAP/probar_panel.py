"""SW a ROM, recuperación, SW a RAM y lectura por el camino de retorno."""

import sys
from pathlib import Path

from verificar import HERE, Bench


def run(engine, mode, plot=None):
    t = Bench(engine, HERE, mode, "laboratorio")
    if plot:
        t.command = [engine, plot]

    def check(phase, cause, ram, addr):
        for k, v in {
            "PH": phase,
            "RETIRE": int(phase == 2 and addr == 0x10000),
            "HALT": int(phase == 3),
            "CAUSE": cause,
            "ADDR": addr,
            "RAM64": ram,
            "ROM256": 0x01234567,
            "WE": int(phase == 2 and addr == 0x10000),
            "LD": ram if addr else 0x01234567,
        }.items():
            for bus in (t.probes, t.pins):
                if k in bus:
                    t.sample(bus[k], (phase, cause, hex(addr), k), v)

    def step(*args):
        x, y, z = t.pins["STEP"][0]
        t.lines.append(f"press {x} {y} {z} 1")
        t.tick(768)
        check(*args)

    t.tick(560)
    check(0, 0, 0, 0)
    step(1, 0, 0, 0)
    step(2, 0, 0, 0)
    step(3, 7, 0, 0)
    step(3, 7, 0, 0)
    t.drive("RESET", 1)
    t.tick(350)
    step(0, 0, 0, 0)
    t.drive("RESET", 0)
    t.drive("TMP", 0x10000)
    t.tick(350)
    step(1, 0, 0, 0x10000)
    step(2, 0, 0, 0x10000)
    step(0, 0, 0x80FEFE81, 0)
    step(1, 0, 0x80FEFE81, 0x10000)
    t.run()
    print(mode, "panel correcto", plot)


if __name__ == "__main__":
    run(
        Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else None
    )
