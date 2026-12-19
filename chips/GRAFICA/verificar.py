"""Probar cada cuadro de la ROM usando solamente RUN y las entradas de PAD."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from generar import HERE, system  # isort: split

from TILE.pruebas_frente import Bench, expand, preview

from referencia import curve


def compare(frame, key):
    diff = frame ^ expand(curve(key), 2048)
    assert not diff, (
        key,
        diff.bit_count(),
        [(i % 64, i // 64) for i in range(2048) if (diff >> (4 * i)) & 15][:15],
    )


def verify(engine, folder, mode, plot, slow=False):
    t = Bench(engine, folder, mode, "laboratorio")
    name = "grafica.bin" if slow else "grafica_filas.bin"
    data = json.loads((folder / "medidas.json").read_text())[name]
    assert (folder / name).stat().st_size == data["bytes"]
    if not slow:
        t.command[1] = folder / "GRAFICA.schem"
    reading = mode in ("lectura", "lectura-rp")
    if reading:
        t.command[1] = plot
    elif mode == "precarga":
        t.command.append(plot)
    if plot:
        t.command += ["4", "8", "4"]
    period = system.PERIOD
    lights = t.panels[id(t.probes["PIX"])]

    def sample(label, **values):
        for key, value in values.items():
            t.sample(t.probes[key], (label, key), value)

    def check(key, n):
        sample((key, n), PC=data["pc"], PH=0, HALT=0, CAUSE=0, CLK=0, MAP_KEYS=key)
        t.sample(lights, (key, n), None)

    def render(key, n):
        t.drive("BOTONES", key)
        t.tick(320)
        t.drive("RUN", 1)
        t.tick((3 * n - 1) * period + 330)
        t.drive("RUN", 0)
        t.tick(2200)
        check(key, n)

    t.tick(1600)
    if reading:
        check(0, 0)
    else:
        sample("inicio", PC=0, PH=0, PIX=0)
        render(0, data["arranque"] + data["primero"])
    if mode != "precarga":
        render(1, data["subir"])
        render(3, data["mantener"])
        render(0, data["bajar"])
    result = t.run()
    for (key, n), [frame] in result.items():
        compare(frame, key)
        if mode == "lectura-rp" and (n == 0 or key == 1):
            with TemporaryDirectory() as tmp:
                preview(Path(tmp), lights, frame)
                svg = (
                    (Path(tmp) / "visor.svg")
                    .read_text()
                    .replace(Path(tmp).name, "RV32 · Parábola")
                )
                (folder / ("arriba.svg" if key else "visor.svg")).write_text(svg)
        print(mode, name, key, n, "8192 lámparas OK", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor", type=Path)
    parser.add_argument(
        "modo", choices=("precarga", "lectura", "lectura-rp", "normal", "redpiler")
    )
    parser.add_argument("parcela", type=Path, nargs="?")
    parser.add_argument("--original", action="store_true")
    parser.add_argument("--directorio", type=Path, default=HERE)
    a = parser.parse_args()
    if bool(a.parcela) != (a.modo in ("precarga", "lectura", "lectura-rp")):
        parser.error("precarga y lectura requieren una parcela")
    verify(a.motor, a.directorio, a.modo, a.parcela, a.original)
