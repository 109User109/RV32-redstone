"""Mandos junto a las luces de fase, sin modificar la salida de CLOCK."""

import json
from copy import deepcopy

from generar import HERE, LEVER  # isort: split

from IMM.laboratorio import label_entities

from montar import WORLD, build, route

INITIAL = {
    "FETCH_OK": 1,
    "IR_IN": 0x00C0006F,
    "IR_IMM": 0x00C0006F,
    "OP": 5,
    "OP_IMM": 5,
}


def panel():
    m, base, meta = build()
    p = deepcopy(base)
    m.shade = "purple_concrete"
    signs = []

    def sign(x, y, z, lines):
        m.put(x, y, z, "oak_sign[rotation=0,waterlogged=false]")
        signs.append(((x, y, z), lines))

    for x in range(289, 295):
        for z in range(99, 110):
            if m.blocks.get((x, 12, z)) == "light_gray_concrete":
                del m.blocks[x, 12, z]
    # Dos rutas anidadas por debajo del CLK, lejos de la matriz de CTRL.
    for name, row, col in (("STEP", 92, 289), ("RUN", 94, 292)):
        x, y, z = p[name][0]
        device = m.blocks.pop((x, y, z))
        m.blocks.pop((x, y - 1, z), None)
        route(
            m,
            (320, 13, row),
            (317, 13, row),
            (313, 9, row),
            (col, 9, row),
            (col, 9, 96),
            (col, 13, 100),
            (col, 13, z),
            (x + 1, 13, z),
        )
        p[name] = [(320, 13, row)]
        m.on(320, 13, row, device)
        sign(321, 13, row, [name, "", "", ""])
    for x in range(315, 327):
        for z in range(90, 96):
            if (x, 12, z) not in m.blocks and (x, 11, z) not in m.blocks:
                m.put(x, 12, z, "light_gray_concrete")
    for k in ("RF_WE", "STORE", "PH", "RETIRE", "EXEC_EN", "FETCH_EN", "HALT", "CAUSE"):
        for i, (x, y, z) in enumerate(p[k]):
            label = k if len(p[k]) == 1 else f"{k}[{i}]"
            sign(x, y + 1, z, [label, "", "", ""])
    for key in ("FETCH_OK", "BAD", "SYS", "ALIGN_ERR", "MAP_ERR", "OP", "RESET"):
        for i, (x, y, z) in enumerate(p[key]):
            m.put(x, 16, z - 1, "light_gray_concrete")
            sign(x, 17, z - 1, [key if len(p[key]) == 1 else f"{key}[{i}]", "", "", ""])
    for key in ("TMP", "NEXT", "SD", "IR"):
        for i, (x, y, z) in enumerate(p[key]):
            if i % 4 == 0 or i in (2, 3):
                sign(x, y + 1, z, [f"{key}[{i}]", "", "", ""])
    sign(325, 13, 92, ["JAL x0, +12", "00 FETCH", "01 EXEC", "10 COMMIT"])
    sign(325, 13, 94, ["11 HALT", "RESET + STEP", "8 s / pulso", "3 por salto"])
    for name, value in INITIAL.items():
        for i, pt in enumerate(p[name]):
            if value >> i & 1:
                assert m.blocks[tuple(pt)] == LEVER
                m.blocks[tuple(pt)] = LEVER.replace("false", "true")
    path = HERE / "laboratorio.schem"
    meta["laboratorio"] = dict(
        meta["integracion"],
        pines=p,
        caja=m.save(path),
        ocupados=len(m.blocks),
        inicial=INITIAL,
        origen_mundial=WORLD,
    )
    label_entities(path, signs)
    (HERE / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(meta["laboratorio"]["caja"], len(m.blocks))


if __name__ == "__main__":
    panel()
