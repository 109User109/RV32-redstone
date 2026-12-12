"""Comprueba cada transición, las cargas y la ausencia de pulsos de escritura en fallos."""

import json
import sys
from pathlib import Path

from generar import HERE, OUTPUTS  # isort: split

from ADD.verificar import Bench


def expected(
    phase, cause, op=0, bad=0, sysval=0, npc=0, ok=1, align=0, error=0, reset=0
):
    if phase == 0:
        fault = int(not ok)
    elif phase == 1:
        fault = (
            4
            if bad
            else 2
            if sysval == 1
            else 3
            if sysval == 2
            else 5
            if npc & 3
            else 0
        )
    elif phase == 2 and op in (2, 3):
        fault = 6 if align else 7 if error else 0
    else:
        fault = cause
    valid = not reset and not fault
    retire = phase == 2 and valid
    values = {
        "PH": phase,
        "CAUSE": cause,
        "HALT": phase == 3,
        "FETCH_EN": phase == 0 and valid,
        "EXEC_EN": phase == 1 and valid,
        "RETIRE": retire,
        "RF_WE": retire and op in (0, 1, 2, 5, 6, 7, 8),
        "STORE": retire and op == 3,
    }
    return values, (0, 0) if reset else (3, fault) if fault else ((phase + 1) % 3, 0)


def run(engine, mode, folder):
    t = Bench(engine, folder, mode)
    probes = t.probes
    ph = cause = edges = 0
    windows = []

    def edge(op=0, bad=0, sysval=0, npc=0, ok=1, align=0, error=0, reset=0):
        nonlocal ph, cause, edges
        args = op, bad, sysval, npc, ok, align, error, reset
        for name, v in zip(
            ("OP", "BAD", "SYS", "NPC", "FETCH_OK", "ALIGN_ERR", "MAP_ERR", "RESET"),
            args,
            strict=True,
        ):
            t.drive(name, v)
        before, (nph, ncause) = expected(ph, cause, *args)
        after, _ = expected(nph, ncause, *args)
        t.tick(110)
        for name in OUTPUTS:
            for source in (probes, t.pins):
                t.sample(source[name], (edges, "previo", ph, name, args), before[name])
        t.drive("CLK", 1)
        for _ in range(90):
            t.tick(1)
            for name in OUTPUTS:
                t.sample(probes[name], (edges, name), None)
        t.drive("CLK", 0)
        t.tick(30)
        for name in OUTPUTS:
            t.sample(probes[name], (edges, "cierre", nph, name, args), after[name])
        windows.append((before, after))
        ph, cause = nph, ncause
        edges += 1

    edge(reset=1)
    for op in range(10):
        for _ in range(3):
            edge(op, align=op not in (2, 3), error=op not in (2, 3), npc=0xFFFFFFFC)
        assert ph == 0
    for args in [
        {"ok": 0},
        {"bad": 1, "op": 15, "npc": 2},
        {"op": 10, "sysval": 1},
        {"op": 10, "sysval": 2},
        *({"npc": low, "op": op} for low in (1, 2, 3) for op in (4, 5, 6)),
        *(
            {"op": op, "align": a, "error": e}
            for op in (2, 3)
            for a, e in ((1, 0), (0, 1), (1, 1))
        ),
    ]:
        while ph != 3:
            edge(**args)
        edge(op=3)
        edge(op=2, bad=1, align=1, error=1)
        edge(reset=1)
    for op in (0, 3):
        for stage in range(3):
            for _ in range(stage):
                edge(op)
            edge(op, reset=1)
            assert ph == 0
    traces = t.run()
    times = {name: {"subida": 0, "bajada": 0} for name in OUTPUTS}
    intermediate = overlap = 0
    for i, (old, new) in enumerate(windows):
        intermediate += sum(v not in (old["PH"], new["PH"]) for v in traces[i, "PH"])
        overlap += sum(
            sum(states) > 1
            for states in zip(
                *(traces[i, k] for k in ("FETCH_EN", "EXEC_EN", "RETIRE")), strict=True
            )
        )
        for name in OUTPUTS:
            v = traces[i, name]
            assert v[-1] == new[name], (i, name, v)
            if name in ("STORE", "RF_WE", "RETIRE"):
                assert sum(a != b for a, b in zip([old[name]] + v, v)) == int(
                    old[name] != new[name]
                ), (i, name, v)
            for j in range(len(probes[name])):
                mask = 1 << j
                if (old[name] ^ new[name]) & mask:
                    k = "subida" if new[name] & mask else "bajada"
                    tick = max(
                        (
                            idx + 2
                            for idx, num in enumerate(v)
                            if (num ^ new[name]) & mask
                        ),
                        default=1,
                    )
                    times[name][k] = max(times[name][k], tick)
    if json.loads((folder / "pines.json").read_text())["compensado"]:
        assert intermediate == overlap == 0, (intermediate, overlap)
    report = {
        "ticks_PH_intermedia": intermediate,
        "ticks_solapados": overlap,
        "flancos": edges,
        "retiros": sum(a["RETIRE"] for a, b in windows),
        "tiempos": times,
    }
    assert report["retiros"] == 10
    print(mode, report)
    (folder / f"tiempos_{mode}.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    run(
        Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else HERE
    )
