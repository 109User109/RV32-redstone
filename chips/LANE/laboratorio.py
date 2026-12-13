"""Presenta los 32 bits de LD en cuatro filas junto al selector de tamaño."""

import json

from generar import HERE, LAMP, LEVER
from montar import build

# isort: split
from IMM.laboratorio import label_entities
from LANE.verificar import WORD

WORLD = (6148, 8, 4)
INITIAL = {"SD": WORD, "OFF": 3}


def display(m, p, probes, sign):
    # Las ocho columnas doblan al norte en orden y convergen a paso 4 en Y.
    for i, (x, y, z) in enumerate(probes["LD"]):
        j, k = divmod(i, 8)
        for pos in [(x - 2, y, z), (x - 1, y, z), (x - 1, y - 1, z)]:
            del m.blocks[pos]
        m.shade = ("cyan_concrete", "blue_concrete")[j % 2]
        col = 20 - 2 * k
        height = 13 + 4 * j
        m.line((x - 1, y, z), (col, y, z), [0, 12, x - col - 2])
        for zz in range(z - 1, 22, -1):
            if zz in (67, 56, 45, 34, 23) or (zz > 67 and (zz - 67) % 12 == 0):
                m.rep(col, y, zz, "north")
            else:
                if 24 <= zz <= 65 and (65 - zz) % 11 < 8:
                    y += (height > y) - (height < y)
                m.wire(col, y, zz)
        assert y == height
        m.put(col, y, 22, LAMP)
        p["LD"][i] = (col, y, 22)
        sign(col, y + 1, 22, [f"LD[{i}]", "", "", ""])
    for x in range(5, 22):
        for y in range(12, 27):
            if (x, y, 22) not in m.blocks:
                m.put(x, y, 22, "gray_concrete" if y % 4 else "black_concrete")


def panel():
    m, fixture, meta = build(HERE, 24, 20)
    p = fixture["pines"]
    signs = []

    def sign(x, y, z, text):
        m.put(x, y, z, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((x, y, z), text))

    display(m, p, fixture["sondas"], sign)
    for x in range(3, 23):
        for z in range(1, 8):
            m.put(x, 12, z, "light_gray_concrete")
    for j, (key, i) in enumerate(
        (("OFF", 0), ("OFF", 1), ("F3", 0), ("F3", 1), ("F3", 2))
    ):
        tx, ty, tz = p[key][i]
        del m.blocks[tx, ty, tz]
        del m.blocks[tx, ty - 1, tz]
        x = 6 + 3 * j
        row = 17 - 2 * j
        m.shade = "yellow_concrete" if key == "OFF" else "lime_concrete"
        m.put(x, 13, 7, LEVER)
        p[key][i] = (x, 13, 7)
        sign(
            x + 1,
            13,
            7,
            [key + "[" + str(i) + "]", "" if j != 4 else "Sin signo", "", ""],
        )
        m.line((x, 13, 8), (x, 13, row), [0])
        m.line((x + 1, 13, row), (25, 13, row), [*range(0, 23 - x, 10), 23 - x])
        for a in range(1, 9):
            m.wire(25 + a, 13 - a, row)
        m.line((34, 5, row), (tx, 5, row), range(0, tx - 34, 12))
        m.line((tx, 5, row + 1), (tx, 5, tz), [0, tz - row - 1])
    sign(4, 13, 7, ["RAM64 + LANE", "OFF = 3", "F3[2] = 0: LB", "F3[2] = 1: LBU"])
    sign(21, 13, 7, ["LD de abajo", "hacia arriba", "byte 0 a 3", "LSB izquierda"])
    for name, val in INITIAL.items():
        for bit, pt in enumerate(p[name]):
            if val >> bit & 1:
                assert m.blocks[pt] == LEVER
                m.blocks[pt] = LEVER.replace("false", "true")
    path = HERE / "laboratorio.schem"
    fixture.update(
        caja=m.save(path), ocupados=len(m.blocks), origen_mundial=WORLD, inicial=INITIAL
    )
    label_entities(path, signs)
    meta["laboratorio"] = fixture
    (HERE / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(fixture["caja"], len(m.blocks))


if __name__ == "__main__":
    panel()
