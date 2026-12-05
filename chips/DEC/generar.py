"""Decodificador RV32I combinacional para MCHPRS 0.5.2."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ROM256.sponge import Mundo
from REG.generar import LEVER, LAMP, wall
from RF.generar import chip as register_file

COLOR = "light_blue_concrete"
OPCODES = (0x33, 0x13, 0x03, 0x23, 0x63, 0x6F, 0x67, 0x37, 0x17, 0x0F, 0x73)
FIELDS = {
    "RS1": range(15, 20),
    "RS2": range(20, 25),
    "RD": range(7, 12),
    "F3": range(12, 15),
    "ALT": [30],
}
PORTS = ("OP", "F3", "RS1", "RS2", "RD", "ALT", "BAD", "SYS")
F7_BASE = (25, 26, 27, 28, 29, 31)
SYS_EXTRA = (7, 8, 9, 10, 11, 15, 16, 17, 18, 19, 21, 22, 23, 24)


class Circuit(Mundo):
    def put(self, x, y, z, block):
        super().put(x, y, z, COLOR if block == "stone" else block)

    def stair(self, x, y, z):
        self.put(x, y - 1, z, "glass")
        self.put(x, y, z, "wire")


def conditions():
    """Cada fila reconoce una clase y las restricciones que la hacen válida."""
    f0 = {12: 0, 13: 0, 14: 0}
    f5 = {12: 1, 13: 0, 14: 1}
    base = {"f7": 0}
    normal = {**base, 30: 0}
    alt = {**base, 30: 1}
    system = {**normal, **f0, "extra": 0}
    return [
        (0, 0, normal),
        (0, 0, {**alt, **f0}),
        (0, 0, {**alt, **f5}),
        (1, 0, {12: 0}),
        (1, 0, {13: 1}),
        (1, 0, normal),
        (1, 0, {**alt, **f5}),
        (2, 0, {13: 0}),
        (2, 0, {12: 0, 13: 1, 14: 0}),
        (3, 0, {13: 0, 14: 0}),
        (3, 0, {12: 0, 14: 0}),
        (4, 0, {13: 0}),
        (4, 0, {14: 1}),
        (5, 0, {}),
        (6, 0, f0),
        (7, 0, {}),
        (8, 0, {}),
        (9, 0, f0),
        (10, 1, {**system, 20: 0}),
        (10, 2, {**system, 20: 1}),
    ]


def opcode_decoder(m, ir):
    """Once líneas de clase. El plano superior se pliega sobre el de validez."""
    for i in range(7):
        x = 12 - 2 * i
        ir[i] = [x, 7, 0]
        m.rep(x, 7, 0, "south")
        m.put(x, 7, 1, COLOR)
        m.put(x, 8, 1, "wire")
        for z in (2, 3, 4):
            m.stair(x, z + 7, z)
        row = 8 + 4 * i
        for z in range(5, row + 1):
            if z in (5, 17, 29):
                m.rep(x, 11, z, "south")
            else:
                m.wire(x, 11, z)
        for xx in range(x + 1, 15):
            if xx in (x + 1, 14):
                m.rep(xx, 11, row, "east")
            else:
                m.wire(xx, 11, row)
        m.put(15, 11, row, COLOR)
        if not all((op >> i) & 1 for op in OPCODES):
            wall(m, 15, 11, row + 1, "south")
            m.wire(15, 11, row + 2)
        for value in {op >> i & 1 for op in OPCODES}:
            z = row + 2 * (1 - value)
            last = max(
                18 + 2 * j for j, op in enumerate(OPCODES) if (op >> i & 1) == value
            )
            for xx in range(16, last + 1):
                if xx in (16, 29):
                    m.rep(xx, 11, z, "east")
                else:
                    m.wire(xx, 11, z)
    for j, op in enumerate(OPCODES):
        x = 18 + 2 * j
        taps = [9 + 4 * i + 2 * (1 - (op >> i & 1)) for i in range(7)]
        for z in taps:
            wall(m, x, 10, z, "south")
        for z in range(3, max(taps) + 1):
            if z in (14, 26):
                m.rep(x, 9, z, "north")
            else:
                m.wire(x, 9, z)
        wall(m, x, 8, 2, "north")
        m.wire(x, 7, 2)
        m.rep(x, 7, 3, "south")


def field_pin(m, pins, bit, x):
    pins["IR"][bit] = [x, 7, 0]
    m.rep(x, 7, 0, "south")
    m.put(x, 7, 1, COLOR)
    for name, bits in FIELDS.items():
        if bit not in bits:
            continue
        m.wire(x, 6, 1)
        wall(m, x, 5, 2, "south")
        m.wire(x, 4, 2)
        wall(m, x, 3, 1, "north")
        m.rep(x, 3, 0, "north")
        pins[name][bits.index(bit)] = [x, 3, 0]


def east_bank(m, pins, base, columns, starts):
    """Pines del RF: RD, RS1 y RS2 intercalados con paso seis en Z."""
    edge = base + 16
    addresses = [bit for i in range(5) for bit in (7 + i, 15 + i, 20 + i)]
    for name, bits, first, out in (
        ("extra", addresses, 4, base),
        ("f7", F7_BASE, 36, base + 6),
    ):
        for i, bit in enumerate(bits):
            z = first + 2 * i
            pins["IR"][bit] = [edge, 7, z]
            m.rep(edge, 7, z, "west")
            m.put(edge - 1, 7, z, COLOR)
            if bit != 20:
                m.rep(edge - 2, 7, z, "west")
            if name == "extra":
                m.wire(edge - 1, 6, z)
                wall(m, edge - 2, 5, z, "west")
                m.wire(edge - 2, 4, z)
                wall(m, edge - 1, 3, z, "east")
                m.rep(edge, 3, z, "east")
                if bit != 20:
                    m.blocks[edge - 2, 6, z] = "glass"
                field = ("RD", "RS1", "RS2")[i % 3]
                pins[field][i // 3] = [edge, 3, z]
        for dz in range(2 * len(bits) - 1):
            if dz % 12 == 9:
                m.rep(edge - 3, 7, first + dz, "north")
            else:
                m.wire(edge - 3, 7, first + dz)
        m.rep(edge - 4, 7, first, "west")
        m.put(edge - 5, 7, first, COLOR)
        wall(m, edge - 6, 7, first, "west")
        m.rep(edge - 7, 7, first, "west")
        for x in range(out, edge - 7):
            m.wire(x, 7, first)
        columns[name, 0] = out
        starts[out] = first + 1
    # IR[20] distingue ECALL y EBREAK; cruza por encima del detector de ceros.
    z = 8
    m.put(edge - 1, 8, z, "wire")
    m.stair(edge - 2, 9, z)
    m.rep(edge - 3, 9, z, "west")
    m.put(edge - 4, 9, z, COLOR)
    m.wire(edge - 4, 8, z)
    m.rep(edge - 5, 8, z, "west")
    m.put(edge - 6, 8, z, COLOR)
    m.wire(edge - 6, 7, z)
    wall(m, edge - 4, 9, z - 1, "north")
    m.wire(edge - 4, 9, z - 2)
    m.rep(edge - 5, 9, z - 2, "west")
    m.put(edge - 6, 9, z - 2, COLOR)
    m.wire(edge - 6, 8, z - 2)
    m.rep(edge - 7, 8, z - 2, "west")
    m.put(edge - 8, 8, z - 2, COLOR)
    m.wire(edge - 8, 7, z - 2)
    for value, x0, out, zz in (
        (0, edge - 8, base + 2, z - 2),
        (1, edge - 6, base + 4, z),
    ):
        for xx in range(out, x0):
            m.wire(xx, 7, zz)
        columns[20, value] = out
        starts[out] = zz + 1
    return edge


def design(style):
    grouped = style != "directas"
    m = Circuit()
    pins = {
        "IR": [None] * 32,
        **{name: [None] * len(bits) for name, bits in FIELDS.items()},
    }
    opcode_decoder(m, pins["IR"])
    rows = conditions()
    groups = {"f7": F7_BASE, "extra": SYS_EXTRA}
    if not grouped:
        rows = [
            (
                op,
                syscode,
                {i: v for k, v in fields.items() for i in groups.get(k, (k,))},
            )
            for op, syscode, fields in rows
        ]
    columns = {("op", j): 18 + 2 * j for j in range(len(OPCODES))}
    starts = {x: 4 for x in columns.values()}
    x = 40
    for key in (
        (12, 13, 14, 30) if style == "lateral" else (12, 13, 14, 30, 20, *groups)
    ):
        bits = groups.get(key, (key,))
        if grouped and key in groups:
            for i, bit in enumerate(bits):
                xx = x + 2 * i
                field_pin(m, pins, bit, xx)
                m.rep(xx, 7, 2, "south")
            for dx in range(2 * len(bits) - 1):
                if dx % 12 == 9:
                    m.rep(x + dx, 7, 3, "west")
                else:
                    m.wire(x + dx, 7, 3)
            m.rep(x, 7, 4, "south")
            m.put(x, 7, 5, COLOR)
            wall(m, x, 7, 6, "south")
            m.rep(x, 7, 7, "south")
            columns[key, 0] = x
            starts[x] = 8
            x += 2 * len(bits)
        else:
            for bit in bits:
                field_pin(m, pins, bit, x)
                values = {fields[bit] for _, _, fields in rows if bit in fields}
                if 1 in values:
                    m.rep(x, 7, 2, "south")
                    columns[bit, 1] = x
                    starts[x] = 3
                if 0 in values:
                    if 1 in values:
                        wall(m, x + 1, 7, 1, "east")
                        m.wire(x + 2, 7, 1)
                        m.wire(x + 2, 7, 2)
                        xx = x + 2
                    else:
                        wall(m, x, 7, 2, "south")
                        xx = x
                    m.rep(xx, 7, 3, "south")
                    columns[bit, 0] = xx
                    starts[xx] = 4
                x += 2 * len(values)

    edge = east_bank(m, pins, x, columns, starts) if style == "lateral" else None
    # OP y BAD se invierten a la salida. Si ninguna fila coincide, OP=15 y BAD=1.
    enc = [("OP", i) for i in range(4)] + [("BAD", 0), ("SYS", 0), ("SYS", 1)]
    last_use = {}
    for j, (op, syscode, fields) in enumerate(rows):
        z = 10 + 2 * j
        tests = [columns["op", op]] + [columns[k, v] for k, v in fields.items()]
        for xx in tests:
            wall(m, xx + 1, 6, z, "east")
            last_use[xx] = z
        picks = [
            2 * i
            for i, (name, bit) in enumerate(enc)
            if name == "BAD"
            or (name == "OP" and not op >> bit & 1)
            or (name == "SYS" and syscode >> bit & 1)
        ]
        for xx in range(min(picks), max(tests) + 2):
            if xx >= 14 and xx % 14 == 0:
                m.rep(xx, 5, z, "west")
            else:
                m.wire(xx, 5, z)
        for xx in picks:
            wall(m, xx, 4, z + 1, "south")
    if edge is not None:
        xx = columns["f7", 0]
        for z in range(10, 36):
            if z in (13, 25):
                m.rep(xx, 7, z, "north")
            else:
                m.wire(xx, 7, z)
    for xx, stop in last_use.items():
        for z in range(starts[xx], stop + 1):
            if z % 12 == 9:
                m.rep(xx, 7, z, "south")
            else:
                m.wire(xx, 7, z)
    end = 10 + 2 * len(rows)
    for i, (name, bit) in enumerate(enc):
        xx = 2 * i
        for z in range(11, end):
            if z in (22, 36):
                m.rep(xx, 3, z, "south")
            else:
                m.wire(xx, 3, z)
        m.rep(xx, 3, end, "south")
        if name == "SYS":
            m.wire(xx, 3, end + 1)
            m.wire(xx, 3, end + 2)
        else:
            m.put(xx, 3, end + 1, COLOR)
            wall(m, xx, 3, end + 2, "south")
        m.rep(xx, 3, end + 3, "south")
        pins.setdefault(name, []).append([xx, 3, end + 3])
    # La antorcha del puerto de campo queda bajo la pista de IR. El vidrio
    # sostiene esa pista sin devolverle la señal de la propia antorcha.
    for name in FIELDS:
        for xx, _, z in pins[name]:
            if z == 0 and m.blocks.get((xx, 6, 2)) == COLOR:
                m.blocks[xx, 6, 2] = "glass"
    # Ajusta el origen a la cara inferior de los soportes del conector.
    bottom = min(h for _, h, _ in m.blocks)
    m.blocks = {(x, h - bottom, z): b for (x, h, z), b in m.blocks.items()}
    pins = {name: [[x, h - bottom, z] for x, h, z in bus] for name, bus in pins.items()}
    return m, pins, edge


def face(name, point, edge):
    if name in ("IR", *FIELDS):
        return "east" if point[0] == edge else "north"
    return "south"


def integration(folder, chip, pins, edge):
    """Tres direcciones de cinco bits sobre la cara oeste del RF real."""
    world = Circuit()
    dec_origin = (0, 4, 2)
    rf_origin = (edge + 14, 0, 5)
    rf, rp = register_file(32, 16)

    def translate(point, origin):
        return [a + b for a, b in zip(point, origin, strict=True)]

    for source, origin in ((chip, dec_origin), (rf, rf_origin)):
        for pt, block in source.blocks.items():
            world.put(*translate(pt, origin), block)
    controls = {"IR": []}
    sondas = []
    for pt in pins["IR"]:
        xx, h, z = translate(pt, dec_origin)
        dx, dz = (1, 0) if pt[0] == edge else (0, -1)
        lever = [xx + dx, h, z + dz]
        world.on(*lever, LEVER)
        controls["IR"].append(lever)
    for name in ("RD", "RS1", "RS2"):
        for pa, pb in zip(pins[name], rp[name], strict=True):
            x, y, z = translate(pa, dec_origin)
            tx, ty, tz = translate(pb, rf_origin)
            assert tz == z and ty >= y
            world.rep(x + 1, y, z, "east")
            for xx in range(x + 2, tx - 1):
                world.stair(xx, min(y + max(0, xx - x - 3), ty), z)
            world.rep(tx - 1, ty, z, "east")
    for name in ("WD", "CLK", "WE", "A", "B"):
        controls[name] = []
        for pt in rp[name]:
            x, h, z = translate(pt, rf_origin)
            if name in ("A", "B"):
                world.rep(x + 1, h, z, "east")
                dest = [x + 2, h, z]
                world.put(*dest, LAMP)
                sondas.append([x, h, z])
            else:
                dest = [x - 1, h, z]
                world.on(*dest, LEVER)
            controls[name].append(dest)
    return {
        "origen_DEC": dec_origin,
        "origen_RF": rf_origin,
        "caja": world.save(folder / "integracion.schem"),
        "ocupados": len(world.blocks),
        "pines": controls,
        "sondas": sondas,
    }


def bench(chip, pins, edge, elevation=0):
    test = Circuit()
    for (x, h, z), block in chip.blocks.items():
        test.put(x, h + elevation, z + 2, block)
    controls = {k: [] for k in pins}
    probes = []
    for name in ("IR", *PORTS):
        for x, h, z in pins[name]:
            facing = face(name, [x, h, z], edge)
            dx, dz = {"north": (0, -1), "east": (1, 0), "south": (0, 1)}[facing]
            h += elevation
            z += 2
            if name == "IR":
                p = [x + dx, h, z + dz]
                test.on(*p, LEVER)
            else:
                probes.append([x, h, z])
                test.rep(x + dx, h, z + dz, facing)
                p = [x + 2 * dx, h, z + 2 * dz]
                test.put(*p, LAMP)
            controls[name].append(p)
    return test, controls, probes


def generate(folder, style):
    folder.mkdir(parents=True, exist_ok=True)
    chip, pins, edge = design(style)
    box = chip.save(folder / "DEC.schem")
    test, controls, probes = bench(chip, pins, edge)
    info = {
        "ancho": 32,
        "revision": 1,
        "material": COLOR,
        "origen": [0, 0, 0],
        "caja": box,
        "paso_con_aire": [v + 1 for v in box],
        "ocupados": len(chip.blocks),
        "pines": pins,
        "caras": {
            k: [face(k, point, edge) for point in points] for k, points in pins.items()
        },
        "ensayo": {
            "origen_chip": [0, 0, 2],
            "pines": controls,
            "sondas": probes,
            "caja": test.save(folder / "ensayo.schem"),
            "ocupados": len(test.blocks),
        },
    }
    if edge is not None:
        info["integracion"] = integration(folder, chip, pins, edge)
    (folder / "pines.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--destino", type=Path, default=HERE)
    ap.add_argument(
        "--variante", choices=("lateral", "lineal", "directas"), default="lateral"
    )
    args = ap.parse_args()
    generate(args.destino, args.variante)
