"""Dos ramas de CLK en el panel de STATE, con las cargas de RF y STATE."""

import json
from generar import HERE, Clock, BUTTON, LEVER, LAMP, copy, oscillator, save
from EX.generar import macro
from IMM.laboratorio import label_entities

CLOCK_POS = (295, 12, 98)
WORLD = (3076, 8, 4)


def board(chip, folder, meta):
    previous = json.loads((HERE.parent / "STATE/pines.json").read_text())["laboratorio"]
    p = previous["pines"]
    m = Clock()
    m.blocks, _ = macro("STATE", "laboratorio")
    # Mantener el color de cada vía y el origen de la placa.
    for pos, b in list(m.blocks.items()):
        if "oak_sign" in b:
            del m.blocks[pos]
    for name in ("CLK", "CLK_RF"):
        x, y, z = p.pop(name)[0]
        del m.blocks[x, y, z]
    copy(m, chip, *CLOCK_POS)
    p.update(
        RUN=[(294, 13, 101)],
        STEP=[(294, 13, 105)],
        CLK=[(304, 13, 98)],
        entrada_RF=[(124, 5, 8)],
        entrada_STATE=[tuple(previous["puertos"]["CLK"][0])],
        PC=previous["puertos"]["PC"],
        B=previous["rf"]["B"],
    )
    m.put(*p["RUN"][0], LEVER)
    m.put(*p["STEP"][0], BUTTON)
    # Invertir el ramal corto de la palanca anterior para que indique CLK.
    m.shade = "lime_concrete"
    for x in (287, 301):
        del m.blocks[x, 13, 96]
        m.rep(x, 13, 96, "west")
    del m.blocks[286, 13, 105]
    m.rep(286, 13, 105, "south")
    m.put(286, 13, 106, LAMP)
    m.wire(304, 13, 97)
    # Ramas al este y al norte. Compensar siete ticks en el camino a STATE.
    for x in (315, 329):
        del m.blocks[x, 13, 96]
        m.rep(x, 13, 96, "east", 4)
    del m.blocks[343, 13, 96]
    m.rep(343, 13, 96, "east", 2)
    # Tres puentes de un bloque sobre RETIRE, RESET y EXEC_EN.
    m.wire(304, 14, 95)
    for z in (94, 92, 90):
        shade = m.blocks[303, 12, z]
        del m.blocks[303, 13, z]
        m.shade = shade
        m.rep(303, 13, z, "east")
        del m.blocks[304, 13, z]
        m.shade = "lime_concrete"
        m.rep(304, 14, z, "north")
        m.wire(304, 14, z - 1)
    m.line((304, 14, 88), (304, 14, 2), range(8, 87, 14))
    m.line((303, 14, 2), (148, 14, 2), range(0, 156, 14))
    for i in range(9):
        m.wire(147 - i, 13 - i, 2)
    m.line((138, 5, 2), (124, 5, 2), [1, 13])
    del m.blocks[124, 4, 7]
    m.line((124, 5, 3), (124, 5, 7), [4])
    for x in range(289, 295):
        for z in range(99, 110):
            if (x, 12, z) not in m.blocks:
                m.put(x, 12, z, "light_gray_concrete")
    for name in previous["inicial"]:
        for k in p[name]:
            m.blocks[tuple(k)] = LEVER
    meta["integracion"] = save(m, p, folder, "integracion")
    meta["integracion"]["origen_CLOCK"] = CLOCK_POS
    signs = []

    def sign(x, y, z, lines):
        m.put(x, y, z, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((x, y, z), lines))

    for n in ("TMP", "NEXT", "SD", "IR"):
        for i, (x, y, z) in enumerate(p[n]):
            if i % 4 == 0 or i in (2, 3):
                sign(x, y + 1, z, [f"{n}[{i}]", "", "", ""])
    for n in ("EXEC_EN", "RESET", "RETIRE", "RUN", "STEP"):
        x, y, z = p[n][0]
        sign(x - 1, y, z, [n, "", "", ""])
    sign(286, 14, 106, ["CLK", "Alto / bajo", "", ""])
    sign(290, 13, 107, ["JAL +12", "Pulso: STEP", "Serie: RUN", "Periodo 7,68 s"])
    initial = dict(previous["inicial"], EXEC_EN=1, RETIRE=1)
    for n, value in initial.items():
        for i, k in enumerate(p[n]):
            if value >> i & 1:
                m.blocks[tuple(k)] = LEVER.replace("false", "true")
    meta["laboratorio"] = save(m, p, folder, "laboratorio")
    meta["laboratorio"].update(
        inicial=initial, origen_mundial=WORLD, origen_CLOCK=CLOCK_POS
    )
    label_entities(folder / "laboratorio.schem", signs)


if __name__ == "__main__":
    meta = json.loads((HERE / "pines.json").read_text())
    board(oscillator(meta["semiperiodo"])[0], HERE, meta)
    (HERE / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(meta["laboratorio"]["caja"], meta["laboratorio"]["ocupados"])
