"""Escribe con CLK físico y compara la salida de CPU y cada lámpara visible."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from TILE.pruebas_frente import Bench


def check(t):
    w = len(t.pins["WD"])
    full = (1 << w) - 1
    all_be = (1 << (w // 8)) - 1
    rows = [0] * 8
    edges = checks = 0
    targets = {}

    def expected():
        return sum(v << (w * i) for i, v in enumerate(rows))

    def sample(a, phase):
        nonlocal checks
        checks += 1
        tag = (checks, phase, a)
        t.sample(t.probes["Q"], (tag, "Q"), rows[a])
        t.sample(t.pins["Q"], (tag, "luces Q"), rows[a])
        t.sample(t.probes["PIX"], (tag, "pantalla"), expected())

    def read(a):
        t.drive("ROW", a)
        t.tick(128)
        sample(a, "lectura")

    def write(a, v, be=all_be, we=1, hold=False):
        nonlocal edges
        t.drive("ROW", a)
        t.drive("WD", v)
        t.drive("BE", be)
        t.drive("WE", we)
        t.tick(128)
        sample(a, "antes")
        t.drive("CLK", 1)
        edges += 1
        mask = sum(255 << (i * 8) for i in range(w // 8) if we and be >> i & 1)
        rows[a] = (v & mask) | (rows[a] & ~mask)
        t.tick(128)
        sample(a, "después")
        if hold:
            t.drive("WD", v ^ full)
            t.drive("BE", all_be)
            t.drive("WE", 1)
            t.drive("ROW", a ^ 7)
            t.tick(128)
            sample(a ^ 7, "reloj alto")
        t.drive("CLK", 0)
        t.tick(128)
        sample(a ^ 7 if hold else a, "bajada")

    def scan():
        for a in range(8):
            read(a)

    t.tick(256)
    scan()
    for a in (0, 7):
        write(a, sum(0x8001 << k for k in range(0, w, 16)))
    scan()
    for a in range(8):
        write(a, full // 3 * (1 + (a & 1)))
    scan()
    for k in range(w // 8):
        write(3, 0x3C * (full // 255), 1 << k, hold=True)
    write(4, 0, 0, hold=True)
    write(5, 0, we=0, hold=True)
    scan()
    for a in range(8):
        write(a, 0)
        for bit in range(w):
            write(a, 1 << bit)
        write(a, 0)
    scan()

    def trace(a, label, store):
        nonlocal edges
        if store:
            t.drive("CLK", 1)
            edges += 1
        else:
            t.drive("ROW", a)
        for name, goal in [("Q", rows[a]), ("PIX", expected())]:
            targets[label, name] = goal
        for _ in range(120):
            t.tick(1)
            for name in ("Q", "PIX"):
                t.sample(t.probes[name], (label, name), None)
        sample(a, label)
        if store:
            t.drive("CLK", 0)
            t.tick(100)

    t.drive("BE", all_be)
    t.drive("WE", 1)
    for a in range(8):
        for v, name in [(full, "subida"), (0, "bajada")]:
            t.drive("ROW", a)
            t.drive("WD", v)
            t.tick(128)
            rows[a] = v
            trace(a, ("CLK", name, a), True)
    write(7, full)
    for a, name in [(0, "bajada"), (7, "subida")]:
        trace(a, ("ROW", name, a), False)
    traces = t.run()
    times = {}
    for (label, key), values in traces.items():
        event, side, a = label
        goal = targets[label, key]
        assert values[-16:] == [goal] * 16, (label, key)
        if key == "PIX" and event == "ROW":
            assert set(values) == {goal}
        k = event + " → " + key
        times.setdefault(k, {}).setdefault(side, []).append(
            max((i + 2 for i, v in enumerate(values) if v != goal), default=0)
        )
    return {"flancos": edges, "estados": checks, "bits_visibles": 8 * w, "ticks": times}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor")
    parser.add_argument("modo", choices=["normal", "redpiler"])
    parser.add_argument("carpeta", type=Path, nargs="?", default=HERE)
    args = parser.parse_args()
    results = {}
    for kind in ("ensayo", "integracion"):
        results[kind] = check(Bench(args.motor, args.carpeta, args.modo, kind))
        print(kind, results[kind], flush=True)
    (args.carpeta / f"tiempos_{args.modo}.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )
