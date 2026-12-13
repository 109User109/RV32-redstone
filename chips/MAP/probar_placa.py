"""Recorre los bancos reales y ejecuta flancos con las entradas externas de STATE y DEC."""

import csv
import json
import sys
from pathlib import Path

from verificar import HERE, MASK, SIG, Bench, decode  # isort: split


def lane(off, f, sd, word):
    size = 8 << (f & 3)
    bits = (1 << size) - 1
    w = sd & bits
    v = (word >> ((off * 8) // size * size)) & bits
    if f < 2 and v & (1 << (size - 1)):
        v |= MASK ^ bits
    return {
        "LD": v,
        "WD": sum(w << shift for shift in range(0, 32, size)) if f < 2 else sd,
        "BE": 0
        if f > 2
        else ((1 << (size // 8)) - 1) << (off // (size // 8) * (size // 8)),
    }


def check(engine, mode):
    with (HERE.parents[1] / "pruebas" / "rom256.csv").open() as f:
        rom = [int(row["Q_hex"], 16) for row in csv.DictReader(f)]
    ram = [0] * 64
    t = Bench(engine, HERE, mode, "integracion")
    probes = t.probes
    ph = cause = count = edges = writes = 0
    windows = []
    current = {
        "PC": 0,
        "TMP": 0,
        "OP": 2,
        "F3": 2,
        "SD": 0,
        "RESET": 0,
        "KEYS": SIG[3],
        "VID_Q": SIG[2],
    }

    def setdata(**kwargs):
        current.update(kwargs)
        for n, v in current.items():
            t.drive(n, v)

    def expected():
        op, f = current["OP"], current["F3"]
        a = current["PC" if ph == 0 else "TMP"]
        ra = (a >> 2) & 63
        ro = (a >> 2) & 255
        data = (rom[ro], ram[ra], current["VID_Q"], current["KEYS"])
        out = decode(1, 1, ph, current["PC"], current["TMP"], op, f, data)
        out.update(lane(a & 3, f, current["SD"], out["RWORD"]))
        fault = (
            1
            if ph == 0 and not out["FETCH_OK"]
            else 6
            if ph == 2 and out["ALIGN_ERR"]
            else 7
            if ph == 2 and out["MAP_ERR"]
            else 0
        )
        ok = ph == 2 and not fault and not current["RESET"]
        out.update(
            PH=ph,
            CAUSE=cause,
            HALT=int(ph == 3),
            RETIRE=int(ok),
            STORE=int(ok and op == 3),
            WE=int(ok and op == 3 and out["RAM_SEL"]),
            RF_WE=int(ok and op == 2),
            RAM64=ram[ra],
            ROM256=rom[ro],
            CTRL_OP=op,
            LANE_F3=f,
            LANE_OFF=a & 3,
            ROM256_A=ro,
            RAM64_A=ra,
            MAP_PH=ph,
            MAP_OP=op,
            MAP_F3=f,
        )
        for name in ("FETCH_OK", "ALIGN_ERR", "MAP_ERR"):
            out["CTRL_" + name] = out[name]
        return out, fault

    def sample():
        nonlocal count
        count += 1
        states, fault = expected()
        for n, w in states.items():
            label = (
                count,
                edges,
                n,
                ph,
                hex(states["ADDR"]),
                current["OP"],
                current["F3"],
            )
            t.sample(probes[n], label, w)
            if n in ("LD", "HALT", "RETIRE", "CAUSE"):
                t.sample(t.pins[n], label, w)
        return states, fault

    def step():
        nonlocal edges, ph, cause, writes
        s, fault = sample()
        edges += 1
        if current["RESET"]:
            ph = cause = 0
        elif fault:
            ph, cause = 3, fault
        elif ph != 3:
            ph = (ph + 1) % 3
        if s["WE"]:
            a = s["RAM64_A"]
            mask = sum(255 << (8 * i) for i in range(4) if s["BE"] >> i & 1)
            ram[a] = (ram[a] & ~mask) | (s["WD"] & mask)
            writes += 1
        new, _ = expected()
        t.drive("CLK", 1)
        for tick in range(384):
            t.tick(1)
            if tick < 50:
                for name in ("CLK_RAM64", "CLK_CTRL"):
                    t.sample(probes[name], (edges, name, tick), int(tick >= 34))
            if not (s["WE"] or new["WE"]):
                t.sample(probes["WE"], (edges, "inhibida", tick), 0)
            if tick < 59:
                t.sample(probes["WE"], (edges, "retención", tick), s["WE"])
            if edges <= 6:
                t.sample(probes["LD"], ("LD", edges), None)
        if edges <= 6:
            windows.append((edges, new["LD"]))
        t.drive("CLK", 0)
        t.tick(384)
        sample()

    def update(**kwargs):
        setdata(**kwargs)
        t.tick(350)
        sample()

    def operation(op, a, f=2, sd=0, stop=0, reset=False):
        assert ph == 0
        update(PC=4, OP=op, TMP=a, F3=f, SD=sd)
        step()
        step()
        if reset:
            update(RESET=1)
        step()
        assert cause == stop
        if stop:
            assert ph == 3
            step()
            update(RESET=1)
            step()
        if stop or reset:
            update(RESET=0)
        assert ph == 0

    setdata()
    t.tick(700)
    for i in range(256):
        update(PC=((i * 237) & 255) * 4)
    operation(3, 0x100FC, 2, 0x80FEFE81)
    operation(2, 0x100FF, 0)
    operation(3, 0x10000, 2, 0x12345678)
    operation(3, 0x10002, 0, 0xAA)
    operation(3, 0x10000, 1, 0xDEED)
    assert ram[0] == 0x12AADEED
    # Forzar alias de los índices 0 y 63 en zonas prohibidas.
    for addr, f, code in [
        (0, 2, 7),
        (0xFC, 2, 7),
        (0x10100, 2, 7),
        (0x30000, 2, 7),
        (0x40001, 2, 6),
        (0x100FF, 1, 6),
    ]:
        operation(3, addr, f, MASK, code)
    operation(3, 0x10000, 2, MASK, reset=True)
    operation(3, 0x20000, 2, MASK)
    operation(2, 0x30000)
    operation(2, 0x30000, 0, stop=7)
    for pc in (2, 0x400, 0x10000, 0x80000000):
        update(PC=pc)
        step()
        assert ph == 3 and cause == 1
        update(RESET=1)
        step()
        update(RESET=0)
    update(PC=0, TMP=0x10000, F3=2)
    step()
    for i in range(64):
        update(TMP=0x10000 + 4 * ((37 * i) & 63))
    for f in (0, 1, 2, 4, 5):
        for off in range(4):
            update(TMP=0x100FC + off, F3=f)
    for a in (0, 0x3FC, 0x400, 0x10000, 0x20000, 0x200FC, 0x20100, 0x30000, 0x30004):
        update(TMP=a, F3=2)
    update(RESET=1)
    step()
    traces = t.run()
    timings = []
    for k, goal in windows:
        seq = traces["LD", k]
        assert seq[-1] == goal
        timings.append(max((i + 2 for i, v in enumerate(seq) if v != goal), default=1))
    report = {
        "flancos": edges,
        "comprobaciones": count,
        "escrituras_RAM": writes,
        "ROM_recorrida": 256,
        "RAM_recorrida": 64,
        "CLK_CTRL": 35,
        "CLK_RAM64": 35,
        "CLK_LD": timings,
    }
    print(mode, report, flush=True)
    (HERE / f"placa_{mode}.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    check(Path(sys.argv[1]), sys.argv[2])
