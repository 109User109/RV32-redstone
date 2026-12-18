"""DEBUG y placa de diagnóstico con ROM256. Coordenadas antes de trasladar CTRL."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "EX"), str(HERE.parent / "ROM256")]
from cableado import Board, cable
from EX.generar import macro
from IMM.laboratorio import label_entities
from REG.generar import LAMP, LEVER, wall
from ROM256.generar import bank, words
from ROM256.sponge import DIR

WORLD = (11268, 8, 4)
BUTTON = "stone_button[face=floor,facing=north,powered=false]"
FLAGS = {
    "PH": [320, 324],
    "RETIRE": [330],
    "HALT": [352],
    "CAUSE": [356, 360, 364, 368],
}
KEYS = {"RUN": 290, "STEP": 294, "RESET": 298}
PC = list(range(272, 400, 4))


def route(m, *turns):
    path = [turns[0]]
    for x, y, z in turns[1:]:
        a, b, c = path[-1]
        n = abs(x - a) + abs(z - c)
        assert (x == a or z == c) and abs(y - b) <= n and n, turns
        for i in range(1, n + 1):
            path.append(
                (a + (x - a) * i // n, b + (y - b) * i // n, c + (z - c) * i // n)
            )
    cable(m, path)


def drop(m, x, y, z, h, dz=1):
    assert (y - h) % 4 == 0 and h < y
    f, r = ("south", "north") if dz > 0 else ("north", "south")
    for a in range(y, h, -4):
        wall(m, x, a - 1, z + dz, f)
        m.wire(x, a - 2, z + dz)
        wall(m, x, a - 3, z, r)
        m.wire(x, a - 4, z)


def remove(m, pt):
    x, y, z = pt
    del m.blocks[x, y, z]
    del m.blocks[x, y - 1, z]


def place(m, blocks, transform, swap):
    for pt, b in blocks.items():
        for direction in DIR:
            if "facing=" + direction in b:
                b = b.replace("facing=" + direction, "facing=" + swap[direction])
                break
        m.put(*transform(*pt), b)


def fetch(m, p, q, program):
    # Dos derivaciones aisladas de PC, una a DEBUG y la otra a ROM.
    m.shade = "cyan_concrete"
    q["PC_Q"] = []
    for i, x in enumerate(PC):
        m.blocks[x, 1, 143] = "wire"
        q["PC_Q"].append((x, 1, 142))
        wall(m, x + 1, 0, 143, "east")
        m.wire(x + 1, -1, 143)
        wall(m, x, -2, 143, "west")
        m.wire(x, -3, 143)
        route(m, (x, -3, 143), (x, -3, 0))
        if 2 <= i < 10:
            m.blocks[x, 1, 145] = m.shade
            m.rep(x - 1, 1, 145, "west")
            m.shaft(x - 2, 1, 145, 57, True)
            z = 148 + 2 * (i - 2)
            a = 238 + 4 * (i - 2)
            route(m, (x - 2, 57, 145), (x - 2, 57, z), (a, 57, z), (a, 57, 168))
    m.shade = "orange_concrete"
    rom = bank(program, 32, data_lines=[35 + 4 * i for i in range(32)])
    place(
        m,
        rom.blocks,
        lambda x, y, z: (237 + z, 52 + y, 168 + x),
        {"north": "west", "south": "east", "west": "north", "east": "south"},
    )
    q["ROM"] = []
    for pt in p["IR_IN"]:
        x, _y, z = pt
        remove(m, pt)
        q["ROM"].append((x, 84, 168))
        # La salida está en Y=84. Un escalón ajusta la bajada al paso de STATE.
        route(
            m,
            (x, 84, 168),
            (x, 84, 162),
            (x, 85, 161),
            (x, 85, 156),
            (x + 2, 85, 156),
            (x + 2, 85, 139),
        )
        m.wire(x + 2, 85, 139)
        drop(m, x + 2, 85, 139, 33, -1)
        route(m, (x + 2, 33, 139), (x, 33, 139), (x, 33, 136))


def writeback(m, p, q):
    m.shade = "lime_concrete"
    q["x1"] = []
    q["WD"] = []
    for i, (x, y, z) in enumerate(p["TMP"]):
        # La lámpara está alimentada por el último repetidor de STATE.
        m.wire(x, y, 117)
        m.rep(x + 1, y, 117, "east")
        m.wire(x + 2, y, 117)
        drop(m, x + 2, y, 117, -15)
        t, h, _ = p["WD"][i]
        remove(m, p["WD"][i])
        a = t + (2 if i >= 16 else 0)
        row = 110 - 2 * i
        route(m, (x + 2, -15, 117), (x + 2, -15, row), (a, -15, row))
        m.wire(a, -15, row)
        drop(m, a, -15, row, -19)
        end = 1 if i >= 16 else 4
        route(m, (a, -19, row), (a, -19, end))
        m.shaft(a, -19, end, h, True)
        for height in range(-16, h, 4):
            m.blocks[a, height, end] = "redstone_torch[lit=false]"
        if i >= 16:
            route(m, (a, h, end), (t, h, end), (t, h, 8))
        else:
            route(m, (a, h, end), (t, h, 8))
        q["WD"].append((t, h, 8))
        q["x1"].append((t - 2, h, 19))


def commands(m, p):
    for name, x in KEYS.items():
        pt = p[name][0]
        remove(m, pt)
        if name == "RESET":
            m.shade = "red_concrete"
            route(m, (x, -11, 0), (x, -11, 4), (394, -11, 4), (394, -11, 8))
            m.shaft(394, -11, 8, 17, True)
            route(m, (394, 17, 8), (396, 17, 8))
        else:
            m.shade = "purple_concrete"
            z = pt[2]
            route(m, (x, -11, 0), (x, -11, z))
            for a in range(x, 294):
                del m.blocks[a, 12, z]
            m.shaft(x, -11, z, 13, True)
            route(m, (x, 13, z), (295, 13, z))


def status(m):
    m.shade = "yellow_concrete"
    i = 0
    for name, cols in FLAGS.items():
        for x in cols:
            if name == "RETIRE":
                del m.blocks[329, 13, 85]
                m.rep(329, 13, 85, "east")
                m.wire(x, 13, 85)
                row = 85
            else:
                row = 87
                m.rep(x, 13, 86, "south")
                m.wire(x, 13, 87)
                m.rep(x + 1, 13, 87, "east")
                x += 2
                m.wire(x, 13, 87)
            drop(m, x, 13, row, -7)
            z = 26 - 2 * i
            route(
                m, (x, -7, row), (x, -7, z), (279 + 2 * i, -7, z), (279 + 2 * i, -7, 0)
            )
            i += 1


def decode(m, p, q):
    # Correr la rampa de FETCH_EN fuera de las columnas de IR.
    m.shade = "yellow_concrete"
    for x in range(371, 409):
        remove(m, (x, min(35, 29 + x - 370), 87))
    m.line((371, 29, 87), (402, 29, 87), [6, 14, 22, 30])
    for x in range(403, 409):
        m.wire(x, 29 + x - 402, 87)
    m.shade = "light_blue_concrete"
    blocks, pins = macro("DEC")

    def tr(x, y, z):
        return (163 - z, y + 44, 130 - x)

    place(
        m,
        blocks,
        tr,
        {"east": "north", "south": "west", "west": "south", "north": "east"},
    )
    d = {k: [tr(*v) for v in bus] for k, bus in pins.items()}
    q["DEC_IR"] = d.pop("IR")
    q.update(d)
    q["IMM_IR"] = []
    for i, ((x, y, z), pt, (a, h, b)) in enumerate(
        zip(p["IR"], p["IR_IMM"], q["DEC_IR"], strict=True)
    ):
        t = pt[0]
        remove(m, pt)
        row = 108 - 2 * i
        # Un único tramo de IR. Toma intermedia hacia IMM y final hacia DEC.
        route(m, (x, y, z), (x, y, row), (t, y, row))
        m.wire(t, y, row)
        drop(m, t, y, row, 29, -1)
        route(m, (t, 29, row), (t, 29, 127), (t, 27, 129), (t, 27, 147))
        m.wire(t, 27, 147)
        drop(m, t, 27, 147, 7)
        route(m, (t, 7, 147), (t, 7, 142))
        q["IMM_IR"].append((t, 7, 142))
        side = a == 163
        col = 172 + 4 * (i if i < 7 else 3 if i == 30 else i - 12) if side else a
        route(m, (t, y, row), (col, y, row))
        m.shaft(col, y, row, 37, True)
        turn = b if side else 14
        route(m, (col, 37, row), (col, 37, turn))
        m.shaft(col, 37, turn, 49, True)
        route(m, (col, 49, turn), (a, h, b))
    # Liberar la cara de RF desplazando CLK y WE sin agregar retardo a CLK.
    for left, right, row, low, high, shade in [
        (124, 304, 2, 5, 14, "lime_concrete"),
        (128, 264, 5, 5, 9, "magenta_concrete"),
    ]:
        m.shade = shade
        for x in range(left, right + 1):
            for h in range(low - 1, high + 1):
                if (x, h, row) in m.blocks:
                    block = m.blocks.pop((x, h, row))
                    m.put(x, h, row - 5, block)
        for z in range(row - 4, row + 1):
            m.wire(left, low, z)
            m.wire(right, high, z)
    m.shade = "light_blue_concrete"
    for name in ("RD", "RS1", "RS2"):
        for (x, y, z), pt in zip(d[name], p[name], strict=True):
            assert x == pt[0]
            remove(m, pt)
            bend = 50 - (159 - x)
            route(m, (x, y, z), (x, y, bend), (x + 1, y, bend), (x + 1, y, 4))
            remove(m, (x + 1, 45, 14))
            m.rep(x + 1, 45, 14, "north")
            m.wire(x + 1, y, 4)
            drop(m, x + 1, y, 4, pt[1], -1)
            route(m, (x + 1, pt[1], 4), (x + 1, pt[1], 6), (x, pt[1], 6), (x, pt[1], 8))
    for (x, y, z), pt in zip(d["F3"] + d["ALT"], p["F3"] + p["ALT"], strict=True):
        t = pt[0]
        remove(m, pt)
        route(m, (x, y, z), (166, y, z), (166, y, z - 2))
        z -= 2
        m.shaft(166, y, z, 61, True)
        y = 61
        route(m, (166, y, z), (t + 2, y, z), (t + 2, y, 140))
        m.wire(t + 2, y, 140)
        drop(m, t + 2, y, 140, 5, 1)
        route(m, (t + 2, 5, 140), (t, 5, 140), (t, 5, 144))
    m.shade = "yellow_concrete"
    for i, ((x, y, z), pt) in enumerate(
        zip(d["OP"] + d["BAD"] + d["SYS"], p["OP"] + p["BAD"] + p["SYS"], strict=True)
    ):
        remove(m, pt)
        t = pt[0] + (i < 4)
        route(m, (x, y, z), (106, y, z))
        m.shaft(106, y, z, 57, True)
        start = 106
        if i < 4:
            a = p["OP_IMM"][i][0]
            remove(m, p["OP_IMM"][i])
            route(m, (start, 57, z), (a, 57, z))
            m.wire(a, 57, z)
            drop(m, a, 57, z, 53)
            route(m, (a, 53, z), (a, 53, 39))
            m.wire(a, 53, 39)
            drop(m, a, 53, 39, 25, -1)
            route(m, (a, 25, 39), (a, 25, 76), (a, 23, 78), (a, 23, 94))
            m.wire(a, 23, 94)
            for height in range(23, 11, -4):
                wall(m, a + 1, height - 1, 94, "east")
                m.wire(a + 1, height - 2, 94)
                wall(m, a, height - 3, 94, "west")
                m.wire(a, height - 4, 94)
            route(m, (a, 11, 94), (a, 11, 99))
            start = a
        route(m, (start, 57, z), (t, 57, z))
        m.wire(t, 57, z)
        drop(m, t, 57, z, 53)
        route(m, (t, 53, z), (t, 53, 6))
        m.wire(t, 53, 6)
        drop(m, t, 53, 6, 17, -1)
        route(m, (t, 17, 6), (t, 17, 8 if i < 4 else 9))


def panel(m, buffered=False):
    pins = {}
    lights = {}
    signs = []

    def sign(x, y, z, *lines):
        m.put(x, y, z, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((x, y, z), [*lines, *([""] * (4 - len(lines)))]))

    def display(key, x, y, i):
        m.shade = "cyan_concrete" if key == "PC" else "yellow_concrete"
        m.rep(x, y, 0, "north")
        m.wire(x, y, -1)
        if buffered:
            m.rep(x, y, -2, "north")
        else:
            m.wire(x, y, -2)
        m.put(x, y, -3, LAMP)
        pins.setdefault(key, []).append((x, y, 0))
        lights.setdefault(key, []).append((x, y, -3))
        if key != "PC" or i % 4 == 0 or i == 2:
            sign(x, y + 1, -3, key if key in ("HALT", "RETIRE") else f"{key}[{i}]")

    for i, x in enumerate(PC):
        display("PC", x, -3, i)
    k = 0
    for name, cols in FLAGS.items():
        for i in range(len(cols)):
            display(name, 279 + 2 * k, -7, i)
            k += 1
    for name, x in KEYS.items():
        m.shade = "purple_concrete" if name != "RESET" else "red_concrete"
        m.on(x, -11, -3, BUTTON if name == "STEP" else LEVER)
        sign(x + 1, -11, -3, name)
        m.wire(x, -11, -2)
        if buffered:
            m.rep(x, -11, -1, "south")
        else:
            m.wire(x, -11, -1)
        m.rep(x, -11, 0, "south")
        pins[name] = [(x, -11, 0)]
    # El frente opaco deja las pistas detrás de cada testigo. Las marcas
    # cian agrupan los bits del PC de cuatro en cuatro.
    for x in range(271, 399):
        for y in range(-5, 0):
            if (x, y, -3) not in m.blocks:
                color = (
                    "cyan"
                    if y == -1 and (x - 272) % 16 < 13
                    else "gray"
                    if y in (-1, -5)
                    else "black"
                )
                m.put(x, y, -3, color + "_concrete")
        if 277 <= x <= 295:
            for y in range(-9, -5):
                if (x, y, -3) not in m.blocks:
                    color = "black" if y != -9 else "red" if x == 285 else "yellow"
                    m.put(x, y, -3, color + "_concrete")
        for z in range(-8, 1):
            if (x, -12, z) not in m.blocks:
                m.put(x, -12, z, "light_gray_concrete" if z != -8 else "gray_concrete")
    sign(285, -11, -3, "PH alta / baja", "00 FETCH", "01 EXEC", "10 COMMIT")
    sign(302, -11, -3, "11 HALT", "RESET + STEP", "Esperá 8 s", "Bajá RESET")
    return pins, lights, signs


def save(m, folder, name, offset, pins, probes, signs):
    def tr(pt):
        return tuple(v - w for v, w in zip(pt, offset, strict=True))

    def relative(buses):
        return {k: [tr(pt) for pt in bus] for k, bus in buses.items()}

    target = Board()
    target.blocks = {tr(pt): block for pt, block in m.blocks.items()}
    assert min(min(pt) for pt in target.blocks) >= 0
    path = folder / (name + ".schem")
    box = target.save(path)
    label_entities(path, [(tr(pt), lines) for pt, lines in signs])
    return {
        "caja": box,
        "ocupados": len(m.blocks),
        "pines": relative(pins),
        "sondas": relative(probes),
    }


def generate(
    folder,
    buffered=False,
    only=False,
    links=False,
    program=ROOT / "pruebas/diagnostico.bin",
):
    folder.mkdir(exist_ok=True, parents=True)
    m = Board()
    pins, lights, signs = panel(m, buffered)
    data = save(m, folder, "DEBUG", (271, -12, -8), pins, lights, signs)
    data.update(
        revision=1,
        origen=[0, 0, 0],
        ancho=32,
        caras={k: ("salida +Z" if k in KEYS else "entrada desde +Z") for k in pins},
        paso=[v + 1 for v in data["caja"]],
    )
    for key, bus in pins.items():
        if key in KEYS:
            for x, y, z in bus:
                lights[key] = [(x, y, 1)]
                m.put(x, y, 1, LAMP)
        else:
            for x, y, z in bus:
                m.on(x, y, 1, LEVER)
    controls = {
        key: ([(bus[0][0], -11, -3)] if key in KEYS else [(x, y, 1) for x, y, z in bus])
        for key, bus in pins.items()
    }
    data["ensayo"] = save(m, folder, "ensayo", (271, -12, -8), controls, lights, signs)
    if not only:
        m = Board()
        m.blocks, _ = macro("CTRL", "integracion")
        p = json.loads((HERE.parent / "CTRL/pines.json").read_text())["integracion"][
            "pines"
        ]
        q = {
            k: p[k]
            for k in (
                "TMP",
                "NEXT",
                "IR",
                "CLK",
                "entrada_RF",
                "entrada_CTRL",
                "entrada_STATE",
                "entrada_WE",
                "entrada_OP",
                "RF_WE",
                "STORE",
            )
        }
        fetch(m, p, q, words(program))
        writeback(m, p, q)
        decode(m, p, q)
        m.blocks[tuple(p["FETCH_OK"][0])] = LEVER.replace("false", "true")
        base = len(m.blocks)
        commands(m, p)
        status(m)
        pins, lights, signs = panel(m, buffered)
        q.update(lights)
        q["AW"] = [(238 + 4 * i, 57, 168) for i in range(8)]
        keys = {k: controls[k] for k in KEYS}
        q["B"] = p["B"]
        for name in ("RD", "RS1", "RS2", "OP_IMM", "F3", "ALT"):
            q["entrada_" + name] = [(x, y, z + 1) for x, y, z in p[name]]
        q["IR_IN"] = [(x, 33, 136) for x in PC]
        if links:
            for name in ("TMP", "IR", "PC_Q"):
                keys[name] = q.pop(name)
                for pt in keys[name]:
                    if name != "PC_Q":
                        m.put(pt[0], pt[1] - 1, pt[2], "gray_concrete")
                    m.blocks[tuple(pt)] = LEVER
        info = save(m, folder, "laboratorio", (0, -20, -8), keys, q, signs)
        info.update(
            origen_mundial=WORLD,
            origen_CTRL=[0, 20, 8],
            origen_DEBUG=[271, 8, 0],
            coste_panel=len(m.blocks) - base,
        )
        data["laboratorio"] = info
        print(info["caja"], len(m.blocks), info["coste_panel"])
    (folder / "pines.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--destino", type=Path, default=HERE)
    parser.add_argument("--doble", action="store_true")
    parser.add_argument("--solo-panel", action="store_true")
    parser.add_argument(
        "--programa", type=Path, default=ROOT / "pruebas/diagnostico.bin"
    )
    args = parser.parse_args()
    generate(args.destino, args.doble, args.solo_panel, program=args.programa)
