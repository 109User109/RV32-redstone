"""Bus de direcciones, permisos y retorno de datos del RV32I."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EX"))
from cableado import COLOR, Board  # isort: split

from EX.logica import pla
from REG.generar import LAMP, LEVER, wall
from ROM256.sponge import DIR, OPP

INPUTS = ("PH", "OP", "F3", "PC", "TMP", "RAM_Q", "ROM_Q", "VID_Q", "KEYS")
FLAGS = ("FETCH_OK", "ALIGN_ERR", "MAP_ERR", "RAM_SEL", "VID_SEL")
OUTPUTS = ("ADDR", "RWORD", *FLAGS)
# Las caras laterales de la sección de retorno encajan entre LANE y RAM64.
LEFT = 40
BASE = 64
DATA = 56
END = BASE + 117


def table(rom, ram):
    def region(base, capacity):
        return {f"a{i}": base >> i & 1 for i in range(capacity.bit_length() - 1, 32)}

    r = region(0, 1024 * rom)
    d = region(0x10000, 256 * ram)
    v = region(0x20000, 256)
    k = region(0x30000, 1)
    mem = {"op1": 1, "op2": 0, "op3": 0}
    load = dict(**mem, op0=0)
    word = {"f0": 0, "f1": 1, "f2": 0}
    return [
        (mem, ["bus"]),
        (dict(r, **load), ["valid"]),
        (dict(k, **load, **word), ["valid"]),
        (dict(r, a0=0, a1=0), ["FETCH_OK"]),
        (dict(mem, f0=1, f1=0, a0=1), ["ALIGN_ERR"]),
        (dict(mem, **word, a0=1), ["ALIGN_ERR"]),
        (dict(mem, **word, a1=1), ["ALIGN_ERR"]),
        (d, ["valid", "RAM_SEL", "other", "ram"]),
        (v, ["valid", "VID_SEL", "other", "vid"]),
        (k, ["other", "keys"]),
    ]


def subtract(m, x, y, z, direction):
    m.on(x, y, z, f"comparator[facing={OPP[direction]},mode=subtract,powered=false]")


def addresses(m, p, pi):
    # PH=0 elige PC. Los dos rieles de habilitación gobiernan 32 pares.
    m.shade = "yellow_concrete"
    for x in (8, 12):
        p["PH"].append((x, 13, 0))
        m.rep(x, 13, 0, "south")
    m.line((8, 13, 1), (12, 13, 1))
    m.rep(10, 13, 2, "south")
    m.put(10, 13, 3, COLOR)
    wall(m, 11, 13, 3, "east")
    m.line((10, 13, 4), (10, 13, 7), [0])
    for z, start in ((3, 12), (7, 11)):
        for x in range(start, pi["a31"][0] + 2):
            if x % 12 == 0:
                m.rep(x, 13, z, "east")
            else:
                m.wire(x, 13, z)
    for i in range(32):
        x = pi[f"a{i}"][0]
        for name, col, gate in (("PC", x, 4), ("TMP", x + 2, 8)):
            m.shade = "cyan_concrete" if name == "PC" else "light_blue_concrete"
            p[name].append((col, 11, 0))
            wall(m, x + 1, 12, gate, "south")
            m.wire(x + 1, 11, gate)
            for z in range(10):
                if z == gate:
                    subtract(m, col, 11, z, "south")
                elif z in (0, 4, 8, gate - 1):
                    m.rep(col, 11, z, "south")
                else:
                    m.wire(col, 11, z)
        m.shade = "lime_concrete"
        m.line((x, 11, 10), (x + 2, 11, 10))
        m.rep(x, 11, 11, "south")
        # Dos pares de antorchas entregan ADDR al norte bajo los operandos.
        for y in (11, 7):
            wall(m, x - 1, y - 1, 10, "west")
            m.wire(x - 1, y - 2, 10)
            wall(m, x, y - 3, 10, "east")
            m.wire(x, y - 4, 10)
        m.line((x, 3, 9), (x, 3, 0), [0, 9])
        p["ADDR"].append((x, 3, 0))


def decoder(m, p, rom, ram):
    controls = [f"op{i}" for i in range(4)] + [f"f{i}" for i in range(3)]
    m.shade = "yellow_concrete"
    signals = [
        "bus",
        "valid",
        "FETCH_OK",
        "ALIGN_ERR",
        "RAM_SEL",
        "VID_SEL",
        None,
        None,
        "other",
        "vid",
        "keys",
        "ram",
    ]
    pi, po = pla(
        m, controls + [f"a{i}" for i in range(32)], table(rom, ram), signals, (8, 6, 12)
    )
    addresses(m, p, pi)
    m.shade = "yellow_concrete"
    for name in controls:
        x, y, z = pi[name]
        m.line((x, y, 0), (x, y, z - 1), [0])
        p["OP" if name.startswith("op") else "F3"].append((x, y, 0))
    z = po["bus"][2]
    for key in ("bus", "valid"):
        m.wire(po[key][0], 7, z + 1)
    _, err = pla(
        m,
        ["bus", "valid"],
        [({"bus": 1, "valid": 0}, ["MAP_ERR"])],
        ["MAP_ERR"],
        (4, 2, z + 2),
    )
    po.update(err)
    for name in FLAGS:
        x, y, z = po[name]
        m.line((x, y, z + 1), (x, y, BASE - 6), [0, 12, BASE - 7 - z])
        p[name].append((x, y, BASE - 6))
    return po


def control(m, po, name, target, top):
    x, y, z = po[name]
    m.shade = "yellow_concrete"
    if name == "other":
        m.put(x, y, z + 1, COLOR)
        wall(m, x, y, z + 2, "south")
        z += 2
    m.line(
        (x, y, z + 1),
        (x, y, target - 1),
        [*range(0, target - z - 1, 13), target - z - 2],
    )
    m.shaft(x, y, target, top, True)
    return x


def read_bus(m, p, po, step):
    # Los bancos conservan el paso 7 de cada bit y el paso 16 de cada byte.
    vid = DATA + 32 * step + 4
    keys = vid + 8 * step + 4
    limit = keys + 8 * step + 6
    gate = BASE + 46
    start = control(m, po, "ram", gate, 63)
    for j in range(4):
        h = 13 + 16 * j
        m.line(
            (start + 1, h + 2, gate),
            (limit - 3, h + 2, gate),
            range(0, limit - 3 - start - 1, 13),
        )
        for z in range(gate + 1, BASE + 104):
            if (z - gate) % 14 == 2:
                m.rep(limit - 3, h + 2, z, "south")
            else:
                m.wire(limit - 3, h + 2, z)
        for k in range(8):
            z = BASE + 53 + 7 * k
            m.shade = "light_blue_concrete"
            m.rep(limit, h, z, "west")
            m.rep(limit - 1, h, z, "west")
            subtract(m, limit - 2, h, z, "west")
            wall(m, limit - 2, h + 1, z + 1, "east")
            m.wire(limit - 2, h, z + 1)
            m.rep(limit - 3, h, z, "west")
            p["RAM_Q"].append((limit, h, z))
            for x in range(limit - 4, LEFT - 1, -1):
                if x % 12 == 5 or x == LEFT:
                    m.rep(x, h, z, "west")
                else:
                    m.wire(x, h, z)
            p["RWORD"].append((LEFT, h, z))
    groups = [
        ("ROM_Q", "other", DATA, 32, 1),
        ("VID_Q", "vid", vid, 8, 4),
        ("KEYS", "keys", keys, 8, 1),
    ]
    for index, (name, signal, first, count, floors) in enumerate(groups):
        z = END - 3 - 3 * index
        ox = control(m, po, signal, z + 1, 11 + 16 * (floors - 1))
        for n in range(floors):
            y = 9 + 16 * n
            m.shade = "yellow_concrete"
            m.line(
                (ox + 1, y + 2, z + 1),
                (first + (count - 1) * step + 1, y + 2, z + 1),
                range(1, first + (count - 1) * step - ox, 12),
            )
            m.shade = ("purple_concrete", "lime_concrete", "orange_concrete")[index]
            for i in range(count):
                x = first + step * i
                p[name].append((x, y, END))
                wall(m, x + 1, y + 1, z, "north")
                m.wire(x + 1, y, z)
                m.line((x, y, END), (x, y, z + 1), [0, END - z - 1])
                subtract(m, x, y, z, "north")
                target = BASE + 51 + 7 * (i % 8)
                m.line(
                    (x, y, z - 1),
                    (x, y, target + 1),
                    [*range(0, z - target - 1, 12), z - target - 2],
                )
                h = 13 + 16 * (n + i // 8)
                m.shaft(x, y, target, h, True)
                m.rep(x, h, target + 1, "south")
    return limit


def design(rom, ram, step):
    m = Board()
    p = {n: [] for n in INPUTS + OUTPUTS}
    po = decoder(m, p, rom, ram)
    limit = read_bus(m, p, po, step)
    return m, p, limit


def generate(folder, rom, ram, step):
    folder.mkdir(parents=True, exist_ok=True)
    m, p, limit = design(rom, ram, step)
    box = m.save(folder / "MAP.schem")
    faces = {
        n: (
            "west"
            if n == "RWORD"
            else "east"
            if n == "RAM_Q"
            else "north"
            if n in ("PH", "OP", "F3", "PC", "TMP", "ADDR")
            else "south"
        )
        for n in p
    }
    meta = {
        "revision": 1,
        "ancho": 32,
        "origen": [0, 0, 0],
        "bancos_rom": rom,
        "bancos_ram": ram,
        "paso_datos": step,
        "caja": box,
        "ocupados": len(m.blocks),
        "paso_con_aire": [i + 1 for i in box],
        "pines": p,
        "caras": faces,
        "sentidos": {n: "entrada" if n in INPUTS else "salida" for n in p},
    }
    b = Board()
    pins = {n: [] for n in p}
    probes = {n: [] for n in OUTPUTS}
    for (x, y, z), block in m.blocks.items():
        b.put(x, y, z + 2, block)
    for name, points in p.items():
        d = faces[name]
        dx, dz = DIR[d]
        for x, y, z in points:
            z += 2
            pos = x + dx, y, z + dz
            if name in INPUTS:
                b.on(*pos, LEVER)
            else:
                probes[name].append((x, y, z))
                b.rep(*pos, d)
                pos = x + 2 * dx, y, z + 2 * dz
                b.put(*pos, LAMP)
            pins[name].append(pos)
    meta["ensayo"] = {
        "pines": pins,
        "sondas": probes,
        "caja": b.save(folder / "ensayo.schem"),
        "ocupados": len(b.blocks),
    }
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(box, len(m.blocks), limit)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--rom", type=int, choices=[1, 2, 4, 8, 16], default=1)
    a.add_argument("--ram", type=int, choices=[1, 2, 4, 8, 16, 32], default=1)
    a.add_argument("--paso", type=int, choices=[2, 4], default=2)
    a.add_argument("--destino", type=Path, default=HERE)
    args = a.parse_args()
    generate(args.destino, args.rom, args.ram, args.paso)
