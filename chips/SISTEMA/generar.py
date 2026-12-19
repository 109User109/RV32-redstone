"""Placa inicio con PAD y los 16 paneles de vídeo de dos lámparas de lado."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from CPU import generar as core  # isort: split

from CLOCK.generar import oscillator
from CPU.programas import write
from DEBUG.generar import LEVER, Board, drop, macro, remove, route, wall
from PAD.generar import pad
from SISTEMA.programas import PRUEBA
from TILE.marco import cabinet

PERIOD = 864

VIDEO = (117, -174, 84)
WORLD = (12292, 8, 4)
ORIGIN = (0, -184, 0)
CURSOR = HERE.parents[1] / "software/cursor.bin"


def shift(pt, origin):
    return tuple(x + y for x, y in zip(pt, origin, strict=True))


def processor(program, period):
    m, p = core.build(program)
    # Conservar RUN, STEP y el origen de CLOCK. Extender el serpentín al este.
    old, _ = oscillator(384)
    new, _ = oscillator(period // 2)
    for pt in old.blocks:
        del m.blocks[shift(pt, (295, 12, 98))]
    for pt, block in new.blocks.items():
        m.put(*shift(pt, (295, 12, 98)), block)
    core.clock(m)
    _, lights, signs = core.cpu.panel(m)
    p.update(lights)
    core.display(m, p, signs)
    origin = (0, 116, 8)

    def tr(pt):
        return shift(pt, origin)

    m.blocks = {tr(pt): v for pt, v in m.blocks.items()}
    q = {k: list(map(tr, bus)) for k, bus in p.items()}
    keys = {k: [tr((x, -11, -3))] for k, x in core.cpu.KEYS.items()}
    for k in ("MAP_KEYS", "MAP_VID_Q"):
        for x, y, z in q[k]:
            remove(m, (x, y, z + 1))
    return m, keys, q, [(tr(pt), s) for pt, s in signs]


def screen(m, q):
    cells, pins = macro("VIDEO")

    def tr(pt):
        return shift(pt, VIDEO)

    for pt, v in cells.items():
        m.put(*tr(pt), v)
    for k, bus in pins.items():
        q["V_" + k] = list(map(tr, bus))
    pix = json.loads((HERE.parent / "VIDEO/pines.json").read_text())["ensayo"][
        "sondas"
    ]["PIX"]
    q["PIX"] = list(map(tr, pix))
    shell = Board()
    cabinet(shell, pix)
    for pos, block in shell.blocks.items():
        m.put(*tr(pos), block)


def branch(m, x, y, z):
    assert m.blocks[x, y, z] == "wire", (x, y, z)
    m.rep(x, y, z + 1, "south")
    m.wire(x, y, z + 2)


def write_data(m, q):
    m.shade = "cyan_concrete"
    for i, (t, h, b) in enumerate(q["V_WD"]):
        g = i // 8
        _, y, z = q["LANE_WD"][i]
        # La tercera bajada evita las pistas internas de KEYS[3:4] en MAP.
        x = (319, 329, 309, 349)[g]
        branch(m, x, y, z)
        r = -5 - 4 * g
        drop(m, x, y, z + 2, r)
        route(m, (x, r, z + 2), (x, r, z), (t, r, z), (t, r, z - 2))
        m.wire(t, r, z - 2)
        drop(m, t, r, z - 2, -25, -1)
        route(m, (t, -25, z - 2), (t, -25, 392))
        m.wire(t, -25, 392)
        drop(m, t, -25, 392, h)
        route(m, (t, h, 392), (t, h, b))


def read_data(m, q):
    m.shade = "orange_concrete"
    for i, (x, y, z) in enumerate(q["V_Q"]):
        g = i // 8
        t, h, b = q["MAP_VID_Q"][i]
        low = -53 - 8 * g
        row = 350 + 2 * (i % 8)
        end = 404 + 4 * g
        route(m, (x, y, z), (x, y, 340))
        m.wire(x, y, 340)
        core.side(m, x, low, 340, y)
        route(m, (x, low, 340), (x, low, row))
        core.mem.bridge(m, x, low, row, [t], True)
        route(m, (t, low - 4, row + 1), (t, low - 4, end))
        m.shaft(t, low - 4, end, h, True)
        route(m, (t, h, end), (t, h, b))


def controller(m, p, q, signs):
    module, ports, labels = pad(True)

    def tr(pt):
        return shift(pt, (238, -114, 8))

    for pt, v in module.blocks.items():
        m.put(*tr(pt), v)
    signs.extend((tr(pt), lines) for pt, lines in labels)
    p["BOTONES"] = list(map(tr, ports["BOTONES"]))
    q["PAD"] = list(map(tr, ports["KEYS"]))
    m.shade = "lime_concrete"
    for i, (x, y, z) in enumerate(q["PAD"]):
        t, h, b = q["MAP_KEYS"][i]
        end = 422 + 2 * i
        route(m, (x, y, z), (x, y, 20))
        m.wire(x, y, 20)
        core.side(m, x, -181, 20, y)
        route(m, (x, -181, 20), (x, -181, end), (t, -181, end))
        m.shaft(t, -181, end, h, True)
        route(m, (t, h, end), (t, h, b))
    # RUN se traslada al balcón. STEP y RESET quedan disponibles en DEBUG.
    m.shade = "purple_concrete"
    x, y, z = p["RUN"][0]
    remove(m, (x, y, z))
    for row in (3, 4):
        del m.blocks[x, y - 1, row]
    m.shaft(x, -111, 3, y, True)
    route(m, (x, y, 3), (x, y, z + 1))
    p["RUN"] = [(254, -113, 8)]
    m.on(*p["RUN"][0], LEVER)
    route(
        m,
        (254, -113, 8),
        (268, -113, 8),
        (270, -111, 8),
        (290, -111, 8),
        (290, -111, 3),
    )
    for a, lines in [
        (253, ["RUN", "Marcha", "y pausa", ""]),
        (232, ["Izquierda", "activa el", "avance del", "cursor"]),
    ]:
        m.put(a, -113, 8, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((a, -113, 8), lines))
    for a in range(226, 265):
        for row in range(2, 10):
            if (a, -114, row) not in m.blocks:
                m.put(
                    a,
                    -114,
                    row,
                    "cyan_concrete"
                    if row in (2, 9) or a in (226, 264)
                    else "light_gray_concrete",
                )


def build(program=CURSOR, period=PERIOD):
    m, p, q, signs = processor(program, period)
    screen(m, q)
    write_data(m, q)
    read_data(m, q)
    controller(m, p, q, signs)
    controls(m, q)
    clk = sync(m)
    assert clk == 75
    return m, p, q, signs


def feed(m, start, lane, end, port):
    _, y, z = start
    x, h, _ = port
    route(m, start, (lane, y, z), (lane, y, end), (x, y, end))
    m.wire(x, y, end)
    drop(m, x, y, end, h)
    finish(m, port, end)


def finish(m, port, end):
    x, h, b = port
    route(m, (x, h, end), (x, h, b))
    # Aislar los cruces con las bajadas de WD a paso cuatro.
    for row in range(391, 395):
        remove(m, (x, h, row))
        m.rep(x, h, row, "north")


def controls(m, q):
    m.shade = "lime_concrete"
    for i, port in enumerate(q["V_AW"]):
        x = 340 - 4 * i
        t, h, _ = port
        z = 223 + 4 * sorted(a for a, _, _ in q["V_AW"]).index(t)
        if m.blocks[x, 25, z] != "wire":
            z += 1
        assert m.blocks[x, 25, z] == "wire"
        core.side(m, x, -3, z, 25)
        # Derivación directa sobre WD. Ordenar los codos por la X de destino.
        m.line((x - 1, -3, z), (t, -3, z), range(0, x - t - 1, 13))
        m.line((t, -3, z + 1), (t, -3, 405), range(0, 404 - z, 13))
        drop(m, t, -3, 405, h)
        finish(m, port, 405)
    m.shade = "cyan_concrete"
    for i, port in enumerate(q["V_BE"]):
        x = 319 + 10 * i
        _, y, z = q["LANE_BE"][i]
        branch(m, x, y, z)
        drop(m, x, y, z + 2, -17)
        a = 311 - 3 * i
        route(m, (x, -17, z + 2), (x, -17, z), (x, -19, z - 2), (x, -19, a))
        m.wire(x, -19, a)
        feed(m, (x, -19, a), 151 - 3 * i, 440 + 3 * i, port)
    m.shade = "yellow_concrete"
    # STORE por detrás del comparador, VID_SEL invertida por el costado.
    core.side(m, 318, -11, 280, 5)
    route(m, (318, -11, 280), (310, -11, 280), (308, -13, 280), (224, -13, 280))
    m.line((216, 41, 277), (224, 41, 277), [1, 7])
    m.wire(224, 41, 278)
    drop(m, 224, 41, 278, -11)
    wall(m, 224, -12, 279, "south")
    m.wire(224, -13, 279)
    core.mem.subtract(m, 224, -13, 280, "west")
    route(m, (224, -13, 280), (210, -13, 280), (208, -15, 280), (205, -15, 280))
    m.wire(205, -15, 280)
    feed(m, (205, -15, 280), 156, 430, q["V_WE"][0])


def sync(m):
    m.shade = "red_concrete"
    x, y, z = 410, 7, 254
    m.line((407, y, z), (x, y, z), [0])
    delay = 1
    while y > -151:
        for _ in range(min(11, y + 151)):
            y -= 1
            z += 1
            m.wire(x, y, z)
        m.line((x, y, z + 1), (x, y, z + 3), [1])
        z += 3
        delay += 1
    for a in range(x - 1, 235, -1):
        if a in range(x - 1, 236, -14):
            m.rep(a, y, z, "west")
            delay += 1
        else:
            m.wire(a, y, z)
    for b in range(z - 1, 334, -1):
        if b in range(z - 1, 334, -14) or b == 335:
            m.rep(236, y, b, "north")
            delay += 1
        else:
            m.wire(236, y, b)
    # RAM tiene 31 ticks desde la bifurcación hasta su último repetidor externo.
    extra = delay - 31
    for pts, d in [
        ([(406, 7, z) for z in range(256, 330)], "north"),
        ([(304, 130, z) for z in range(96, 80, -1)], "south"),
        ([(x, 129, 104) for x in range(307, 342)], "west"),
    ]:
        left = extra
        for pt in pts:
            if not left:
                break
            if m.blocks[pt] != "wire":
                continue
            v = min(left, 4)
            m.blocks[pt] = f"repeater[delay={v},facing={d},locked=false,powered=false]"
            left -= v
        assert not left
    return 67 + extra


def assembly(folder, program, name, period):
    m, p, q, s = build(program, period)
    for i in range(2, 9):
        q[f"x{i}"] = [(x, y, z + 4 * (i - 1)) for x, y, z in q["x1"]]
    info = core.cpu.save(m, folder, name, ORIGIN, p, q, s)
    info.update(origen_mundial=WORLD, periodo=period, clk=75)
    print(name, info["caja"], len(m.blocks), flush=True)
    return info


def generate(folder, program, period=PERIOD):
    folder.mkdir(exist_ok=True, parents=True)
    info = assembly(folder, program, "SISTEMA", period)
    write(folder / "bordes.bin", PRUEBA)
    lab = assembly(folder, folder / "bordes.bin", "laboratorio", period)
    assert info["sondas"] == lab["sondas"] and info["pines"] == lab["pines"]
    data = dict(
        ancho=32,
        revision=1,
        origen=[0, 0, 0],
        paso=[v + 1 for v in info["caja"]],
        caras={k: "mando hacia +Z" for k in info["pines"]},
        **info,
        laboratorio=lab,
    )
    (folder / "pines.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--destino", type=Path, default=HERE)
    parser.add_argument("--programa", type=Path, default=CURSOR)
    parser.add_argument("--periodo", type=int, choices=(768, 864), default=PERIOD)
    args = parser.parse_args()
    generate(args.destino, args.programa, args.periodo)
