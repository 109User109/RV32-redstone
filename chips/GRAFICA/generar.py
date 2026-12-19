"""Reutilizar el cableado de SISTEMA y cambiar la ROM y la cartelería."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from SISTEMA import generar as system

WORLD = (12804, 8, 4)


def board(folder, name, program):
    m, keys, q, signs = system.build(folder / program)
    for pt, lines in signs:
        if pt == (232, -113, 8):
            lines[:] = ["Izquierda", "sube 4 filas", "Apagala", "para bajar"]
    info = system.core.cpu.save(m, folder, name, system.ORIGIN, keys, q, signs)
    info.update(programa=program, periodo=system.PERIOD, clk=75)
    print(name, info["caja"], info["ocupados"], flush=True)
    return info


def generate(folder):
    main = board(folder, "GRAFICA", "grafica_filas.bin")
    lab = board(folder, "laboratorio", "grafica.bin")
    assert main["pines"] == lab["pines"] and main["sondas"] == lab["sondas"]
    meta = dict(
        ancho=32,
        revision=1,
        origen=[0, 0, 0],
        origen_mundial=WORLD,
        paso=[v + 1 for v in main["caja"]],
        caras={k: "mando hacia +Z" for k in main["pines"]},
        **main,
        laboratorio=lab,
    )
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
