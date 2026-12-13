"""Escrituras por CTRL, MAP y LANE. Comprueba también la protección del límite."""

import json
import sys
from pathlib import Path

from verificar import HERE, Bench


def check(engine, mode, folder):
    t = Bench(engine, folder, mode, "integracion")
    capacity = 1 << len(t.probes["RAM_AW"])
    data = [0] * capacity
    edges = checks = 0

    def sample(**states):
        nonlocal checks
        checks += 1
        for key, val in states.items():
            t.sample(t.probes[key], (edges, key), val)
            if key == "LD":
                t.sample(t.pins[key], (edges, "lámparas"), val)

    def pulse():
        nonlocal edges
        edges += 1
        t.drive("CLK", 1)
        t.tick(640)
        t.drive("CLK", 0)
        t.tick(320)

    def access(a, sd=None, f=2):
        addr = 0x10000 + a
        word = a // 4
        valid = word < capacity
        idx = word % capacity
        store = sd is not None
        t.drive("OP", 3 if store else 2)
        t.drive("TMP", addr)
        t.drive("F3", f)
        if store:
            t.drive("SD", sd)
        t.tick(640)
        sample(PH=0, WE=0, FETCH_OK=1, ADDR=0)
        pulse()
        sample(PH=1, ADDR=addr, WE=0, RAM_AW=idx, RAM=data[idx])
        pulse()
        sample(
            PH=2,
            WE=int(store and valid),
            STORE=int(store and valid),
            RAM_SEL=int(valid),
            MAP_ERR=int(not valid),
            RAM_AW=idx,
            RAM=data[idx],
        )
        shift = 8 * (a % 4)
        width = 8 << (f & 3)
        low = (1 << width) - 1
        if valid:
            if store:
                be = ((1 << (width // 8)) - 1) << (a % 4)
                sample(BE=be, WD=(sd & low) * (0xFFFFFFFF // low))
                data[idx] = (data[idx] & ~(low << shift)) | ((sd & low) << shift)
            else:
                val = (data[idx] >> shift) & low
                if f < 2 and val >> (width - 1):
                    val |= 0xFFFFFFFF ^ low
                sample(RWORD=data[idx], LD=val, RF_WE=1)
        pulse()
        if not valid:
            sample(PH=3, CAUSE=7, HALT=1, WE=0, RAM=data[idx])
            t.drive("RESET", 1)
            t.tick(320)
            pulse()
            t.drive("RESET", 0)
            t.tick(320)
        sample(PH=0, WE=0, HALT=0, RAM=data[0])

    t.tick(700)
    access(252, 0x11223344)
    access(256, 0x89ABCDEF)
    access(258, 0x55, 0)
    access(252)
    access(256)
    access(259, None, 4)
    access(258, None, 1)
    access(capacity * 4 - 4, 0xFEEDCAFE)
    access(capacity * 4 - 4)
    access(0, 0xDEADBEEF)
    access(capacity * 4, 0)
    access(0)
    t.run()
    return {"bytes": 4 * capacity, "flancos": edges, "comprobaciones": checks}


if __name__ == "__main__":
    folder = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE
    report = check(sys.argv[1], sys.argv[2], folder)
    print(report)
    (folder / f"placa_{sys.argv[2]}.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
