"""Montaje con direccionamiento real, CTRL, ROM256, RAM64 y LANE."""

import json

if __package__:
    from .generar import HERE, LAMP, LEVER, Board, design, subtract, wall
else:
    from generar import HERE, LAMP, LEVER, Board, design, subtract, wall

# isort: split

from EX.generar import macro
from ROM256.sponge import DIR

# Coordenadas relativas a MAP. El cableado de direcciones va bajo los bancos.
ORIGINS = {
    "MAP": (0, 23, 0),
    "CTRL": (-124, 1, 75),
    "RAM64": (168, 23, 64),
    "LANE": (-36, 23, 64),
    "ROM256": (21, 0, 183),
}
DX, DZ = 136, 56


def translate(pt):
    x, y, z = pt
    return x + DX, y, z + DZ


def place(m, name, origins, cartridge, count, memory):
    if name == "ROM":
        cells, pins = macro(str(cartridge.resolve()), "ROM")
    elif name == "RAM":
        # Insertar la matriz después de trasladar el cableado para evitar otra copia.
        cells, pins = {}, memory["pines"]
    elif name == "MAP" and cartridge:
        body, pins, _ = design(count, memory["bancos"] if memory else 1, 2)
        cells = body.blocks
    else:
        cells, pins = macro(name)
    ox, oy, oz = origins[name]

    def tr(pt):
        x, y, z = pt
        if name in ("ROM256", "ROM"):
            x, z = z, x
        return ox + x, oy + y, oz + z

    for pt, b in cells.items():
        if name in ("ROM256", "ROM"):
            for old, new in zip(
                ("north", "south", "east", "west"),
                ("west", "east", "south", "north"),
                strict=True,
            ):
                if "facing=" + old in b:
                    b = b.replace("facing=" + old, "facing=" + new)
                    break
        m.put(*tr(pt), b)
    if name == "ROM256":
        return {
            n: [tr(pins[f"{n}[{i}]"]) for i in range(w)]
            for n, w in (("A", 8), ("Q", 32))
        }
    return {
        n: [tr(pt) for pt in ([bus] if name == "RAM64" and n in ("CLK", "WE") else bus)]
        for n, bus in pins.items()
    }


def drop(m, x, h, z, top):
    m.wire(x, top, z)
    for y in range(top, h, -4):
        wall(m, x - 1, y - 1, z, "west")
        m.wire(x - 1, y - 2, z)
        wall(m, x, y - 3, z, "east")
        m.wire(x, y - 4, z)


def column(m, x, h, a, b):
    assert a != b
    m.line((x, h, a), (x, h, b), [*range(0, abs(a - b), 13), abs(a - b)])


def row(m, x, b, y, z):
    m.line((x, y, z), (b, y, z), [*range(0, abs(x - b), 13), abs(x - b)])


def bridge(m, x, h, z, taps, south):
    # Dos inversiones en las esquinas. El cruce ocupa tres alturas de polvo.
    sign = 1 if south else -1
    old = m.blocks.pop((x, h, z - sign))
    assert old.startswith("repeater")
    m.wire(x, h, z - sign)
    wall(m, x, h - 1, z, "south" if south else "north")
    m.wire(x, h - 2, z)
    for step, end in [(-1, min(taps)), (1, max(taps))]:
        if (end - x) * step <= 0:
            continue
        for col in range(x + step, end + step, step):
            if abs(col - x) % 12 == 7 and col not in taps:
                m.rep(col, h - 2, z, "west" if step == -1 else "east")
            else:
                m.wire(col, h - 2, z)
    for target in taps:
        wall(m, target, h - 3, z + 1, "south")
        m.wire(target, h - 4, z + 1)


def data(m, banks, rom, storage):
    a, ram, lane = [banks[k] for k in ("MAP", storage, "LANE")]
    m.shade = "cyan_concrete"
    for name in ("WD", "BE"):
        for (x, y, z), (u, v, w) in zip(lane[name], ram[name], strict=True):
            assert (y, z) == (v, w)
            row(m, x + 1, u - 1, y, z)
    m.shade = "light_blue_concrete"
    for a1, b1 in [(ram["Q"], a["RAM_Q"]), (a["RWORD"], lane["RWORD"])]:
        for (x, y, z), (u, v, w) in zip(a1, b1, strict=True):
            assert (y, z) == (v, w) and x == u + 2
            m.rep(x - 1, y, z, "west")
    m.shade = "purple_concrete"
    for (x, y, z), pt in zip(rom["Q"], a["ROM_Q"], strict=True):
        assert (x, y, z - 2) == pt
        m.rep(x, y, z - 1, "north")


def address(m, banks, p, aw, ram_aw, *, externo=False):
    a, c, l = [banks[k] for k in ("MAP", "CTRL", "LANE")]
    if len(ram_aw) > len(aw):
        raise ValueError(
            "El distribuidor requiere al menos tantos bits de ROM como de RAM"
        )
    m.shade = "lime_concrete"
    for i, (x, y, _) in enumerate(a["OP"] + a["F3"] + a["ADDR"][: 2 + len(aw)]):
        z = -10 - 2 * i
        if i < 7:
            if not externo:
                m.on(x, y, -5, LEVER)
                p["OP" if i < 4 else "F3"].append((x, y, -5))
            column(m, x, y, -4, -1)
            if externo and i < 4:
                continue
        else:
            column(m, x, y, -1, -5)
        drop(m, x, 18, -6, y)
        column(m, x, 18, -7, z + 1)
        if i < 4:
            taps = [c["OP"][i][0]]
        elif i < 7:
            taps = [l["F3"][i - 4][0]]
        elif i < 9:
            taps = [l["OFF"][i - 7][0]]
        else:
            taps = [aw[i - 9][0]]
            if i < 15:
                taps.append(152 - 4 * (i - 9))
            elif i - 9 < len(ram_aw):
                taps.append(156 + 2 * (i - 15))
        bridge(m, x, 18, z, taps, False)
        tx = taps[0]
        if i < 4:
            column(m, tx, 14, z + 2, 71)
            drop(m, tx, 6, 72, 14)
            column(m, tx, 6, 73, 77)
        elif i < 9:
            column(m, tx, 14, z + 2, 49)
            m.shaft(tx, 14, 50, 26, True)
            m.rep(tx, 26, 51, "south")
            for d in range(4):
                m.wire(tx, 26 + min(2, d), 52 + d)
            m.line((tx, 28, 56), (tx, 28, 63), [0, 4, 7])
        else:
            column(m, tx, 14, z + 2, 169)
            for d in range(11):
                m.wire(tx, 14 - min(9, d), 170 + d)
            column(m, tx, 5, 181, 182)
        if len(taps) > 1:
            tx = taps[1]
            stop = ram_aw[i - 9][2]
            column(m, tx, 14, z + 2, stop - 10)
            m.shaft(tx, 14, stop - 9, 26, True)
            m.rep(tx, 26, stop - 8, "south")
            for d in range(8):
                m.wire(tx, 26 + min(2, d), stop - 7 + d)
            row(m, tx + 1, 167, 28, stop)


def flags(m, banks):
    m.shade = "yellow_concrete"
    for j, name in enumerate(("FETCH_OK", "ALIGN_ERR", "MAP_ERR", "RAM_SEL")):
        x, y, z = banks["MAP"][name][0]
        rz = 64 + 2 * j
        m.line((x, y, z + 1), (x + 2, y, z + 1), [1])
        x += 2
        drop(m, x, 22, 60, y)
        column(m, x, 22, 61, rz - 1)
        target = 163 if name == "RAM_SEL" else banks["CTRL"][name][0][0]
        bridge(m, x, 22, rz, [target], True)
        if name == "RAM_SEL":
            column(m, target, 18, rz + 2, 94)
            m.shaft(target, 18, 95, 30, True)
        else:
            column(m, target, 18, rz + 2, 73)
            drop(m, target, 6, 74, 18)
            column(m, target, 6, 75, 77)
    for j, (x, y, z) in enumerate(banks["CTRL"]["PH"]):
        h = 22 + 4 * j
        m.rep(x, y, z + 1, "south")
        m.shaft(x, y, z + 2, h, True)
        tx = banks["MAP"]["PH"][j][0]
        stop = -46 - 3 * j
        column(m, x, h, z + 1, stop + 1)
        m.wire(x, h, stop)
        row(m, x + 1, tx - 1, h, stop)
        m.wire(tx, h, stop)
        column(m, tx, h, stop + 1, -21)
        m.shaft(tx, h, -20, 34, True)
        m.rep(tx, 34, -19, "south")
        for d in range(4):
            m.wire(tx, 34 + min(2, d), -18 + d)
        column(m, tx, 36, -14, -1)


def write_enable(m):
    # STORE AND RAM_SEL a la entrada WE, aislado de vídeo y de las otras regiones.
    m.shade = "orange_concrete"
    column(m, -120, 2, 154, 159)
    m.wire(-120, 2, 160)
    row(m, -119, 151, 2, 160)
    m.wire(152, 2, 160)
    column(m, 152, 2, 159, 95)
    m.shaft(152, 2, 94, 26, True)
    m.rep(153, 26, 94, "east")
    for d in range(5):
        m.wire(154 + d, 26 + min(d, 2), 94)
    row(m, 159, 163, 28, 94)
    subtract(m, 164, 28, 94, "east")
    wall(m, 164, 29, 95, "east")
    m.wire(164, 28, 95)
    row(m, 165, 167, 28, 94)


def clock(m, p):
    m.shade = "red_concrete"
    p["CLK"] = [(10, 4, 171)]
    m.on(10, 4, 171, LEVER)
    m.wire(10, 4, 170)
    row(m, 9, -127, 4, 170)
    # Compensar los 16 ticks de diferencia hasta la entrada de cada chip.
    for i in range(6):
        x = 9 - 13 * i
        del m.blocks[x, 4, 170]
        m.rep(x, 4, 170, "west", 4 if i < 5 else 2)
    m.wire(-128, 4, 170)
    column(m, -128, 4, 169, 142)
    m.wire(-128, 4, 141)
    row(m, -127, -125, 4, 141)
    row(m, 11, 165, 4, 170)
    m.wire(166, 4, 170)
    column(m, 166, 4, 169, 139)
    m.shaft(166, 4, 138, 28, True)
    column(m, 166, 28, 137, 103)
    m.wire(166, 28, 102)
    m.rep(167, 28, 102, "east")


def build(cartridge=None, ram=None):
    origins = ORIGINS.copy()
    storage, addr = "RAM64", "A"
    memory = None
    if ram:
        if not cartridge:
            raise ValueError("El montaje de RAM ampliada usa un cartucho ROM")
        memory = json.loads((ram / "pines.json").read_text())
        storage, addr = "RAM", "AW"
        del origins["RAM64"]
        origins[storage] = (168, 0, -DZ)
    if cartridge:
        count = json.loads((cartridge / "pines.json").read_text())["bancos"]
        program, port = "ROM", "AW"
        x, y, z = origins.pop("ROM256")
        origins[program] = (x - 4 * (count.bit_length() - 1), y, z)
    else:
        count = 1
        program, port = "ROM256", "A"
        chip = json.loads((HERE / "pines.json").read_text())
        if (chip["bancos_rom"], chip["bancos_ram"], chip["paso_datos"]) != (1, 1, 2):
            raise ValueError(
                "El montaje requiere MAP de paso 2 con un banco de cada tipo"
            )
    m = Board()
    banks = {
        name: place(m, name, origins, cartridge, count, memory) for name in origins
    }
    rom = banks[program]
    base = len(m.blocks)
    p = {"OP": [], "F3": []}
    data(m, banks, rom, storage)
    links = len(m.blocks) - base
    address(m, banks, p, rom[port], banks[storage][addr])
    flags(m, banks)
    write_enable(m)
    clock(m, p)
    probes = {}
    for chip, names in [
        (
            "MAP",
            ["ADDR", "FETCH_OK", "RAM_SEL", "VID_SEL", "MAP_ERR", "ALIGN_ERR", "RWORD"],
        ),
        ("LANE", ["WD", "BE", "LD"]),
        ("CTRL", ["PH", "CAUSE", "HALT", "RETIRE", "STORE", "RF_WE"]),
        (storage, ["WE", "Q"]),
        (program, ["Q"]),
    ]:
        for name in names:
            probes[chip if name == "Q" else name] = banks[chip][name]
    for chip, names in [
        ("CTRL", ("FETCH_OK", "ALIGN_ERR", "MAP_ERR", "OP")),
        (program, (port,)),
        ("LANE", ("OFF", "F3")),
        (storage, (addr,)),
        ("MAP", ("PH", "OP", "F3")),
    ]:
        for n in names:
            probes[chip + "_" + n] = banks[chip][n]
    for chip in ("CTRL", storage):
        probes["CLK_" + chip] = banks[chip]["CLK"]
    for chip, name, d in [
        ("MAP", "PC", "north"),
        ("MAP", "TMP", "north"),
        ("MAP", "VID_Q", "south"),
        ("MAP", "KEYS", "south"),
        ("CTRL", "RESET", "north"),
        ("LANE", "SD", "west"),
    ]:
        p[name] = []
        dx, dz = DIR[d]
        for x, y, z in banks[chip][name]:
            m.on(x + dx, y, z + dz, LEVER)
            p[name].append((x + dx, y, z + dz))
    for name, d in (
        ("LD", "west"),
        ("CAUSE", "south"),
        ("HALT", "south"),
        ("RETIRE", "south"),
    ):
        p[name] = []
        dx, dz = DIR[d]
        for x, y, z in probes[name]:
            m.rep(x + dx, y, z + dz, d)
            m.put(x + 2 * dx, y, z + 2 * dz, LAMP)
            p[name].append((x + 2 * dx, y, z + 2 * dz))
    out = Board()
    for pt, b in m.blocks.items():
        pos = translate(pt)
        assert min(pos) >= 0
        out.put(*pos, b)

    if ram:
        x, y, z = translate(origins[storage])
        cells, _ = macro(str(ram.resolve()), "RAM")
        base += len(cells)
        for (u, v, w), block in cells.items():
            out.put(x + u, y + v, z + w, block)

    def bus(d):
        return {n: list(map(translate, v)) for n, v in d.items()}

    return out, {
        "pines": bus(p),
        "sondas": bus(probes),
        "origenes": {n: translate(v) for n, v in origins.items()},
        "piezas": base,
        "enlaces_datos": links,
    }


def save():
    m, meta = build()
    meta.update(caja=m.save(HERE / "integracion.schem"), ocupados=len(m.blocks))
    path = HERE / "pines.json"
    info = json.loads(path.read_text())
    info["integracion"] = meta
    path.write_text(json.dumps(info, indent=2) + "\n")
    print(meta["caja"], meta["ocupados"], meta["piezas"], meta["enlaces_datos"])


if __name__ == "__main__":
    save()
