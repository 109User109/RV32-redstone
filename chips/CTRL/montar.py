"""Conecta CTRL a la placa de CLOCK sin ocupar el hueco reservado a DEC."""

import json

from generar import HERE, LAMP, LEVER, OUTPUTS, Controller, wall  # isort: split

from cableado import cable
from EX.generar import macro

ORIGIN = (312, 12, 6)
WORLD = (5636, 8, 4)


def project(pos):
    return tuple(v + w for v, w in zip(ORIGIN, pos, strict=True))


def route(m, *turns):
    path = [turns[0]]
    for x, y, z in turns[1:]:
        a, b, c = path[-1]
        dist = abs(x - a) + abs(z - c)
        assert (x == a or z == c) and abs(y - b) <= dist and dist
        for i in range(1, dist + 1):
            path.append(
                (
                    a + (x - a) * i // dist,
                    b + (y - b) * i // dist,
                    c + (z - c) * i // dist,
                )
            )
    cable(m, path)


def remove(m, x, y, z):
    del m.blocks[x, y, z]
    del m.blocks[x, y - 1, z]


def drop(m, x, y, z, bottom):
    # Desciende en dos columnas. La entrada está al oeste, la salida al sur.
    for h in range(y, bottom, -4):
        wall(m, x + 1, h - 1, z, "east")
        m.wire(x + 1, h - 2, z)
        wall(m, x, h - 3, z, "west")
        m.wire(x, h - 4, z)


def address(m):
    m.shade = "cyan_concrete"
    for x in (272, 276):
        del m.blocks[x, 17, 143]
        m.put(x, 17, 143, m.shade)
        remove(m, x, 17, 142)
        m.rep(x, 17, 142, "north")
    # Un único bloque alimenta a STATE y al comprobador del bit bajo.
    route(m, (272, 17, 143), (258, 17, 143), (258, 17, 4), (440, 17, 4), (440, 17, 9))
    m.rep(275, 17, 143, "west")
    m.wire(274, 17, 143)
    wall(m, 274, 16, 142, "north")
    m.wire(274, 15, 142)
    wall(m, 274, 14, 143, "south")
    m.wire(274, 13, 143)
    route(
        m,
        (274, 13, 143),
        (256, 13, 143),
        (256, 13, 55),
        (256, 17, 51),
        (256, 17, 0),
        (444, 17, 0),
        (444, 17, 9),
    )


def inputs(m, p, ports):
    m.shade = "yellow_concrete"
    for k in ("FETCH_OK", "BAD", "SYS", "ALIGN_ERR", "MAP_ERR"):
        p[k] = []
        for x, y, z in ports[k]:
            m.on(x, y, z - 1, LEVER)
            p[k].append((x, y, z - 1))
    for k in ("OP", "RESET"):
        p[k] = []
        m.shade = "red_concrete" if k == "RESET" else "yellow_concrete"
        for i, (x, y, z) in enumerate(ports[k]):
            m.on(x - 1, y, z - 1, LEVER)
            p[k].append((x - 1, y, z - 1))
            m.wire(x, y, z - 1)
            drop(m, x, y, z - 1, 9 if k == "RESET" else 1)
            if k == "OP":
                target = 408 + 4 * i
                remove(m, target, 5, 143)
                row = 24 + 4 * i
                route(
                    m,
                    (x, 1, 8),
                    (x, 1, row),
                    (target, 1, row),
                    (target, 1, 115),
                    (target, 5, 119),
                    (target, 5, 144),
                )
            else:
                route(m, (396, 9, 8), (396, 9, 92), (400, 13, 92), (405, 13, 92))


def connect(m, p, ports):
    m.shade = "lime_concrete"
    m.wire(305, 15, 72)
    for x, d in enumerate((4, 4, 4, 4, 3, 1), 306):
        m.rep(x, 15, 72, "east", d)
    # Los tres recorridos del antiguo panel se acortan hasta las nuevas tomas.
    for name, x, z, start in [
        ("EXEC_EN", 274, 90, 345),
        ("RESET", 278, 92, 405),
        ("RETIRE", 282, 94, 339),
    ]:
        p.pop(name)
        for zz in range(z, 107):
            del m.blocks[x, 13, zz]
            if zz < 100:
                del m.blocks[x, 12, zz]
        for xx in range(x + 1, start):
            if xx != 304:
                remove(m, xx, 13, z)
    for name in ("FETCH_EN", "WE"):
        remove(m, *p.pop(name)[0])
    p["entrada_CTRL"] = ports["CLK"]
    p["entrada_WE"] = [(128, 5, 8)]
    p["entrada_OP"] = [(408 + 4 * i, 5, 144) for i in range(4)]
    p["entrada_NPC"] = [(272, 17, 142), (276, 17, 142)]
    for name in OUTPUTS:
        p[name] = []
        for x, y, z in ports[name]:
            if name in ("EXEC_EN", "RETIRE", "FETCH_EN", "RF_WE"):
                m.put(x, y, z + 1, "yellow_concrete")
                pt = (x + 1, y, z + 1)
            else:
                pt = (x, y, z + 1)
            m.put(*pt, LAMP)
            p[name].append(pt)
    m.shade = "yellow_concrete"
    route(m, (332, 13, 85), (332, 13, 90), (345, 13, 90))
    route(
        m,
        (336, 13, 85),
        (336, 13, 87),
        (346, 13, 87),
        (354, 21, 87),
        (358, 21, 87),
        (366, 29, 87),
        (370, 29, 87),
        (376, 35, 87),
        (424, 35, 87),
        (424, 35, 141),
        (408, 35, 141),
        (408, 35, 137),
    )
    m.shade = "light_blue_concrete"
    route(m, (328, 13, 85), (328, 13, 94), (339, 13, 94))
    m.shade = "magenta_concrete"
    route(
        m,
        (312, 13, 85),
        (312, 13, 87),
        (310, 13, 87),
        (306, 9, 87),
        (264, 9, 87),
        (264, 9, 5),
        (150, 9, 5),
        (146, 5, 5),
        (128, 5, 5),
        (128, 5, 8),
    )
    address(m)
    inputs(m, p, ports)


def save(folder, meta, m, p, kind, ports):
    meta[kind] = {
        "caja": m.save(folder / (kind + ".schem")),
        "ocupados": len(m.blocks),
        "pines": p,
        "origen_CTRL": ORIGIN,
        "sondas": {k: ports[k] for k in OUTPUTS},
    }
    print(kind, meta[kind]["caja"], len(m.blocks), flush=True)


def build():
    meta = json.loads((HERE / "pines.json").read_text())
    p = json.loads((HERE.parent / "CLOCK/pines.json").read_text())["integracion"][
        "pines"
    ]
    m = Controller()
    m.blocks, _ = macro("CLOCK", "integracion")
    chip, pins = macro("CTRL")
    ports = {name: list(map(project, bus)) for name, bus in pins.items()}
    for pt, b in chip.items():
        m.put(*project(pt), b)
    connect(m, p, ports)
    save(HERE, meta, m, p, "integracion", ports)
    (HERE / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    return m, p, meta


if __name__ == "__main__":
    build()
