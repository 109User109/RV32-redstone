"""Visor del mando. CLOCK desplaza un píxel mediante la realimentación de VIDEO."""

import json

from generar import HERE, LAMP, label_entities, macro, pad  # isort: split

from CLOCK.generar import oscillator
from REG.generar import LEVER, wall
from VIDEO.generar import Panel, run

WORLD = (9220, 8, 4)
PAD = (122, 50, 7)
VIDEO = (2, 8, 180)
CLOCK = (112, 2, 368)
HALF = 160


def move(p, offset):
    return tuple(a + b for a, b in zip(p, offset, strict=True))


def place(m, blocks, offset):
    for pt, b in blocks.items():
        dest = move(pt, offset)
        assert dest not in m.blocks, dest
        m.put(*dest, b)


def balcony(m, pins, probes):
    controller, buses, signs = pad(True)
    place(m, controller.blocks, PAD)
    pins["BOTONES"] = [move(p, PAD) for p in buses["BOTONES"]]
    probes["KEYS"] = [move(p, PAD) for p in buses["KEYS"]]
    probes["TESTIGOS"] = []
    for x, y, z in probes["KEYS"]:
        lamp = (x, y, z + 1)
        probes["TESTIGOS"].append(lamp)
        m.put(*lamp, LAMP)
    # El primer repetidor entrega potencia al bloque de la lámpara y al
    # segundo repetidor, que lleva el nivel al reloj de la demostración.
    m.shade = "cyan_concrete"
    m.rep(136, 51, 17, "south")
    m.shaft(136, 3, 18, 51, False)
    run(m, 136, 3, 19, 364)
    m.wire(136, 3, 365)
    m.line((135, 3, 365), (108, 3, 365), [0, 13, 26, 27])
    m.line((107, 3, 365), (107, 3, 371), [1, 5])
    m.line((108, 3, 371), (111, 3, 371), [0, 3])
    clock, _ = oscillator(HALF)
    place(m, clock.blocks, CLOCK)
    probes["RUN"] = [move((0, 1, 3), CLOCK)]
    probes["RELOJ"] = [move((9, 1, 0), CLOCK)]
    m.shade = "purple_concrete"
    m.shaft(121, 3, 367, 31, True)
    run(m, 121, 31, 366, 343)
    for x in range(113, 146):
        for z in range(1, 7):
            edge = x in (113, 145) or z in (1, 6)
            m.put(x, 51, z, "cyan_concrete" if edge else "light_gray_concrete")
    # Piso continuo bajo las palancas y el abanico. La marca amarilla
    # queda justo entre las direcciones y las teclas de acción.
    for x in range(121, 138):
        for z in range(7, 17):
            if (x, 50, z) not in m.blocks:
                m.put(x, 50, z, "gray_concrete")
        if x in (121, 137):
            for z in range(7, 17):
                m.put(x, 51, z, "cyan_concrete")
        if (x, 51, 8) not in m.blocks:
            m.put(x, 51, 8, "yellow_concrete" if x == 129 else "gray_concrete")
    for x in (114, 144):
        for y in range(51):
            m.put(x, y, 4, "gray_concrete")
    for z in range(20, 341):
        for x in range(134, 139):
            edge = x in (134, 138)
            m.put(x, 5, z, "cyan_concrete" if edge else "gray_concrete")
            if edge:
                for y in range(5):
                    m.put(x, y, z, "gray_concrete")
    return [(move(p, PAD), s) for p, s in signs]


def monitor(m, pins, probes):
    cells, buses = macro("VIDEO")
    place(m, cells, VIDEO)
    meta = json.loads((HERE.parent / "VIDEO/pines.json").read_text())
    probes["PIX"] = [move(p, VIDEO) for p in meta["ensayo"]["sondas"]["PIX"]]
    for name, points in buses.items():
        probes[name] = [move(p, VIDEO) for p in points]
        if name == "Q":
            continue
        pins[name] = []
        for x, y, z in probes[name]:
            if name in ("CLK", "WD"):
                m.rep(x, y, z + 1, "north")
                m.put(x, y, z + 2, m.shade)
                pt = (x, y + 1, z + 2)
                m.put(*pt, LEVER)
            else:
                pt = (x, y, z + 1)
                m.on(*pt, LEVER)
            pins[name].append(pt)
    for x in range(260):
        for y in range(14, 146):
            if 2 <= x < 258 and 16 <= y < 144:
                continue
            edge = x in (0, 259) or y in (14, 145)
            color = "cyan_concrete" if edge else "gray_concrete"
            if edge and x % 64 in (1, 2):
                color = "yellow_concrete"
            m.put(x, y, 180, color)
    for x in (3, 256):
        for y in range(14):
            for z in range(180, 184):
                m.put(x, y, z, "gray_concrete")


def rotate(m, pins, probes):
    # Al volver a cargar la fila, Q[i] se escribe en WD[(i+1) % 32].
    m.shade = "orange_concrete"
    for i, (x, y, z) in enumerate(probes["Q"]):
        assert (x, y, z) == (191 - 4 * i, 137, 340)
        run(m, x, y, 341, 351)
        m.shaft(x, 13, 352, y, False)
        m.rep(x - 1, 13, 352, "west")
        m.wire(x - 2, 13, 352)
        if i < 31:
            m.rep(x - 2, 13, 351, "north")
            m.line((x - 2, 13, 350), (x - 4, 13, 350))
        else:
            run(m, 65, 13, 353, 355)
            m.line((65, 13, 356), (193, 13, 356), range(1, 128, 13))
            run(m, 193, 13, 355, 351)
            m.line((193, 13, 350), (191, 13, 350))
    # El interruptor de retorno separa la carga del fondo de la rotación.
    for x, y, z in probes["WD"]:
        run(m, x, y, 349, 347)
        m.on(x, y, 346, "comparator[facing=south,mode=subtract,powered=false]")
        m.wire(x + 1, y, 346)
        wall(m, x + 1, y + 1, 346, "south")
        run(m, x, y, 345, 343)
    m.shade = "lime_concrete"
    m.on(63, 15, 345, LEVER)
    pins["ROTAR"] = [(63, 15, 345)]
    m.rail(15, 345, 63, 63, 192, range(68, 193, 4))


def generate():
    path = HERE / "pines.json"
    meta = json.loads(path.read_text())
    assert meta["paso_mandos"] == 1
    m = Panel()
    pins = {}
    probes = {}
    signs = balcony(m, pins, probes)
    monitor(m, pins, probes)
    rotate(m, pins, probes)
    dest = HERE / "laboratorio.schem"
    meta["laboratorio"] = {
        "origen_mundial": WORLD,
        "origen_pad": PAD,
        "origen_video": VIDEO,
        "origen_clock": CLOCK,
        "semiperiodo": HALF,
        "pines": pins,
        "sondas": probes,
        "caja": m.save(dest),
        "ocupados": len(m.blocks),
    }
    label_entities(dest, signs)
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    print(meta["laboratorio"]["caja"], len(m.blocks))


if __name__ == "__main__":
    generate()
