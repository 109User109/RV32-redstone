"""Compara pilotos, contadores físicos, pulsos y relevos RUN/STEP en ambos motores."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from generar import generate, HERE
from probar_placa import press
from ADD.verificar import Bench


def johnson(i):
    i %= 24
    return (1 << i) - 1 if i < 12 else (4095 << (i - 12)) & 4095


def pair(engine, folder, mode, kind, h, full):
    t = Bench(engine, folder, mode, kind)
    period = h * 2
    count = 20 if full else 0
    for i in range(count + 48):
        if i < count:
            press(t)
        elif i == count:
            t.drive("RUN", 1)
        if full:
            for j in range(1, period + 1):
                t.tick(1)
                for key, offset in (
                    ("CLK", 10),
                    ("clk_cerca", 19 if kind == "directo" else 31),
                    ("clk_lejos", 31),
                ):
                    t.sample(t.pins[key], (i, j, key), int(offset <= j < offset + h))
                if j == 45:
                    for key in ("cerca", "lejos"):
                        t.sample(t.pins[key], (i, key), johnson(i + 1))
                    if i == count + 47:
                        t.drive("RUN", 0)
        else:
            t.tick(40 if not i else period)
            for key in ("cerca", "lejos"):
                t.sample(t.pins[key], key, None)
    if full:
        t.tick(2 * period)
        for key in ("cerca", "lejos"):
            t.sample(t.pins[key], "parado", johnson(count + 48))
    series = t.run()
    if full:
        return True
    expected = [johnson(i + 1) for i in range(48)]
    return all(series[k] == expected for k in ("cerca", "lejos"))


def switches(engine, folder, mode, h):
    # Cada maniobra empieza y termina en reposo. Cambiamos RUN en las dos fases.
    t = Bench(engine, folder, mode, "ensayo")
    period = 2 * h
    phases = sorted(
        set([2, h // 2, h, period // 2 + 1, *range(period - 6, period + 7)])
    )
    for d in phases:
        for button in (False, True):
            t.drive("RUN", 1)
            for j in range(3 * period + 25):
                if j == d:
                    t.drive("RUN", 0)
                    if button:
                        press(t)
                t.tick(1)
                t.sample(t.probes, (d, button), None)
    for k, v in t.run().items():
        edges = [i + 1 for i, n in enumerate(v) if i and n != v[i - 1]]
        assert edges and edges[0] == 10 and len(edges) % 2 == 0, (k, edges)
        assert all(b - a == h for a, b in zip(edges[::2], edges[1::2])), (k, edges)
        assert all(b - a >= period for a, b in zip(edges[::2], edges[2::2])), (k, edges)
        assert len(edges) <= 4, (k, edges)
    t = Bench(engine, folder, mode, "sostenido")
    t.drive("STEP", 1)
    for j in range(1, period * 3 + 1):
        t.tick(1)
        t.sample(t.probes, ("sostenido", j), int(10 <= j < 10 + h))
    t.drive("STEP", 0)
    t.tick(period)
    t.drive("RUN", 1)
    for j in range(1, 4 * period + 1):
        if j == h // 2:
            t.drive("STEP", 1)
        if j == h + 2:
            t.drive("STEP", 0)
        if j == 2 * period + 15:
            t.drive("RUN", 0)
        t.tick(1)
        t.sample(
            t.probes,
            ("serie", j),
            int(10 <= j < 10 + period * 3 and (j - 10) % period < h),
        )
    t.run()
    return len(phases) * 2


def verify(engine):
    result = {}
    for mode in ("normal", "redpiler"):
        trials = {}
        with TemporaryDirectory() as tmp:
            for h in (
                8,
                9,
                10,
                11,
                12,
                13,
                14,
                15,
                16,
                20,
                24,
                32,
                64,
                128,
                256,
                384,
                400,
            ):
                f = Path(tmp)
                generate(f, h)
                trials[2 * h] = [
                    pair(engine, f, mode, k, h, False) for k in ("directo", "par")
                ]
        assert all(v == [p >= 24] * 2 for p, v in trials.items()), trials
        data = json.loads((HERE / "pines.json").read_text())
        h = data["semiperiodo"]
        for k in ("directo", "par"):
            pair(engine, HERE, mode, k, h, True)
        if "demo" in data:
            pair(engine, HERE, mode, "demo", 40, True)
        n = switches(engine, HERE, mode, h)
        result[mode] = dict(
            periodos_directo_y_compensado=trials,
            relevos=n,
            step=20,
            run=48,
            periodo=2 * h,
            alto=h,
            retardo_directo=[9, 21],
            retardo_compensado=[21, 21],
        )
        print(mode, result[mode], flush=True)
    (HERE / "mediciones.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
