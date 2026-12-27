"""Jugar con RUN y PAD en el motor local y comprobar todos los píxeles."""

import argparse
import json
from pathlib import Path

from generar import HERE, system
from TILE.pruebas_frente import Bench, expand, preview


def verify(engine, mode, plot, folder):
    trace = "apertura.json" if mode == "precarga-rp" else "traza.json"
    rows = json.loads((folder / trace).read_text())
    t = Bench(engine, folder, mode, "laboratorio")
    save = mode == "precarga-rp"
    t.command[1] = folder / "PULSO.schem" if save else plot
    if save:
        t.command.append(plot)
    t.command += ["4", "8", "4"]
    lights = t.panels[id(t.probes["PIX"])]
    period = system.PERIOD
    t.tick(1600)
    if save:
        t.drive("RUN", 1)
        t.tick((3 * rows[0]["n"] - 1) * period + 330)
        t.drive("RUN", 0)
        t.tick(2200)
    for i, row in enumerate(rows):
        if i:
            t.drive("BOTONES", row["teclas"])
            if i == 1:
                t.tick(320)
                t.drive("RUN", 1)
            t.tick(3 * period * row["n"])
        for key, value in {"PC": row["pc"], "PH": 0, "HALT": 0, "CAUSE": 0}.items():
            t.sample(t.probes[key], (i, key), value)
        t.sample(lights, i, None)
        if save or mode == "lectura":
            break
    if not save and mode != "lectura":
        t.drive("RUN", 0)
    result = t.run()
    for i, [word] in result.items():
        diff = word ^ expand(int(rows[i]["pantalla"], 16), 2048)
        assert not diff, (
            mode,
            i,
            diff.bit_count(),
            [(j % 64, j // 64) for j in range(2048) if (diff >> (4 * j)) & 15][:10],
        )
        if mode == "lectura-io" and i == 3:
            preview(folder, lights, word)
    print(mode, len(result), "cuadros de 8192 lámparas OK", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor", type=Path)
    parser.add_argument(
        "modo", choices=("precarga-rp", "lectura", "lectura-rp", "lectura-io")
    )
    parser.add_argument("parcela", type=Path)
    parser.add_argument("--directorio", type=Path, default=HERE)
    a = parser.parse_args()
    verify(a.motor, a.modo, a.parcela, a.directorio)
