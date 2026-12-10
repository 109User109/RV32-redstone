"""Generador del expansor de inmediatos de la placa RV32I."""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from REG.generar import LAMP, LEVER, wall
from ROM256.sponge import Mundo

COLOR = "magenta_concrete"


class Circuit(Mundo):
    def put(self, x, y, z, block):
        super().put(x, y, z, COLOR if block == "stone" else block)


def sources(op):
    if op in (1, 2, 6):
        return list(range(20, 32)) + [31] * 20
    if op == 3:
        return [
            *range(7, 12),
            *range(25, 32),
        ] + [31] * 20
    if op == 4:
        return [
            None,
            *range(8, 12),
            *range(25, 31),
            7,
        ] + [31] * 20
    if op == 5:
        return [
            None,
            *range(21, 31),
            20,
            *range(12, 20),
        ] + [31] * 12
    return [None] * 12 + list(range(12, 32))


def terms():
    # Cada columna genera un producto IR[bit] AND (OP pertenece al conjunto).
    products = defaultdict(list)
    formats = [sources(op) for op in range(1, 9)]
    for out, signals in enumerate(zip(*formats, strict=True)):
        for src in sorted(set(signals) - {None}):
            enable = tuple(op for op, s in enumerate(signals, 1) if s == src)
            products[src, enable].append(out)
    return products


def design(style):
    m = Circuit()
    products = terms()
    order = list(range(7, 32))
    if style != "lineal":
        order = [
            7,
            20,
            8,
            21,
            9,
            22,
            10,
            23,
            11,
            24,
            25,
            26,
            27,
            28,
            29,
            30,
            31,
            *range(12, 20),
        ]
    keys = sorted(products, key=lambda k: (order.index(k[0]), k[1]))
    split = (
        next(i for i, k in enumerate(keys) if k[0] == 25) if style == "central" else 0
    )
    axis = 2 * split
    columns = {key: 2 * i + (18 if i >= split else 0) for i, key in enumerate(keys)}
    pins = {"OP": [], "IR": [None] * 32, "I": [None] * 32}
    # Literales de OP en el plano superior. Cada fila descarta un opcode si
    # alguna de las cuatro condiciones falla.
    for i in range(4):
        x = axis + 4 * i
        pins["OP"].append([x, 11, 0])
        m.rep(x, 11, 0, "south")
        m.put(x, 11, 1, COLOR)
        wall(m, x + 1, 11, 1, "east")
        m.wire(x + 2, 11, 1)
        for xx in (x, x + 2):
            for z in range(2, 21):
                if z in (2, 15):
                    m.rep(xx, 11, z, "south")
                else:
                    m.wire(xx, 11, z)
    for op in range(1, 9):
        z = 6 + 2 * (op - 1)
        taps = [axis + 4 * i + (0 if op >> i & 1 else 2) + 1 for i in range(4)]
        for x in taps:
            wall(m, x, 10, z, "east")
        selected = [x for key, x in columns.items() if op in key[1]]
        for x in range(min(*taps, *selected), max(*taps, *selected) + 1):
            if x == axis or x < axis and (axis - x) % 14 == 13:
                m.rep(x, 9, z, "west")
            elif x == axis + 16 or x > axis + 16 and (x - axis - 16) % 14 == 13:
                m.rep(x, 9, z, "east")
            else:
                m.wire(x, 9, z)
        for x in selected:
            wall(m, x, 8, z + 1, "south")
    # Cada salida elige una columna propia en la cara sur. Las sumas con
    # intervalos disjuntos reutilizan la misma fila física.
    # I[0..10] queda junto al campo de tipo I. I[11] comparte la
    # zona de IR[20], y cada salida superior queda junto al campo U.
    preferred = [*range(20, 31), 20, *range(12, 32)]
    destinations = {}
    for b, source in enumerate(preferred):
        key = next(
            k for k, outputs in products.items() if k[0] == source and b in outputs
        )
        destinations[b] = columns[key] + 1
    # Distribuir cada producto una sola vez permite que las tres líneas de
    # signo alimenten 20 salidas sin reservar una fila separada para cada bit.
    routes = []
    for key, bits in products.items():
        src = columns[key] + 1
        targets = [destinations[b] for b in bits]
        routes.append((min(src, *targets), max(src, *targets), key, src, targets))
    ends = []
    rows = {}
    for start, stop, key, _, _ in sorted(routes):
        slot = next((i for i, e in enumerate(ends) if e + 1 < start), len(ends))
        if slot == len(ends):
            ends.append(stop)
        else:
            ends[slot] = stop
        rows[key] = 32 + 2 * slot
    south = max(rows.values()) + 5
    for (src, ops), x in columns.items():
        for z in range(7 + 2 * (min(ops) - 1), 25):
            if z == 16:
                m.rep(x, 7, z, "south")
            else:
                m.wire(x, 7, z)
        wall(m, x, 6, 25, "south")
        wall(m, x, 6, 27, "north")
        for z in range(25, 28):
            m.wire(x, 5, z)
        m.rep(x, 5, 28, "south")
        m.put(x, 5, 29, COLOR)
        wall(m, x, 5, 30, "south")
        for z in range(31, rows[src, ops] + 1):
            if (z - 31) % 14 == 0:
                m.rep(x, 5, z, "south")
            else:
                m.wire(x, 5, z)
    for src in range(32):
        xs = [x for (bit, _), x in columns.items() if bit == src]
        x = min(xs) if xs else axis + 2 * src
        pins["IR"][src] = [x, 7, south]
        m.rep(x, 7, south, "north")
        if not xs:
            continue
        for z in range(south - 1, 28, -1):
            if (south - z) % 14 == 0:
                m.rep(x, 7, z, "north")
            else:
                m.wire(x, 7, z)
        # La antorcha de producto pasa por debajo de IR. El vidrio evita realimentación.
        m.blocks[x, 6, 30] = "glass"
        for xx in range(x, max(xs) + 1):
            m.wire(xx, 7, 28)
    for start, stop, key, src, targets in routes:
        z = rows[key]
        wall(m, src, 4, z, "east")
        for x in range(start, stop + 1):
            if abs(x - src) % 14 == 11:
                m.rep(x, 3, z, "west" if x < src else "east")
            else:
                m.wire(x, 3, z)
        for dest in targets:
            wall(m, dest, 2, z + 1, "south")
    for b, dest in destinations.items():
        taps = [rows[k] + 1 for k, bits in products.items() if b in bits]
        for z in range(min(taps), south):
            if z % 14 == 4:
                m.rep(dest, 1, z, "south")
            else:
                m.wire(dest, 1, z)
        m.rep(dest, 1, south, "south")
        pins["I"][b] = [dest, 1, south]
    return m, pins


def build_bench(chip, pins):
    m = Circuit()
    for (x, h, z), block in chip.blocks.items():
        m.put(x, h, z + 1, block)
    test = {name: [] for name in pins}
    probes = []
    for name, bus in pins.items():
        for x, h, z in bus:
            z += 1
            if name == "I":
                probes.append([x, h, z])
                m.rep(x, h, z + 1, "south")
                at = [x, h, z + 2]
                m.put(*at, LAMP)
            else:
                at = [x, h, z + (-1 if name == "OP" else 1)]
                m.on(*at, LEVER)
            test[name].append(at)
    return m, test, probes


def generate(folder, style):
    folder.mkdir(parents=True, exist_ok=True)
    chip, pins = design(style)
    bench, controls, probes = build_bench(chip, pins)
    box = chip.save(folder / "IMM.schem")
    info = {
        "ancho": 32,
        "revision": 1,
        "variante": style,
        "origen": [0, 0, 0],
        "material": COLOR,
        "caja": box,
        "ocupados": len(chip.blocks),
        "paso_con_aire": [n + 1 for n in box],
        "pines": pins,
        "caras": {"IR": "south", "OP": "north", "I": "south"},
        "ensayo": {
            "origen_IMM": [0, 0, 1],
            "caja": bench.save(folder / "ensayo.schem"),
            "ocupados": len(bench.blocks),
            "pines": controls,
            "sondas": probes,
        },
    }
    from IMM.integracion import build

    combined, test = build(chip, pins)
    info["integracion"] = {
        **test,
        "caja": combined.save(folder / "integracion.schem"),
        "ocupados": len(combined.blocks),
    }
    if style == "central":
        from IMM.laboratorio import build as laboratory

        info["laboratorio"] = laboratory(combined, test, folder)
    (folder / "pines.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--destino", type=Path, default=HERE)
    p.add_argument(
        "--variante", choices=("central", "intercalada", "lineal"), default="central"
    )
    a = p.parse_args()
    generate(a.destino, a.variante)
