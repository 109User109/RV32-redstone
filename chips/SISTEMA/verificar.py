"""Ejecutar la ROM sin intervención sobre los buses. Solo se accionan RUN y PAD."""

import argparse
import json
from pathlib import Path

from generar import HERE  # isort: split

from SISTEMA.programas import MASCARA, PRUEBA
from TILE.pruebas_frente import Bench

DELAY = 75
START = 155
ALL = 0xFFFFFFFF
CLOCKS = ("CLK", "entrada_CTRL", "entrada_RF", "entrada_STATE", "RAM_CLK", "V_CLK")


def sample(t, step, **fields):
    for k, v in fields.items():
        t.sample(t.probes[k], (step, k), v)


def pressure(t, period):
    # Se escribe primero en el último píxel, luego en la frontera entre paneles.
    stores = {
        9: (63, 15, ALL),
        15: (63, 8, 0),
        42: (14, 15, MASCARA),
        48: (15, 15, 1),
        51: (16, 15, MASCARA),
    }
    loads = {
        12: (3, ALL),
        18: (4, 0xFFFFFF),
        24: (6, 0xA5),
        33: (8, ALL),
        36: (3, 0xFFFFFF),
        54: (3, MASCARA),
        57: (4, 1),
        60: (5, MASCARA),
    }
    frame = 0
    t.tick(1600)
    sample(t, 0, PC=0, PH=0, PIX=0)
    t.drive("BOTONES", 0xA5)
    t.drive("RUN", 1)
    # El primer CLK sube a los 155 ticks. En cada vuelta se miden los cinco receptores.
    t.tick(START - 1)
    for n in range(1, 63):
        for i in range(period):
            t.tick(1)
            for k in CLOCKS:
                t.sample(t.probes[k], k, None)
            if abs(i - DELAY) <= 24:
                sample(t, (n, i), V_WE=int(n in stores), RAM_WE=int(n == 30))
                if n in stores:
                    a, be, wd = stores[n]
                    sample(
                        t,
                        (n, i),
                        V_AW=a,
                        V_BE=be,
                        V_WD=wd,
                        MAP_RWORD=(ALL if n == 15 else 0),
                    )
                if n in loads:
                    _, data = loads[n]
                    sample(t, (n, i), WD=data, MAP_RWORD=data)
                    if n not in (24, 33):
                        sample(t, (n, i), V_Q=data, MAP_VID_Q=data)
        sample(
            t,
            n,
            PC=4 * (n // 3),
            PH=n % 3 if n < 62 else 3,
            HALT=int(n == 62),
            IR=PRUEBA[(n - 1) // 3],
            MAP_KEYS=0xA5,
        )
        if n in stores:
            a, be, wd = stores[n]
            mask = sum(255 << (8 * j) for j in range(4) if be >> j & 1)
            frame = (frame & ~(mask << (32 * a))) | ((wd & mask) << (32 * a))
        if n in stores or n in (30, 62):
            sample(t, n, PIX=frame)
        if n in loads:
            reg, v = loads[n]
            sample(t, n, **{f"x{reg}": v})
    sample(t, 62, CAUSE=3)
    traces = t.run()
    for k in CLOCKS:
        start = 0 if k == "CLK" else DELAY
        want = [int(start <= i < start + period // 2) for i in range(period)] * 62
        assert traces[k] == want, (
            k,
            next(j for j, v in enumerate(traces[k]) if v != want[j]),
        )
    print("62 flancos, cinco destinos, ±24 ticks, RAM, VRAM, PAD y EBREAK OK")


def cancel(t, period):
    t.tick(1600)
    t.drive("RUN", 1)
    t.tick(7 * period + 330)
    t.drive("RUN", 0)
    t.tick(1600)
    sample(t, 8, PC=8, PH=2, V_WE=1, V_BE=15, V_AW=63, V_WD=ALL, PIX=0)
    t.drive("RESET", 1)
    t.tick(600)
    sample(t, "cancelar", V_WE=0, RAM_WE=0, STORE=0)
    x, y, z = t.pins["STEP"][0]
    t.lines.append(f"press {x} {y} {z} 1")
    t.tick(1200)
    t.drive("RESET", 0)
    t.tick(900)
    sample(t, 9, PC=0, PH=0, PIX=0, RAM_WE=0, V_WE=0, CLK=0)
    t.run()
    print("RESET durante SW en vídeo OK")


def cursor(t, mode, period):
    t.tick(1600)
    if mode != "lectura":
        sample(t, "inicio", PIX=0, PC=0, PH=0)
        t.drive("RUN", 1)
        t.tick(17 * period + 330)
        t.drive("RUN", 0)
        t.tick(2200)
    sample(t, "precarga", PIX=1, PC=24, PH=0, CLK=0, V_WE=0, x4=1)
    if mode != "precarga":
        # Desde PC=24, LW recibe PAD y la siguiente SW tarda 21 flancos.
        t.drive("BOTONES", 1)
        t.tick(260)
        sample(t, "avance", MAP_KEYS=1)
        t.drive("RUN", 1)
        t.tick(3 * period)
        sample(t, "leer", x5=1)
        t.drive("BOTONES", 2)
        t.tick(18 * period)
        sample(t, "mover", PIX=2, PC=24, PH=0, x3=1, x4=2)
        t.tick(3 * period)
        sample(t, "otra tecla", x5=2, MAP_KEYS=2)
        t.tick(17 * period + 330)
        t.drive("RUN", 0)
        t.drive("BOTONES", 0)
        t.tick(2200)
        sample(t, "mantener", PIX=2, PC=24, PH=0, CLK=0, x3=1, x4=2, MAP_KEYS=0)
    t.run()
    print("Precarga OK" if mode == "precarga" else "Cursor, avance y retención OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("motor", type=Path)
    ap.add_argument("modo", choices=("normal", "redpiler", "precarga", "lectura"))
    ap.add_argument("archivo", type=Path, nargs="?")
    ap.add_argument("--directorio", type=Path, default=HERE)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--bordes", action="store_true")
    group.add_argument("--reset", action="store_true")
    a = ap.parse_args()
    plot = a.modo in ("precarga", "lectura")
    if plot != bool(a.archivo) or (plot and (a.bordes or a.reset)):
        ap.error("precarga y lectura requieren una parcela y la ROM de cursor")
    t = Bench(a.motor, a.directorio, a.modo, "laboratorio")
    period = json.loads((a.directorio / "pines.json").read_text())["periodo"]
    if a.reset:
        cancel(t, period)
    elif a.bordes:
        pressure(t, period)
    else:
        t.command[1] = a.directorio / "SISTEMA.schem"
        if a.modo == "lectura":
            t.command[1] = a.archivo
        if a.modo == "precarga":
            t.command.append(a.archivo)
        if plot:
            t.command.extend(["4", "8", "4"])
        cursor(t, a.modo, period)
