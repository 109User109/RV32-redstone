"""Panel de JAL y tres puentes de repetidor en el retorno a STATE."""

from copy import deepcopy
import json
from montar import build
from generar import HERE, LEVER
from IMM.laboratorio import label_entities

ORIGIN = (5124, 8, 4)
INITIAL = {"IR_IMM": 0x00C000EF, "IR_IN": 0x00C000EF, "OP_IMM": 5, "OP": 5}


def panel(m, meta):
    lab = deepcopy(meta["integracion"])
    p = lab["pines"]
    signs = []

    def sign(x, y, z, lines):
        m.put(x, y, z, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((x, y, z), lines))

    for n, v in INITIAL.items():
        for bit, k in enumerate(p[n]):
            if v >> bit & 1:
                m.blocks[tuple(k)] = LEVER.replace("powered=false", "powered=true")
    colors = {
        "EXEC_EN": "yellow_concrete",
        "RETIRE": "light_blue_concrete",
        "RESET": "red_concrete",
        "CLK": "lime_concrete",
    }
    for j, (name, h, turn) in enumerate(
        [("EXEC_EN", 11, 139), ("RESET", 7, 143), ("RETIRE", 8, 141), ("CLK", 8, 139)]
    ):
        m.support = colors[name]
        x, y, z = p[name][0]
        del m.blocks[x, y, z]
        del m.blocks[x, y - 1, z]
        col = 436 - 4 * j
        start = 274 + 4 * j
        row = 90 + 2 * j
        p[name] = [(start, 13, 106)]
        m.on(start, 13, 106, LEVER)
        sign(start - 1, 13, 106, [name, "", "", ""])
        m.line((start, 13, 105), (start, 13, row), [0])
        m.line((start + 1, 13, row), (col - 1, 13, row), range(0, col - start - 1, 14))
        m.line((col, 13, row), (col, 13, 114), [1, 14, 113 - row])
        # Un descanso antes y después de la escalera.
        for i in range(1, 8):
            m.wire(col, max(h, 13 - i), 114 + i)
        m.line((col, h, 122), (col, h, turn), [0, 13])
    m.support = colors["EXEC_EN"]
    m.line((435, 11, 139), (408, 11, 139), [0, 14])
    m.rep(408, 11, 138, "north")
    # Eje inferior de RESET. Dos inyecciones en los soportes de RETIRE y CLK.
    m.support = colors["RESET"]
    m.line((431, 7, 143), (414, 7, 143), [0, 13])
    for z in (142, 140, 138):
        m.rep(414, 7, z, "north")
    # RETIRE cruza RESET por arriba y CLK por abajo.
    m.support = colors["RETIRE"]
    m.line((427, 8, 141), (409, 8, 141), [0, 13])
    m.wire(408, 7, 141)
    m.rep(408, 7, 140, "north")
    m.rep(408, 7, 138, "north")
    # CLK conserva el nivel hasta después de los dos cruces.
    m.support = colors["CLK"]
    m.line((423, 8, 139), (403, 8, 139), [0, 9, 15])
    m.wire(402, 7, 139)
    m.rep(402, 7, 138, "north")
    for x in range(269, 295):
        for z in range(100, 109):
            if (x, 12, z) not in m.blocks:
                m.put(x, 12, z, "light_gray_concrete")
    for n in ("TMP", "NEXT", "SD", "IR"):
        for i, (x, y, z) in enumerate(p[n]):
            if i % 4 == 0 or i in (2, 3):
                sign(x, y + 1, z, [f"{n}[{i}]", "", "", ""])
    sign(290, 13, 106, ["JAL +12", "EXEC + CLK", "Bajar ambos", "RETIRE + CLK"])
    path = HERE / "laboratorio.schem"
    lab.update(
        caja=m.save(path),
        ocupados=len(m.blocks),
        origen_mundial=ORIGIN,
        inicial=INITIAL,
    )
    label_entities(path, signs)
    meta["laboratorio"] = lab
    (HERE / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(lab["caja"], lab["ocupados"])


if __name__ == "__main__":
    panel(*build())
