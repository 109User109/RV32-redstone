"""CPU con ROM256 y RAM64. El cero geométrico durante el montaje es el de CTRL."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from DEBUG import generar as cpu
from DEBUG.generar import LEVER, PC, Board, drop, macro, place, remove, route, wall
from EX.logica import pla
from MAP import montar as mem
from ROM256.generar import bank, words

WORLD = (11780, 8, 4)
OFFSET = (0, -116, -8)
BASE = (188, -105, 210)


def memory(m, program, q):
    local = Board()
    banks = {
        name: mem.place(local, name, mem.ORIGINS, None, 1, None)
        for name in ("MAP", "LANE", "RAM64")
    }
    cells = bank(words(program), 32)
    place(
        local,
        cells.blocks,
        lambda x, y, z: (21 + z, y, 183 + x),
        {"north": "west", "south": "east", "east": "south", "west": "north"},
    )
    rom = {
        "A": [(22 + 4 * i, 5, 183) for i in range(8)],
        "Q": [(56 + 2 * i, 32, 183) for i in range(32)],
    }
    mem.data(local, banks, rom, "RAM64")
    mem.address(
        local, dict(banks, CTRL={}), {}, rom["A"], banks["RAM64"]["A"], externo=True
    )
    # Dos consumidores de Q. Separar la toma de instrucciones de la de LOAD.
    for x, y, z in rom["Q"]:
        remove(local, (x, y, z - 1))
        local.shaft(x, y, z - 1, 96, True)
    for pt, b in local.blocks.items():
        m.put(*shift(pt), b)
    for key in (
        "PH",
        "PC",
        "OP",
        "F3",
        "TMP",
        "ADDR",
        "FETCH_OK",
        "MAP_ERR",
        "ALIGN_ERR",
        "RAM_SEL",
        "VID_SEL",
        "RWORD",
        "ROM_Q",
    ):
        q["MAP_" + key] = list(map(shift, banks["MAP"][key]))
    for key in ("SD", "LD", "BE", "WD", "F3", "OFF"):
        q["LANE_" + key] = list(map(shift, banks["LANE"][key]))
    for key in ("WE", "CLK", "Q", "A"):
        q["RAM_" + key] = list(map(shift, banks["RAM64"][key]))
    q["ROM"] = list(map(shift, rom["Q"]))
    q["AW"] = list(map(shift, rom["A"]))
    for name in ("KEYS", "VID_Q"):
        for pt in banks["MAP"][name]:
            x, y, z = shift(pt)
            m.on(x, y, z + 1, LEVER)
        q["MAP_" + name] = list(map(shift, banks["MAP"][name]))


def shift(pt):
    return tuple(a + b for a, b in zip(pt, BASE, strict=True))


def fetch(m, p, q):
    m.shade = "cyan_concrete"
    q["PC_Q"] = []
    for x in PC:
        m.blocks[x, 1, 143] = "wire"
        q["PC_Q"].append((x, 1, 142))
        wall(m, x + 1, 0, 143, "east")
        m.wire(x + 1, -1, 143)
        wall(m, x, -2, 143, "west")
        m.wire(x, -3, 143)
        route(m, (x, -3, 143), (x, -3, 0))
        drop(m, x, -3, 143, -71)
        route(m, (x, -71, 143), (x, -71, 210))
        # La otra línea de cada par corresponde a TMP.
        drop(m, x + 2, -15, 117, -71)
        route(m, (x + 2, -71, 117), (x + 2, -71, 210))
    m.shade = "orange_concrete"
    for i, pt in enumerate(p["IR_IN"]):
        x = pt[0]
        remove(m, pt)
        a = 244 + 2 * i
        z = 286 + 2 * i
        route(
            m,
            (a, -9, 392),
            (a, -9, 381),
            (a, -11, 379),
            (a, -11, z),
            (x + 2, -11, z),
            (x + 2, -11, 139),
        )
        m.shaft(x + 2, -11, 139, 33, True)
        m.rep(x + 1, 33, 139, "west")
        m.wire(x, 33, 139)
        m.rep(x, 33, 138, "north")
        m.rep(x, 33, 137, "north")
    q["IR_IN"] = [(x, 33, 136) for x in PC]


def stores(m, p):
    m.shade = "light_blue_concrete"
    for i, (x, y, z) in enumerate(p["SD"]):
        row = 109 - (x - 272) // 2
        t = 14 + 4 * i
        m.rep(x, 25, 117, "north")
        m.wire(x, 25, 116)
        m.wire(x - 1, 25, 116)
        m.wire(x - 2, 25, 116)
        m.wire(x - 2, 25, 115)
        if x > 272:
            remove(m, (x - 2, -15, 115))
            m.rep(x - 2, -15, 115, "north")
        drop(m, x - 2, 25, 115, -11, -1)
        m.wire(x - 1, -11, 115)
        drop(m, x - 1, -11, 115, -23, -1)
        route(m, (x - 1, -23, 115), (x - 1, -23, row), (t, -23, row))
        remove(m, (166, -23, row))
        m.rep(166, -23, row, "west")
        m.wire(t, -23, row)
        drop(m, t, -23, row, -27, -1)
        dest = 322 + 7 * (i % 8)
        route(m, (t, -27, row), (t, -27, 129), (t, -21, 135), (t, -21, dest))
        m.wire(t, -21, dest)
        h = -77 + 16 * (i // 8)
        drop(m, t, -21, dest, h)
        route(m, (t, h, dest), (152, h, dest))


def load_select(m, q):
    m.shade = "magenta_concrete"
    # OP=0010. El decodificador toma los mismos cuatro bits que MAP.
    _, o = pla(
        m,
        list("abcd"),
        [({"a": 0, "b": 1, "c": 0, "d": 0}, ["LOAD"])],
        ["LOAD"],
        (240, -52, 154),
    )
    q["LOAD"] = [o["LOAD"]]
    route(m, o["LOAD"], (240, -51, 170), (185, -51, 170))
    m.wire(185, -51, 170)
    route(m, (185, -51, 170), (159, -51, 170))
    m.wire(159, -51, 170)
    drop(m, 159, -51, 170, -83)
    route(m, (159, -83, 170), (159, -83, 152), (159, -86, 149), (159, -86, 120))
    m.rep(159, -86, 120, "north")
    route(m, (185, -51, 170), (185, -51, 160))
    m.shaft(185, -51, 160, -15, True)
    wall(m, 185, -15, 159, "north")
    route(m, (185, -15, 159), (185, -15, 155), (185, -13, 153), (185, -13, 120))
    m.rep(185, -13, 120, "north")
    for x, h in ((185, -13), (159, -86)):
        m.line((x, h, 119), (x, h, 48), range(9, 72, 12))
        for z in range(48, 111, 2):
            wall(m, x - 1, h - 1, z + 1, "west")
            m.wire(x - 1, h - 2, z + 1)


def loads(m, q):
    load_select(m, q)
    for i, (x, y, z) in enumerate(q["LANE_LD"]):
        a = 140 - 4 * i
        row = 110 - 2 * i
        route(m, (x, y, z), (a, y, z))
        m.wire(a, y, z)
        drop(m, a, y, z, -89)
        route(
            m, (a, -89, z), (a, -89, 230), (a, -88, 229), (a, -88, row), (158, -88, row)
        )
        mem.subtract(m, 158, -88, row, "east")
        route(m, (158, -88, row), (166, -88, row))
        # Salida de LD bajo el polvo de retorno. Las dos entradas se aíslan
        # antes de compartir ese bloque. Inicializar la torre con LD=0.
        del m.blocks[166, -16, row]
        m.shaft(166, -88, row, -16, True)
        for h in range(-85, -16, 4):
            m.blocks[166, h, row] = "redstone_torch[lit=false]"
        for c in range(162, 189):
            if c == 166:
                m.blocks[c, -15, row] = "wire"
            else:
                remove(m, (c, -15, row))
                if c == 184:
                    mem.subtract(m, c, -15, row, "west")
                elif c in (162, 165, 167, 177, 183, 185, 188):
                    m.rep(c, -15, row, "west")
                else:
                    m.wire(c, -15, row)


def build(program):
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
            "SD",
            "IR",
            "CLK",
            "entrada_RF",
            "entrada_CTRL",
            "entrada_STATE",
            "entrada_WE",
            "entrada_OP",
            "RF_WE",
            "B",
            "STORE",
        )
    }
    cpu.writeback(m, p, q)
    cpu.decode(m, p, q)
    # Los montantes IR de DEC atraviesan el plano B. Aislar a ambos lados
    # evita que el bloque alimentado por la antorcha active un bit de SD.
    for pt in q["DEC_IR"]:
        if pt[0] != 163:
            continue
        z = pt[2]
        for a in range(172, 197, 4):
            if "torch" in m.blocks.get((a, 40, z), ""):
                for row in (z - 1, z + 1):
                    if m.blocks.get((a, 41, row)) == "wire":
                        remove(m, (a, 41, row))
                        m.rep(a, 41, row, "east")
    cpu.commands(m, p)
    cpu.status(m)
    memory(m, program, q)
    fetch(m, p, q)
    stores(m, p)
    loads(m, q)
    controls(m, p, q)
    return m, q


def side(m, x, h, z, y):
    for a in range(y, h, -4):
        wall(m, x - 1, a - 1, z, "west")
        m.wire(x - 1, a - 2, z)
        wall(m, x, a - 3, z, "east")
        m.wire(x, a - 4, z)


def controls(m, p, q):
    m.shade = "yellow_concrete"
    for i in range(4):
        x = 424 + 4 * i
        t = 244 + 4 * i
        z = 124 + i * 2
        drop(m, x, 1, 8, -47, -1)
        route(m, (x, -47, 8), (x, -47, z), (t, -47, z), (t, -47, 148))
        m.wire(t, -47, 148)
        route(m, (t, -47, 148), (t, -47, 154))
        # Descenso lateral para no cortar el bus a la entrada del decodificador.
        side(m, t, -71, 148, -47)
        route(m, (t, -71, 148), (t, -71, 206))
    for i in range(3):
        x = 430 + 4 * i
        t = 260 + 4 * i
        z = 151 + 2 * i
        drop(m, x, 5, 140, -55, -1)
        route(m, (x, -55, 140), (x, -55, z), (t, -55, z), (t, -55, 174))
        m.wire(t, -55, 174)
        side(m, t, -71, 174, -55)
        route(m, (t, -71, 174), (t, -71, 204))
        m.rep(t, -71, 205, "south")
    m.rep(316, 13, 86, "south")
    m.wire(316, 13, 87)
    m.rep(317, 13, 87, "east")
    m.wire(318, 13, 87)
    drop(m, 318, 13, 87, -7)
    for i, x in enumerate((318, 322, 326)):
        if i == 0:
            route(m, (318, -7, 87), (318, -7, 34))
        else:
            # Sustituir un tramo del ramal de DEBUG por una toma regenerada.
            for z in (33, 34, 35):
                remove(m, (x, -7, z))
            for z in (33, 35):
                m.rep(x, -7, z, "north")
        m.wire(x, -7, 34)
        side(m, x, -39 if i else -111, 34, -7)
        if i:
            z = 42 + 2 * i
            t = 192 + i * 4
            route(m, (x, -39, 34), (x, -39, z), (t, -39, z), (t, -39, 146))
            m.wire(t, -39, 146)
            side(m, t, -67, 146, -39)
            route(m, (t, -67, 146), (t, -67, 162), (t, -69, 164), (t, -69, 210))
    # La habilitación regional llega a un comparador junto a WE.
    m.shade = "orange_concrete"
    route(m, (318, -111, 34), (318, -111, 304), (340, -111, 304))
    m.shaft(340, -111, 304, -79, True)
    route(m, (340, -79, 304), (343, -79, 304), (345, -77, 304), (352, -77, 304))
    mem.subtract(m, 352, -77, 304, "east")
    wall(m, 352, -76, 305, "east")
    m.wire(352, -77, 305)
    route(m, (352, -77, 304), (356, -77, 304))
    m.shade = "yellow_concrete"
    for i, key in enumerate(("FETCH_OK", "ALIGN_ERR", "MAP_ERR", "RAM_SEL")):
        x, y, z = q["MAP_" + key][0]
        m.line((x, y, z + 1), (x + 2, y, z + 1), [1])
        x += 2
        mem.drop(m, x, -83, 270, y)
        row = 274 + 2 * i
        if i == 3:
            mem.column(m, x, -83, 271, row - 1)
            mem.bridge(m, x, -83, row, [351], True)
            mem.column(m, 351, -87, row + 2, 304)
            m.shaft(351, -87, 305, -75, True)
        else:
            # Tres retornos separados debajo de la lógica de dirección.
            mem.column(m, x, -83, 271, row - 1)
            mem.bridge(m, x, -83, row, [196 + 4 * i], True)
            x = 196 + 4 * i
            row += 1
            drop(m, x, -87, row, -115)
            t = p[key][0][0]
            remove(m, p[key][0])
            route(m, (x, -115, row), (t, -115, row), (t, -115, 6))
            m.shaft(t, -115, 6, 17, True)
            route(m, (t, 17, 6), (t, 17, 9))
            q["CTRL_" + key] = [(t, 17, 9)]


def clock(m):
    m.shade = "red_concrete"

    def stage(x, y, z, to):
        nonlocal delay
        m.rep(x, y, z, to)
        delay += 1

    # CLK de CLOCK ya alimenta el polvo en (306,13,96).
    delay = 0
    m.wire(306, 13, 95)
    drop(m, 306, 13, 95, -11, -1)
    m.wire(306, -11, 96)
    delay += 12
    for x in range(307, 406):
        if x in range(307, 406, 13) or x == 405:
            stage(x, -11, 96, "east")
        else:
            m.wire(x, -11, 96)
    x, y, z = 406, -11, 96
    m.wire(x, y, z)
    stage(x, y, 97, "south")
    z = 105
    m.line((x, y, 98), (x, y, 105), [5])
    delay += 1
    while y > -109:
        for _ in range(min(9, y + 109)):
            y -= 1
            z += 1
            m.wire(x, y, z)
        z += 1
        m.wire(x, y, z)
        z += 1
        stage(x, y, z, "south")
        z += 1
        m.wire(x, y, z)
    for zz in range(z + 1, 334):
        if zz in range(z + 9, 333, 13) or zz == 332:
            stage(x, y, zz, "south")
        else:
            m.wire(x, y, zz)
    for a in range(405, 354, -1):
        if a in range(405, 354, -13) or a == 355:
            stage(a, y, 333, "west")
        else:
            m.wire(a, y, 333)
    m.shaft(354, y, 333, -77, True)
    delay += 16
    for zz in range(332, 311, -1):
        if zz in (332, 319):
            stage(354, -77, zz, "north")
        else:
            m.wire(354, -77, zz)
    stage(355, -77, 312, "east")
    # Los tres receptores de la placa anterior tienen 25 ticks de distribución.
    for coords, d in [
        ([(304, 14, z) for z in range(88, 72, -1)], "north"),
        ([(x, 13, 96) for x in range(307, 342)], "east"),
    ]:
        left = delay + 1 - 25
        for pt in coords:
            if left == 0:
                break
            if m.blocks[pt] != "wire":
                continue
            v = min(4, left)
            m.blocks[pt] = (
                f"repeater[delay={v},facing={'south' if d == 'north' else 'west'},locked=false,powered=false]"
            )
            left -= v
        assert left == 0, left
    return delay + 1


def display(m, q, signs):
    # Los bits bajos de RF.WD quedan junto a STEP. La fila sigue hacia el oeste.
    m.shade = "lime_concrete"
    q["DATO"] = []
    for i in range(32):
        z = 110 - 2 * i
        x = 286 - 2 * i
        for a in (153, 154, 155):
            remove(m, (a, -15, z))
        for a in (153, 155):
            m.rep(a, -15, z, "west")
        m.shaft(154, -15, z, -11, True)
        route(m, (154, -11, z), (x, -11, z), (x, -11, 1))
        for b in range(-2, 2):
            m.blocks[x, -12, b] = m.shade
            m.rep(x, -11, b, "north")
        m.put(x, -11, -3, cpu.LAMP)
        q["DATO"].append((x, -11, -3))
        if i < 8 or i % 4 == 0:
            m.put(x, -10, -3, "oak_sign[rotation=8,waterlogged=false]")
            signs.append(
                ((x, -10, -3), ["DATO", f"[{i}]", str(1 << i) if i < 8 else "", ""])
            )
    for x in range(223, 288):
        for z in range(-8, 1):
            if (x, -12, z) not in m.blocks:
                m.put(x, -12, z, "gray_concrete" if z == -8 else "light_gray_concrete")
        if (x, -11, -3) not in m.blocks:
            m.put(x, -11, -3, "black_concrete")


def generate(folder, program, monitor=True, export=False):
    folder.mkdir(parents=True, exist_ok=True)
    m, q = build(program)
    ck = clock(m)
    _, lights, signs = cpu.panel(m)
    q.update(lights)
    before = len(m.blocks)
    if monitor:
        display(m, q, signs)
    coste = len(m.blocks) - before
    keys = {k: [(x, -11, -3)] for k, x in cpu.KEYS.items()}
    for i in range(2, 9):
        q[f"x{i}"] = [(x, y, z + 4 * (i - 1)) for x, y, z in q["x1"]]
    for index in (0, 63):
        q[f"RAM{index}"] = [
            (
                367 + 5 * (index % 16),
                -81 + 16 * (i // 8) + 4 * (index // 16),
                324 + 7 * (i % 8),
            )
            for i in range(32)
        ]
    info = cpu.save(m, folder, "laboratorio", OFFSET, keys, q, signs)
    info.update(origen_mundial=WORLD, clk=ck, coste_visor=coste)
    ports = {name: info["sondas"]["MAP_" + name] for name in ("KEYS", "VID_Q")}
    data = {"ancho": 32, "laboratorio": info, "pines": ports}
    if export:
        for name in ("KEYS", "VID_Q"):
            for x, y, z in q["MAP_" + name]:
                remove(m, (x, y, z + 1))
        chip = cpu.save(
            m, folder, "CPU", OFFSET, {k: q["MAP_" + k] for k in ports}, lights, signs
        )
        data.update(chip)
        data.update(
            revision=1,
            origen=[0, 0, 0],
            paso=[n + 1 for n in chip["caja"]],
            caras={k: "entrada desde +Z" for k in ports},
        )
    (folder / "pines.json").write_text(json.dumps(data, indent=2) + "\n")
    print(info["caja"], len(m.blocks), ck)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--destino", type=Path, default=HERE)
    parser.add_argument("--programa", type=Path, default=HERE / "memoria.bin")
    parser.add_argument("--sin-visor", action="store_true")
    args = parser.parse_args()
    generate(args.destino, args.programa, monitor=not args.sin_visor, export=True)
