"""Panel visible de la placa, con una palanca para pasar de AW 63 a 64."""

import json
import sys
from copy import deepcopy
from pathlib import Path

from generar import HERE, LEVER, Board, wall  # isort: split

from EX.generar import macro
from IMM.laboratorio import label_entities
from MAP.montar import column
from ROM.laboratorio import screen


def panel(folder):
    path = folder / "pines.json"
    meta = json.loads(path.read_text())
    info = deepcopy(meta["integracion"])
    m = Board()
    m.blocks, _ = macro(str(folder.resolve()), "integracion")
    signs = []

    def sign(x, y, z, *lines):
        m.put(x, y, z, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((x, y, z), list(lines)))

    screen(m, info, sign)
    pins = info["pines"]
    # TMP[8] directo y los seis bits inferiores de palabra invertidos.
    xs = []
    for i in range(2, 9):
        pt = tuple(pins["TMP"][i])
        x, y, z = pt
        xs.append(x)
        assert (y, z) == (34, 55)
        old = m.blocks.pop(pt)
        assert old == LEVER
        del m.blocks[x, y - 1, z]
        pins["TMP"][i] = None
    pins["CRUCE"] = [(84, 36, 7)]
    m.shade = "yellow_concrete"
    m.on(*pins["CRUCE"][0], LEVER)
    column(m, 84, 36, 8, 21)
    m.wire(84, 36, 22)
    for x in range(85, xs[-1] + 1):
        if x % 12 == 3:
            m.rep(x, 36, 22, "east")
        else:
            m.wire(x, 36, 22)
    for x in xs[:-1]:
        wall(m, x, 35, 23, "south")
        m.wire(x, 34, 23)
        column(m, x, 34, 24, 55)
    x = xs[-1]
    m.rep(x, 36, 23, "south")
    for d in range(4):
        m.wire(x, 36 - min(d, 2), 24 + d)
    column(m, x, 34, 28, 55)
    for i in range(74, 96):
        for z in range(1, 8):
            if (i, 35, z) not in m.blocks:
                m.put(i, 35, z, "light_gray_concrete")
    sign(78, 36, 7, "RAM", "Fila 0 abajo", "LSB izquierda", "Lectura LW")
    sign(85, 36, 7, "Cruce", "0  0x100FC", "1  0x10100", "Esperar 6 s")
    sign(91, 36, 7, "Precarga", "0  AA55AA55", "1  55AA55AA", "WE apagado")
    out = folder / "laboratorio.schem"
    info.update(caja=m.save(out), ocupados=len(m.blocks), origen_mundial=[7684, 8, 4])
    label_entities(out, signs)
    meta["laboratorio"] = info
    path.write_text(json.dumps(meta, indent=2) + "\n")
    print(info["caja"], info["ocupados"])


if __name__ == "__main__":
    panel(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
