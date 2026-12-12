"""Banco integrado de RF, IMM, EX y STATE."""

import json
from generar import HERE, ORIGIN, ORDER, WORDS, State, LAMP, LEVER
from EX.generar import macro


def point(p):
    return tuple(a + b for a, b in zip(ORIGIN, p))


def branch(m, src, dst):
    """Ordena los dos pisos alternadamente. Ningún bit corta otro bus de B."""
    for j, i in enumerate(ORDER):
        x, h, z = src[i]
        tx, ty, tz = dst[i]
        assert (z, ty, tz) == (142, 25, 139)
        side = 1 if i >= 16 else -1
        to = "east" if side > 0 else "west"
        # RF.B -> bloque compartido -> dos repetidores independientes.
        m.blocks[x, h, 143] = "cyan_concrete"
        m.rep(x + side, h, 143, to)
        col = x + 2 * side
        m.shaft(col, h, 143, 41, True)
        m.rep(col, 41, 142, "north")
        if side > 0:
            m.wire(col, 41, 141)
            col -= 1
            m.wire(col, 41, 141)
        else:
            m.rep(col, 41, 141, "north")
        row = 137 - 2 * j
        m.line((col, 41, 140), (col, 41, row), range(1, 140 - row, 15))
        m.line((col + 1, 41, row), (tx, 41, row), range(0, tx - col - 1, 15))
        m.line((tx, 41, row + 1), (tx, 41, 140), range(0, 140 - row, 15))
        m.shaft(tx, 25, 141, 41, False)
        m.rep(tx, 25, 140, "north")


def build():
    ex = json.loads((HERE.parent / "EX/pines.json").read_text())
    meta = json.loads((HERE / "pines.json").read_text())
    m = State()
    m.blocks, _ = macro("EX", "integracion")
    controls = ex["integracion"]["pines"]
    for name in ("PC", "Y", "NPC"):
        for x, h, z in controls.pop(name):
            del m.blocks[x, h, z]
            if name != "PC":
                z += 1
                del m.blocks[x, h, z]
            del m.blocks[x, h - 1, z]
    controls["CLK_RF"] = controls.pop("CLK")
    controls["IR_IMM"] = controls.pop("IR")
    blocks, pins = macro("STATE")
    for p, b in blocks.items():
        m.put(*point(p), b)
    pp = {k: list(map(point, v)) for k, v in pins.items()}
    for n in ("PC", "Y", "NPC"):
        assert all(
            (x, y, z + 1) == tuple(q)
            for (x, y, z), q in zip(pp[n], ex["pines"][n], strict=True)
        )
    sources = ex["integracion"]["salidas_vecinos"]
    before = len(m.blocks)
    m.support = "cyan_concrete"
    branch(m, sources["B"], pp["B"])
    m.support = "orange_concrete"
    added = len(m.blocks) - before
    for name, pts in pp.items():
        if name in ("PC", "Y", "NPC", "B"):
            continue
        controls[name] = []
        for x, y, z in pts:
            if name in WORDS:
                p = (x, y, z - 1)
                if name == "NEXT":
                    m.blocks.pop(p)
                m.put(*p, LAMP)
            else:
                p = (x, y, z + 1)
                m.on(*p, LEVER)
            controls[name].append(p)
    meta["integracion"] = dict(
        caja=m.save(HERE / "integracion.schem"),
        ocupados=len(m.blocks),
        pines=controls,
        sondas=pp["PC"],
        puertos=pp,
        rf=sources,
        derivacion_B=added,
    )
    (HERE / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    return m, meta


if __name__ == "__main__":
    m, data = build()
    print(len(m.blocks), data["integracion"]["derivacion_B"])
