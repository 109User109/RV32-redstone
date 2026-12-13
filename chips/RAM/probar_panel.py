"""Precarga por STORE, verificación de las lámparas y guardado sin ticks pendientes."""

import argparse
import json
from pathlib import Path

from verificar import HERE, Bench


def panel(motor, mode, folder, plot=None, saved=False):
    t = Bench(motor, folder, mode, "laboratorio")
    if plot and mode != "normal":
        raise ValueError("La parcela se guarda o lee con el motor normal")
    if plot:
        t.command = (
            [motor, plot, "lectura", 4, 8, 4]
            if saved
            else [motor, folder / "laboratorio.schem", "precarga", plot, 4, 8, 4]
        )
        t.command = list(map(str, t.command))

    def pulse():
        t.drive("CLK", 1)
        t.tick(640)
        t.drive("CLK", 0)
        t.tick(320)

    t.tick(800)
    if not saved:
        x, y, z = t.pins["TMP"][16]
        t.lines.append(f"set {x} {y} {z} 1")
        t.drive("OP", 3)
        for cross, f, data in ((0, 2, 0xAA55AA55), (1, 2, 0x55AA55FF), (1, 0, 0xAA)):
            t.drive("CRUCE", cross)
            t.drive("F3", f)
            t.drive("SD", data)
            t.tick(640)
            pulse()
            pulse()
            t.sample(t.probes["WE"], "STORE", 1)
            pulse()
        t.drive("OP", 2)
        t.drive("F3", 2)
        t.drive("SD", 0)
        t.drive("CRUCE", 0)
        t.tick(640)
        pulse()
        pulse()
    for step, cross in enumerate((0, 1, 0)):
        t.drive("CRUCE", cross)
        if step:
            for _ in range(600):
                t.tick(1)
                for key in ("RAM", "LD"):
                    t.sample(t.probes[key], (step, key), None)
        else:
            t.tick(600)
        word = 0x55AA55AA if cross else 0xAA55AA55
        for key, val in {
            "ADDR": 0x100FC + 4 * cross,
            "RAM_AW": 63 + cross,
            "PH": 2,
            "WE": 0,
            "RAM": word,
            "RWORD": word,
            "LD": word,
        }.items():
            t.sample(t.probes[key], (cross, key), val)
        t.sample(t.pins["LD"], (cross, "lámparas"), word)
    traces = t.run()
    times = {}
    for (step, key), values in traces.items():
        final = 0x55AA55AA if step == 1 else 0xAA55AA55
        assert values[-32:] == [final] * 32
        times[f"{key} {step}"] = max(
            (i + 2 for i, v in enumerate(values) if v != final), default=0
        )
    (folder / f"panel_{mode}.json").write_text(json.dumps(times, indent=2) + "\n")
    print(times)
    print(mode, plot, "panel correcto")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor")
    parser.add_argument("modo", choices=["normal", "redpiler"])
    parser.add_argument("carpeta", type=Path, nargs="?", default=HERE)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--guardar", type=Path)
    group.add_argument("--leer", type=Path)
    args = parser.parse_args()
    panel(
        args.motor, args.modo, args.carpeta, args.guardar or args.leer, bool(args.leer)
    )
