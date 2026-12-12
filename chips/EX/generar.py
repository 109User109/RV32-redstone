"""EX RV32I. Ensambla los esquemas publicados y cablea el camino de ejecución."""

import argparse
import gzip
import json
import struct
from collections import defaultdict
from pathlib import Path

from cableado import COLOR, HERE, Board, cable, fan  # isort: split

from distribucion import Pieces, stacked
from filas import bars
from incremento import increment
from integracion import build
from logica import decode_terms, pla, word_terms
from REG.generar import LAMP, LEVER
from ROM256.sponge import DIR

PORTS = {
    "A": 32,
    "B": 32,
    "PC": 32,
    "I": 32,
    "OP": 4,
    "F3": 3,
    "ALT": 1,
    "Y": 32,
    "NPC": 32,
}


def macro(name, scheme=None):
    folder = HERE.parent / name
    raw = gzip.decompress((folder / ((scheme or name) + ".schem")).read_bytes())

    def pos(t, k):
        return (
            raw.index(bytes([t]) + struct.pack(">H", len(k)) + k.encode()) + 3 + len(k)
        )

    width, height, depth = [
        struct.unpack_from(">h", raw, pos(2, s))[0]
        for s in ("Width", "Height", "Length")
    ]
    off = pos(10, "Palette")
    palette = {}
    while raw[off] == 3:
        n = struct.unpack_from(">H", raw, off + 1)[0]
        value = raw[off + 3 : off + 3 + n].decode().removeprefix("minecraft:")
        i = struct.unpack_from(">i", raw, off + 3 + n)[0]
        off += 7 + n
        palette[i] = "wire" if value.startswith("redstone_wire[") else value
    off = pos(7, "BlockData") + 4
    assert len(palette) < 128 and palette[0] == "air", (
        "Se requiere una paleta Sponge con VarInt de un byte y aire en cero"
    )
    cells = {
        (i % width, i // (width * depth), i // width % depth): palette[b]
        for i, b in enumerate(raw[off : off + width * height * depth])
        if b
    }
    return cells, json.loads((folder / "pines.json").read_text())["pines"]


def install(m, name, origin, transpose=False):
    cells, pins = macro(name)
    ox, oy, oz = origin

    def tr(pt):
        x, y, z = pt
        return (ox + (z if transpose else x), oy + y, oz + (x if transpose else z))

    swap = {"north": "west", "east": "south", "west": "north", "south": "east"}
    for pt, block in cells.items():
        if transpose:
            for d in DIR:
                if "facing=" + d in block:
                    block = block.replace("facing=" + d, "facing=" + swap[d])
                    break
        m.put(*tr(pt), block)
    return {n: [tr(p) for p in bus] for n, bus in pins.items()}


def bus(net, i):
    return (net, i)


def one(net):
    return (net, 0)


def lateral(w, entries, side):
    step = 1 if side == "east" else -1
    turns = []
    for i, (name, (x, y, z), out) in enumerate(sorted(entries, key=lambda e: -e[1][2])):
        xx = step * ((step * x + 8 + 3) // 4 * 4 + 4 * i)
        pts = [(k, y, z) for k in range(x, xx + step, step)]
        cable(w.m, pts if out else pts[::-1])
        w.m.wire(xx, y, z)
        turns.append((name, (xx, y, z), out))
    fan(w, turns, "south")


def separate_adders(parts):
    variants = [
        ("alu", 8, "A", "d", "sum"),
        ("inc", 84, "PC", None, "pc4"),
        ("rel", 160, "PC", "I", "target"),
    ]
    for label, x, a, b, out in variants:
        w = parts.part(label)
        m = w.m
        if label == "inc":
            chip, pins = increment()
            for (xx, h, z), b0 in chip.blocks.items():
                m.put(x + xx, h, 402 + z, b0)
            p = {
                k: [(x + xx, h, 402 + z) for xx, h, z in pts] for k, pts in pins.items()
            }
        else:
            p = install(m, "ADD", (x, 0, 402))
        ins = [(bus(a, i), pt, False) for i, pt in enumerate(p["A"])]
        if b:
            ins += [(bus(b, i), pt, False) for i, pt in enumerate(p["B"])]

        fan(w, ins, "north")
        fan(w, [(bus(out, i), pt, True) for i, pt in enumerate(p["Y"])], "south")
        if label == "alu":
            lateral(w, [(one("sub"), p["SUB"][0], False)], "west")


def arithmetic(parts, shared):
    if shared:
        bars(parts.part("filas"), 72, 0)
    else:
        separate_adders(parts)
    w = parts.part("CMP")
    m = w.m
    p = install(m, "CMP", (244, 0, 402), True)
    fan(
        w,
        [
            (bus(net, i), pt, False)
            for port, net in (("A", "A"), ("B", "d"))
            for i, pt in enumerate(p[port])
        ],
        "north",
    )
    lateral(w, [(one(n), p[n][0], True) for n in ("EQ", "LT", "LTU")], "east")
    w = parts.part("SHIFT")
    m = w.m
    p = install(m, "SHIFT", (381, 0, 375))
    pins = (
        [(bus("A", i), pt, False) for i, pt in enumerate(p["A"])]
        + [(bus("shift", i), pt, True) for i, pt in enumerate(p["Y"])]
        + [(one("alt"), p["ARITH"][0], False)]
    )
    if shared:
        fan(w, [entry for entry in pins if entry[1][0] < 456], "north", west=True)
        pins = [entry for entry in pins if entry[1][0] >= 456]
    fan(w, pins, "north")
    lateral(
        w,
        [(bus("d", i), pt, False) for i, pt in enumerate(p["N"])]
        + [(one("f2"), p["RIGHT"][0], False)],
        "west",
    )


def separate_banks(parts, co):
    # Cuatro columnas idénticas de ocho bits. Los controles se reparten con
    # una sola torre por señal y por columna, sin duplicar un cable cada bit.
    templ = word_terms(0, False) + word_terms(1, False)
    src = list(dict.fromkeys(k for cond, _ in templ for k in cond))
    outs = list(dict.fromkeys(n for _, oo in templ for n in oo))
    ctrl = set(src) & set(co)
    for g, (ox, oz) in enumerate(((12, 172), (132, 172), (252, 172), (372, 172))):
        w = parts.part("bits" + str(g))
        m = w.m
        north = []
        south = []
        for floor in range(8):
            b = 8 * g + floor
            pi, po = pla(m, src, word_terms(b, False), outs, (ox, 8 * floor, oz))
            for name, (x, h, z) in pi.items():
                if name not in ctrl:
                    north.append((bus(name, b), (x, h, z), False))
                else:
                    if floor == 0:
                        north.append((one(name), (x, h, z - 2), False))
                        m.rep(x, h, z - 2, "south")
                    m.put(x, h, z - 1, COLOR)
                    if floor < 7:
                        for hh in range(h + 1, h + 8):
                            m.put(
                                x,
                                hh,
                                z - 1,
                                "redstone_torch[lit=true]" if (hh - h) % 2 else COLOR,
                            )
            for name, pt in po.items():
                south.append((bus(name, b), pt, True))
        fan(w, north, "north")
        fan(w, south, "south")


def planes(parts, shared):
    terms = decode_terms(shared)
    src = list(dict.fromkeys(k for cond, _ in terms for k in cond))
    outs = list(dict.fromkeys(n for _, oo in terms for n in oo))
    cs, ct, co = src, terms, outs
    if not shared:
        separate_banks(parts, co)
    # El control cabe en un hueco entre los bancos y el frente de datos.
    w = parts.part("control")
    m = w.m
    di, do = pla(m, cs, ct, co, (32, 0, 232))
    fan(w, [(one(k), pt, False) for k, pt in di.items()], "north")
    fan(w, [(one(k), pt, True) for k, pt in do.items()], "south")


def interface(w, shared=True):
    m = w.m
    p = {n: [] for n in PORTS}
    immediate = json.loads((HERE.parent / "IMM/pines.json").read_text())["pines"]["I"]
    inputpoints = []
    for n in ("A", "B", "I", "PC", "OP", "F3", "ALT"):
        for i in range(PORTS[n]):
            if n in ("A", "B"):
                x = 85 - 5 * (i % 16)
                h = (5 if n == "A" else 9) + 12 * (i // 16)
            elif n == "I":
                x = 140 + immediate[i][0]
                h = 1
            elif n == "PC":
                x = 248 + 4 * i
                h = 1
            else:
                x = {"OP": 384, "F3": 404, "ALT": 420}[n] + 4 * i
                h = 5
            pt = (x, h, 0)
            p[n].append(pt)
            m.rep(*pt, "south")
            key = (
                one(
                    {"OP": "op", "F3": "f", "ALT": "alt"}[n]
                    + (str(i) if n != "ALT" else "")
                )
                if n in ("OP", "F3", "ALT")
                else bus(n, i)
            )
            inputpoints.append((key, pt, True))
    for j, n in enumerate(("Y", "NPC")):
        for i in range(32):
            pt = (248 + 4 * i, 9 + 8 * j, 0)
            p[n].append(pt)
            m.rep(*pt, "north")
            inputpoints.append((bus(n, i), pt, False))
    if shared:
        # Pares de pines impares a paso 2. Cada uno gira un bloque hacia
        # la misma columna, en filas distintas. El segundo pasa por debajo.
        for i, (x, h, _) in enumerate(p["I"]):
            col = (x + 1) // 4 * 4
            end = 16 if x < col else 24
            path = [(x, h + max(0, min(3, z - end + 10)), z) for z in range(end - 4)]
            path.extend((col, 4, z) for z in range(end - 5, end + 1))
            cable(m, path)
            w.site(bus("I", i), path[-1], True)
        inputpoints = [entry for entry in inputpoints if entry[0][0] != "I"]
    fan(w, inputpoints, "south")
    return p


def generate(folder, shared):
    folder.mkdir(parents=True, exist_ok=True)
    parts = Pieces()
    p = interface(parts.part("interfaz"), shared)
    arithmetic(parts, shared)
    planes(parts, shared)
    if shared:
        places = {
            "interfaz": (24, 144, False),
            "SHIFT": (-200, -144, False),
            "CMP": (-244, -152, False),
            "control": (316, -24, False),
            "filas": (0, 344, False),
        }
    else:
        places = stacked(parts, 125, 3)
    w = parts.assemble(places)
    m = w.m
    dx, dz, *_ = places["interfaz"]
    p = {n: [(x + dx, y, z + dz) for x, y, z in pts] for n, pts in p.items()}
    wiring = w.connect(
        front=155 if shared else 0,
        compact=shared,
        back=places["filas"][1] - 11 if shared else None,
    )
    box = m.save(folder / "EX.schem")
    test = Board()
    for (x, h, z), b in m.blocks.items():
        test.put(x, h, z + 3, b)
    controls = defaultdict(list)
    probes = []
    for n, points in p.items():
        for x, h, z in points:
            if n in ("Y", "NPC"):
                probes.append((x, h, z + 3))
                test.rep(x, h, z + 2, "north")
                point = (x, h, z + 1)
                test.put(*point, LAMP)
            else:
                point = (x, h, z + 2)
                test.on(*point, LEVER)
            controls[n].append(point)
    data = {
        "ancho": 32,
        "revision": 3 if shared else 1,
        "origen": [0, 0, 0],
        "caja": box,
        "ocupados": len(m.blocks),
        "variante": "compartida" if shared else "dedicada",
        "paso_con_aire": [n + 1 for n in box],
        "pines": p,
        "cableado": wiring,
        "colocacion": places,
        "caras": {n: "north" for n in PORTS},
        "ensayo": {
            "origen_EX": [0, 0, 3],
            "caja": test.save(folder / "ensayo.schem"),
            "pines": controls,
            "sondas": probes,
            "ocupados": len(test.blocks),
        },
    }
    data["sentidos"] = {
        n: ("salida" if n in ("Y", "NPC") else "entrada") for n in PORTS
    }
    # La altura libre se mide después del ruteo, antes de añadir los vecinos.
    data["reservas"] = {}
    for name, (x0, x1, z0, z1) in {
        "DEC": (142, 224, -123, -52),
        "STATE": (246, 380, -80, -1),
    }.items():
        rect = (x0 + dx, x1 + dx, z0 + dz, z1 + dz)
        first = min(
            (
                y
                for x, y, z in m.blocks
                if rect[0] <= x <= rect[1] and rect[2] <= z <= rect[3]
            ),
            default=box[1],
        )
        data["reservas"][name] = {
            "xz_inclusivo": list(rect),
            "altura_libre_desde_y0": first,
        }
    data["integracion"], data["laboratorio"] = build(m, p, (dx, dz), macro, folder)
    (folder / "pines.json").write_text(json.dumps(data, indent=2) + "\n")
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--destino", type=Path, default=HERE)
    ap.add_argument(
        "--variante", choices=("compartida", "dedicada"), default="compartida"
    )
    a = ap.parse_args()
    r = generate(a.destino, a.variante == "compartida")
    print(r["caja"], r["ocupados"], r["cableado"])
