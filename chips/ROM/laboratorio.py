"""Lectura visible a ambos lados de una frontera de bancos, a través de MAP y LANE."""

import json
import sys
from copy import deepcopy
from pathlib import Path

if __package__:
    from .generar import HERE, LAMP, LEVER, wall
else:
    from generar import HERE, LAMP, LEVER, wall  # isort: split

from MAP.montar import Board, column  # isort: split

from EX.generar import macro
from IMM.laboratorio import label_entities

WORLD = (7172, 8, 4)


def screen(m, info, sign):
    for i, (x, h, z) in enumerate(info["sondas"]["LD"]):
        j, k = divmod(i, 8)
        target = 36 + 4 * j
        col = 92 - 2 * k
        for pos in ((x - 1, h, z), (x - 1, h - 1, z), (x - 2, h, z)):
            del m.blocks[pos]
        m.shade = ("light_blue_concrete", "cyan_concrete")[j % 2]
        m.line((x - 1, h, z), (col, h, z), [0, 12, x - col - 2])
        for zz in range(z - 1, 27, -1):
            if zz in (28, 39, 50, 61, 72) or (zz > 72 and (zz - 72) % 12 == 0):
                m.rep(col, h, zz, "north")
            else:
                if 29 <= zz <= 70 and (70 - zz) % 11 < 8:
                    h += (target > h) - (target < h)
                m.wire(col, h, zz)
        assert h == target
        m.put(col, h, 27, LAMP)
        sign(col, h + 1, 27, "", f"Q[{i}]", "", "")
        info["pines"]["LD"][i] = (col, h, 27)
    for x in range(77, 94):
        for y in range(35, 50):
            if (x, y, 27) not in m.blocks:
                m.put(x, y, 27, "gray_concrete" if y % 4 != 3 else "black_concrete")


def controls(m, info, sign, width):
    # Con cruce=0, PC[9:2] son unos. Con cruce=1, PC[10] es el único uno de ese grupo.
    pins = info["pines"]
    for i in range(2, 10 + width):
        pt = tuple(pins["PC"][i])
        old = m.blocks.pop(pt)
        assert old == LEVER
        del m.blocks[pt[0], pt[1] - 1, pt[2]]
        pins["PC"][i] = None
    pins["CRUCE"] = []
    for j in range(width):
        m.shade = "yellow_concrete" if j == 0 else "lime_concrete"
        x = 78 + 4 * j
        z = 22 - 3 * j
        tx, y, tz = info["sondas"]["ADDR"][10 + j]
        assert (y, tz) == (26, 56)
        pins["CRUCE"].append((x, 36, 7))
        m.on(x, 36, 7, LEVER)
        if j == 0:
            sign(x + 1, 36, 7, "Cruce", "0  0x03FC", "1  0x0400", "Esperar 4 s")
        else:
            sign(x + 1, 36, 7, "Sumar", f"{1 << j} KiB", f"PC[{10 + j}]", "")
        column(m, x, 36, 8, z - 1)
        m.wire(x, 36, z)
        for xx in range(x + 1, tx + 1):
            if xx % 12 == 3 and xx != tx:
                m.rep(xx, 36, z, "east")
            else:
                m.wire(xx, 36, z)
        m.rep(tx, 36, z + 1, "south")
        for d in range(4):
            m.wire(tx, 36 - min(d, 2), z + 2 + d)
        column(m, tx, 34, z + 6, 55)
        if not j:
            for i in range(2, 10):
                col = info["sondas"]["ADDR"][i][0]
                wall(m, col, 35, z + 1, "south")
                m.wire(col, 34, z + 1)
                column(m, col, 34, z + 2, 55)
    for n in ("F3", "OP"):
        point = tuple(pins[n][1])
        assert m.blocks[point] == LEVER
        m.blocks[point] = LEVER.replace("false", "true")
    info["inicial"] = {"F3": 2, "OP": 2, "CRUCE": 0}
    for x in range(74, 96):
        for z in range(1, 8):
            if (x, 35, z) not in m.blocks:
                m.put(x, 35, z, "light_gray_concrete")
    sign(75, 36, 7, "ROM + MAP", "Fila 0 abajo", "LSB izquierda", "F3 = LW")


def panel(folder):
    path = folder / "pines.json"
    meta = json.loads(path.read_text())
    info = deepcopy(meta["integracion"])
    width = meta["bancos"].bit_length() - 1
    if not width:
        raise ValueError("El panel requiere dos bancos como mínimo")
    m = Board()
    m.blocks, _ = macro(str(folder.resolve()), "integracion")
    signs = []

    def sign(x, y, z, *lines):
        m.put(x, y, z, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((x, y, z), list(lines)))

    screen(m, info, sign)
    controls(m, info, sign, width)
    if meta["imagen_de_prueba"]:
        sign(94, 36, 7, "Bancos 0 y 1", "Apagar sumas", "0  89ABCDEF", "1  FEDCBA98")
    else:
        sign(94, 36, 7, "Bancos 0 y 1", "Apagar sumas", "SHA-256", meta["sha256"][:12])
    out = folder / "laboratorio.schem"
    info.update(caja=m.save(out), ocupados=len(m.blocks), origen_mundial=WORLD)
    label_entities(out, signs)
    meta["laboratorio"] = info
    path.write_text(json.dumps(meta, indent=2) + "\n")
    print(folder, info["caja"], info["ocupados"])


if __name__ == "__main__":
    panel(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
