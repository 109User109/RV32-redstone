"""Banco visible más rápido, independiente de la placa lenta."""

import json
from generar import HERE, Clock, copy, oscillator, save
from contadores import counters
from IMM.laboratorio import label_entities


def demo(folder, meta):
    chip, settings = oscillator(40)
    b, p = counters(chip, True)
    m = Clock()
    copy(m, b, 9, 0, 0)
    p = {n: [(x + 9, y, z) for x, y, z in points] for n, points in p.items()}
    signs = []

    def sign(x, y, z, txt):
        m.put(x, y, z, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((x, y, z), [txt, "", "", ""]))

    for x in range(10):
        for z in range(21, 34):
            if (x, 2, z) not in m.blocks:
                m.put(x, 2, z, "light_gray_concrete")
    for key in ("STEP", "RUN"):
        x, y, z = p[key][0]
        sign(x - 1, y, z, key)
    sign(4, 3, 30, "80 ticks")
    for key in ("cerca", "lejos"):
        x, y, z = p[key][0]
        # Las lámparas a la salida de Q ya son parte del retorno del contador.
        for i in range(12):
            a, _, _ = p[key][i]
            m.put(a, 0, z + 1, "light_gray_concrete")
        m.put(x - 3, 0, z + 1, "light_gray_concrete")
        sign(x - 3, 1, z + 1, key.upper())
    meta["demo"] = save(m, p, folder, "demo")
    meta["demo"].update(
        origen_mundial=(3694, 8, 100),
        semiperiodo=40,
        ajustes_xyz_ticks=settings,
        origen_CLOCK=(10, 2, 22),
    )
    label_entities(folder / "demo.schem", signs)


if __name__ == "__main__":
    meta = json.loads((HERE / "pines.json").read_text())
    demo(HERE, meta)
    (HERE / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
