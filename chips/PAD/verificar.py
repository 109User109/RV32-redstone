"""Distingue los estados del mando, el bus KEYS y la palabra leída desde MAP."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ADD.verificar import Bench

BASE = 0x30000


def check(t, mapped):
    if mapped:
        for k, v in {
            "TMP": BASE,
            "OP": 2,
            "F3": 2,
            "PH": 2,
            "ROM_Q": 0x12345678,
            "RAM_Q": 0xAAAAAAAA,
            "VID_Q": 0xFFFFFFFF,
        }.items():
            t.drive(k, v)
    t.tick(256)

    def read(value, tag):
        t.sample(t.pins["BOTONES"], tag, value)
        t.sample(t.probes["KEYS"], ("KEYS", tag), value)
        if mapped:
            for k, v in {
                "RWORD": value,
                "ADDR": BASE,
                "MAP_ERR": 0,
                "ALIGN_ERR": 0,
                "VID_SEL": 0,
                "RAM_SEL": 0,
            }.items():
                t.sample(t.probes[k], (k, tag), v)
                t.sample(t.pins[k], ("carga", k, tag), v)
        else:
            t.sample(t.pins["KEYS"], ("luces", tag), value)

    trial = [0, 255, 0, 17, 192, *[1 << i for i in range(8)], *range(256)]
    for i, v in enumerate(trial):
        t.drive("BOTONES", v)
        t.tick(64)
        read(v, (i, v))
    t.drive("BOTONES", 0)
    t.tick(64)
    timing = {}
    for mask in [1 << i for i in range(8)] + [255]:
        for d, v in [("subida", mask), ("bajada", 0)]:
            t.drive("BOTONES", v)
            for _ in range(48):
                t.tick(1)
                t.sample(t.probes["KEYS"], ("KEYS", mask, d, v), None)
                if mapped:
                    t.sample(t.probes["RWORD"], ("RWORD", mask, d, v), None)
                else:
                    t.sample(t.pins["KEYS"], ("lámparas", mask, d, v), None)
            read(v, (mask, d))
    if mapped:
        t.drive("BOTONES", 0x11)
        for op, f, addr, err, align in [
            (2, 0, BASE, 1, 0),
            (2, 1, BASE, 1, 0),
            (2, 4, BASE, 1, 0),
            (2, 5, BASE, 1, 0),
            (3, 2, BASE, 1, 0),
            (2, 2, BASE + 1, 1, 1),
            (2, 2, BASE + 4, 1, 0),
            (2, 2, BASE, 0, 0),
        ]:
            t.drive("OP", op)
            t.drive("F3", f)
            t.drive("TMP", addr)
            t.tick(192)
            t.sample(t.probes["MAP_ERR"], (op, f, addr), err)
            t.sample(t.probes["ALIGN_ERR"], (op, f, addr), align)
        read(17, "recuperación")
    for (signal, mask, d, v), seq in t.run().items():
        assert seq[-1] == v
        last = max([i + 2 for i, x in enumerate(seq) if x != v], default=1)
        timing.setdefault(signal, {}).setdefault(d, []).append(last)
    return {"vectores": len(trial), "ticks": timing}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor")
    p.add_argument("modo", choices=["normal", "redpiler"])
    p.add_argument("--directorio", type=Path, default=HERE)
    a = p.parse_args()
    result = {
        name: check(Bench(a.motor, a.directorio, a.modo, name), name == "integracion")
        for name in ("ensayo", "integracion")
    }
    print(result)
    (a.directorio / f"tiempos_{a.modo}.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    )
