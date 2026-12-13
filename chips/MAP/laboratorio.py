"""Panel jugable del montaje MAP. Permite comparar el mismo SW a ROM y RAM."""

import json

from generar import HERE, LAMP, LEVER, Board  # isort: split

from montar import DX, DZ, build, column, row, translate  # isort: split

from IMM.laboratorio import label_entities

WORLD = (6660, 8, 4)
BUTTON = "stone_button[face=floor,facing=north,powered=false]"
INITIAL = {"F3": 2, "SD": 0x80FEFE81, "OP": 3}


def panel():
    src, meta = build()
    m = Board()
    m.blocks = {(x - DX, y, z - DZ): v for (x, y, z), v in src.blocks.items()}
    p = meta["pines"]
    signs = []

    def sign(x, y, z, *lines):
        m.put(x, y, z, "oak_sign[rotation=0,waterlogged=false]")
        signs.append((translate((x, y, z)), list(lines)))

    def move(n, i, x, y, z, block):
        u, v, w = p[n][i]
        old = m.blocks.pop((u - DX, v, w - DZ))
        assert old == LEVER
        del m.blocks[u - DX, v - 1, w - DZ]
        m.on(x, y, z, block)
        p[n][i] = translate((x, y, z))

    m.shade = "red_concrete"
    move("CLK", 0, -82, 6, 167, BUTTON)
    p["STEP"] = p.pop("CLK")
    column(m, -82, 6, 168, 175)
    m.wire(-82, 6, 176)
    row(m, -81, 9, 6, 176)
    for i in range(5):
        m.wire(10, 6 - min(i, 2), 176 - i)
    m.rep(10, 4, 171, "north")
    move("RESET", 0, -85, 6, 167, LEVER)
    m.rep(-85, 6, 166, "north")
    m.wire(-85, 6, 165)
    row(m, -86, -131, 6, 165)
    m.wire(-132, 6, 165)
    column(m, -132, 6, 164, 74)
    m.wire(-132, 6, 73)
    row(m, -131, -41, 6, 73)
    m.wire(-40, 6, 73)
    column(m, -40, 6, 74, 77)
    m.shade = "lime_concrete"
    move("TMP", 16, -79, 6, 167, LEVER)
    m.rep(-79, 6, 166, "north")
    m.wire(-79, 6, 165)
    row(m, -78, -51, 6, 165)
    m.shaft(-50, 6, 165, 18, True)
    column(m, -50, 18, 164, -51)
    m.wire(-50, 18, -52)
    row(m, -49, 149, 18, -52)
    m.shaft(150, 18, -52, 34, True)
    column(m, 150, 34, -51, -1)
    for key, value in INITIAL.items():
        for i, (x, y, z) in enumerate(p[key]):
            if value >> i & 1:
                assert m.blocks[x - DX, y, z - DZ] == LEVER
                m.blocks[x - DX, y, z - DZ] = LEVER.replace("false", "true")
    # Una única fila a la vista. Los recorridos más largos doblan al final.
    lamps = [
        ("PH", 0, -93, 161),
        ("PH", 1, -90, 159),
        ("RETIRE", 0, -87, 157),
        ("HALT", 0, -84, 0),
        ("CAUSE", 0, -80, 0),
        ("CAUSE", 1, -78, 157),
        ("CAUSE", 2, -76, 159),
        ("CAUSE", 3, -74, 161),
    ]
    p["PH"] = [None, None]
    for n, i, tx, turn in lamps:
        x = meta["sondas"][n][i][0] - DX
        if n != "PH":
            old = m.blocks.pop((x, 2, 155))
            assert old == LAMP
            m.shaft(x, 2, 155, 6, True)
        if turn:
            if turn > 157:
                column(m, x, 6, 156, turn - 1)
            else:
                m.rep(x, 6, 156, "south")
            m.wire(x, 6, turn)
            step = 1 if tx > x else -1
            if abs(x - tx) > 2:
                row(m, x + step, tx - step, 6, turn)
            else:
                m.rep(x + step, 6, turn, "west")
            m.wire(tx, 6, turn)
            if turn < 161:
                column(m, tx, 6, turn + 1, 162)
            else:
                m.rep(tx, 6, 162, "south")
        else:
            column(m, x, 6, 156, 162)
        m.put(tx, 6, 163, LAMP)
        p[n][i] = translate((tx, 6, 163))
        sign(tx, 7, 163, "", f"{n}[{i}]" if n in ("PH", "CAUSE") else n, "", "")
    for x in range(-95, -71):
        for z in range(166, 173):
            if (x, 5, z) not in m.blocks:
                m.put(x, 5, z, "light_gray_concrete")
    sign(-86, 6, 167, "RESET", "Subir y pulsar", "STEP una vez", "Luego bajar")
    sign(-83, 6, 167, "STEP", "Un flanco", "Esperar 8 s", "entre pasos")
    sign(-80, 6, 167, "TMP[16]", "0 = ROM", "1 = RAM", "Elegir al inicio")
    sign(-90, 6, 167, "SW 0x80FEFE81", "Tres pasos", "ROM: CAUSE 7", "RAM: escritura")
    out = Board()
    for pt, b in m.blocks.items():
        out.put(*translate(pt), b)
    path = HERE / "laboratorio.schem"
    meta.update(
        caja=out.save(path),
        ocupados=len(out.blocks),
        origen_mundial=WORLD,
        inicial=INITIAL,
    )
    label_entities(path, signs)
    info = json.loads((HERE / "pines.json").read_text())
    info["laboratorio"] = meta
    (HERE / "pines.json").write_text(json.dumps(info, indent=2) + "\n")
    print(meta["caja"], len(out.blocks))


if __name__ == "__main__":
    panel()
