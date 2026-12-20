"""Montar Snake en el mismo sistema de la parcela 25."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from SISTEMA import generar as system

WORLD = (12804, 8, 4)


def generate(folder):
    board, keys, q, signs = system.build(folder / "snake.bin")
    for pt, lines in signs:
        x, y, z = pt
        if pt == (232, -113, 8):
            lines[:] = ["SNAKE", "20 frutas", "X = choque", "A reinicia"]
        if (y, z) == (-112, 9) and 246 <= x <= 249:
            lines[1:3] = ["Un clic", "para girar"]
        if pt == (244, -112, 9):
            lines[:] = ["A", "Reiniciar", "Un clic", "↓"]
    main = system.core.cpu.save(board, folder, "SNAKE", system.ORIGIN, keys, q, signs)
    print(main["caja"], main["ocupados"], flush=True)
    meta = dict(
        ancho=32,
        revision=1,
        origen=[0, 0, 0],
        origen_mundial=WORLD,
        paso=[v + 1 for v in main["caja"]],
        caras={k: "mando hacia +Z" for k in main["pines"]},
        programa="snake.bin",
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
