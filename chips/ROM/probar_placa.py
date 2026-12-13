"""FETCH, LOAD y protección con el cartucho conectado a la placa física."""

import itertools
import json
import sys
from pathlib import Path

from verificar import HERE, Bench, expected


def check(engine, mode, folder, path=None):
    rom = expected(folder, path)
    limit = len(rom) * 4
    count = limit // 1024
    t = Bench(engine, folder, mode, "integracion")
    probes = t.probes
    events = []
    checks = edges = 0

    def sample(**states):
        nonlocal checks
        checks += 1
        for name, value in states.items():
            t.sample(probes[name], (checks, name, hex(states.get("ADDR", 0))), value)
            if name in ("LD", "HALT", "CAUSE"):
                t.sample(t.pins[name], (checks, name, "panel"), value)

    def read(addr, phase, f=2):
        index = (addr // 4) % len(rom)
        q = rom[index]
        size = 8 << (f & 3)
        mask = (1 << size) - 1
        v = q >> (addr % 4 * 8) & mask
        if f < 2 and v & (1 << (size - 1)):
            v |= 0xFFFFFFFF ^ mask
        sample(
            ADDR=addr,
            ROM_AW=index,
            ROM=q,
            RWORD=q,
            LD=v,
            PH=phase,
            FETCH_OK=int(not addr % 4 and addr < limit),
            MAP_ERR=int(addr >= limit),
            WE=0,
            HALT=0,
        )

    def trace(label):
        event = len(events)
        events.append(label)
        for _ in range(550):
            t.tick(1)
            for n in ("ROM", "LD"):
                t.sample(probes[n], (event, n), None)
        t.tick(90)

    def step(timed=False):
        nonlocal edges
        edges += 1
        t.drive("CLK", 1)
        if timed:
            trace("CLK")
        else:
            t.tick(384)
        t.drive("CLK", 0)
        t.tick(128 if timed else 384)

    def reset():
        t.drive("RESET", 1)
        t.tick(200)
        step()
        t.drive("RESET", 0)
        t.tick(200)
        sample(PH=0, HALT=0, CAUSE=0, WE=0)

    t.drive("OP", 2)
    t.drive("F3", 2)
    t.tick(768)
    read(0, 0)
    for i in range(1, count):
        for a in (i * 1024 - 4, i * 1024):
            t.drive("PC", a)
            if i in (1, count - 1):
                trace("PC")
            else:
                t.tick(550)
            read(a, 0)
    t.drive("PC", limit - 4)
    t.tick(550)
    read(limit - 4, 0)
    # En EXEC y COMMIT domina TMP incluso si PC apunta a otro banco.
    t.drive("TMP", 0)
    step(True)
    read(0, 1)
    step()
    read(0, 2)
    sample(RETIRE=1, RF_WE=1)
    for a in sorted({0, limit - 4, 1020, min(1024, limit - 4)}):
        t.drive("TMP", a)
        trace("TMP")
        read(a, 2)
    for a, f in ((1023, 0), (1023, 4), (1022, 1), (limit - 2, 5)):
        t.drive("TMP", a)
        t.drive("F3", f)
        t.tick(550)
        read(a, 2, f)
    # Primer byte no instalado. La dirección local se repite, pero no se retira.
    t.drive("F3", 2)
    t.drive("TMP", limit)
    t.tick(550)
    read(limit, 2)
    sample(RETIRE=0, RF_WE=0, CTRL_MAP_ERR=1)
    step()
    sample(PH=3, CAUSE=7, HALT=1, WE=0)
    reset()
    t.drive("PC", limit)
    t.tick(550)
    read(limit, 0)
    sample(CTRL_FETCH_OK=0)
    step()
    sample(PH=3, CAUSE=1, HALT=1, WE=0)
    reset()
    t.drive("PC", 0)
    t.drive("TMP", limit - 4)
    t.drive("OP", 3)
    t.tick(550)
    step()
    step()
    sample(PH=2, STORE=0, WE=0, RETIRE=0, CTRL_MAP_ERR=1, ROM=rom[-1])
    step()
    sample(PH=3, CAUSE=7, HALT=1, WE=0, ROM=rom[-1], RAM64=0)
    traces = t.run()
    times = {}
    for i, label in enumerate(events):
        for n in ("ROM", "LD"):
            word = traces[i, n]
            obs = times.setdefault(label + " a " + n, {"subida": 0, "bajada": 0})
            for tick, (a, b) in enumerate(itertools.pairwise(word), 2):
                if b & ~a:
                    obs["subida"] = max(tick, obs["subida"])
                if a & ~b:
                    obs["bajada"] = max(tick, obs["bajada"])
            assert len(set(word[-32:])) == 1
    report = {
        "bancos": count,
        "cruces": count - 1,
        "comprobaciones": checks,
        "flancos": edges,
        "ticks": times,
    }
    (folder / f"placa_{mode}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(folder, mode, report, flush=True)


if __name__ == "__main__":
    check(
        Path(sys.argv[1]),
        sys.argv[2],
        Path(sys.argv[3]) if len(sys.argv) > 3 else HERE,
        Path(sys.argv[4]) if len(sys.argv) > 4 else None,
    )
