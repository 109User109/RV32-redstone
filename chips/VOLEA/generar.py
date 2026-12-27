"""Montar Volea en el mismo sistema de la parcela 29."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from SISTEMA import generar as system

WORLD = (14852, 8, 4)


def generate(folder):
    board, keys, q, signs = system.build(folder / "volea.bin")
    for pt, lines in signs:
        x, y, z = pt
        if pt == (232, -113, 8):
            lines[:] = ["VOLEA", "A vs CPU", "B 2 jugadores", "START demo"]
        if (y, z) == (-112, 9):
            labels = {
                249: ("J1 • SUBIR", "Izquierda"),
                248: ("J1 • BAJAR", "Izquierda"),
                247: ("J2 • SUBIR", "Derecha"),
                246: ("J2 • BAJAR", "Derecha"),
                244: ("A", "J1 vs CPU"),
                243: ("B", "2 jugadores"),
                242: ("START", "Demo"),
            }
            if x in labels:
                lines[:] = [*labels[x], "Un clic", "↓"]
            elif x == 241:
                lines[:] = [lines[0], "Sin uso", "", ""]
    main = system.core.cpu.save(board, folder, "VOLEA", system.ORIGIN, keys, q, signs)
    print(main["caja"], main["ocupados"], flush=True)
    meta = dict(
        ancho=32,
        revision=1,
        origen=[0, 0, 0],
        origen_mundial=WORLD,
        paso=[v + 1 for v in main["caja"]],
        caras={k: "mando hacia +Z" for k in main["pines"]},
        programa="volea.bin",
        periodo=system.PERIOD,
        clk=75,
        **main,
        laboratorio={
            "pines": main["pines"],
            "sondas": {
                k: main["sondas"][k] for k in ("PC", "PH", "HALT", "CAUSE", "PIX")
            },
        },
    )
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
