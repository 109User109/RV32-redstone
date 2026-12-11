"""Cruce digital con repetidores. Construye uno o varios buses perpendiculares."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from REG.generar import LAMP, LEVER
from ROM256.sponge import Mundo


def buses(m, ancho, origen=(0, 0, 0), panel=False):
    """Devuelve conectores por bit; X avanza al este y Z al sur."""
    ox, oy, oz = origen
    first = 3
    last = first + 2 * (ancho - 1)
    end = last + 3
    pins = {p: [] for p in ("X_IN", "Z_IN", "X_OUT", "Z_OUT")}

    def put(x, y, z, block):
        m.put(ox + x, oy + y, oz + z, block)

    def rep(facing):
        return f"repeater[delay=1,facing={facing},locked=false,powered=false]"

    axes = range(first, last + 1, 2)
    for pos in axes:
        for t in range(end + 1):
            # La línea baja inyecta en el soporte del repetidor superior.
            put(pos, 0, t, "red_concrete")
            lower = "wire"
            if t in axes:
                lower = "lime_concrete"
            elif t + 1 in axes:
                lower = rep("north")
            put(pos, 1, t, lower)
            put(t, 1, pos, "lime_concrete")
            put(t, 2, pos, rep("west") if t in axes else "wire")
        for axis, x, y, z, out in (
            ("X_IN", 0, 2, pos, False),
            ("X_OUT", end, 2, pos, True),
            ("Z_IN", pos, 1, 0, False),
            ("Z_OUT", pos, 1, end, True),
        ):
            pins[axis].append((ox + x, oy + y, oz + z))
            if panel:
                # Reemplaza únicamente el último polvo por la carga o el mando.
                m.blocks[ox + x, oy + y, oz + z] = LAMP if out else LEVER
    return pins


def generar(folder):
    folder.mkdir(parents=True, exist_ok=True)
    info = {}
    for width in (1, 4, 32):
        for panel in (False, True):
            m = Mundo()
            name = f"cruce{width}" + ("_ensayo" if panel else "")
            pins = buses(m, width, panel=panel)
            info[name] = dict(
                caja=m.save(folder / (name + ".schem")),
                pines=pins,
                ocupados=len(m.blocks),
            )
    m = Mundo()
    small = buses(m, 1, panel=True)
    four = buses(m, 4, (13, 0, 0), panel=True)
    info["laboratorio"] = dict(
        caja=m.save(folder / "laboratorio.schem"),
        uno=small,
        cuatro=four,
        origen_mundial=[1552, 8, 32],
    )
    (folder / "pines.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    generar(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
