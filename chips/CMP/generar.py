"""Comparador RV32 de doble interpretación. Los ejes de los buses siguen a RF."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from RF.generar import chip as register_file
from ROM256.sponge import OPP, Mundo

COLOR = "pink_concrete"
LEVER = "lever[face=floor,facing=north,powered=false]"
LAMP = "redstone_lamp[lit=false]"
OUT = ("EQ", "LT", "LTU")
FIRST = 4
END = 82
FRONT = 87


class Circuit(Mundo):
    def put(self, x, y, z, b):
        super().put(x, y, z, COLOR if b == "stone" else b)

    def torch(self, x, y, z, face):
        self.put(x, y, z, f"redstone_wall_torch[facing={face},lit=true]")

    def comp(self, x, y, z, to, subtract=False):
        mode = "subtract" if subtract else "compare"
        self.on(x, y, z, f"comparator[facing={OPP[to]},mode={mode},powered=false]")

    def tower(self, x, y, z, height):
        for dy in range(height + 1):
            if dy % 2:
                self.put(
                    x,
                    y + dy,
                    z,
                    f"redstone_torch[lit={'true' if dy % 4 == 1 else 'false'}]",
                )
            else:
                self.put(x, y + dy, z, COLOR)

    def rail(self, x, y, start, end, boosts=()):
        for z in range(start, end + 1):
            if z in boosts:
                self.rep(x, y, z, "south")
            else:
                self.wire(x, y, z)


def bit_cell(m, h, z):
    # A entra por debajo de B. Al subir dos bloques por vidrio llega con su polaridad original.
    m.rep(0, h + 1, z, "east")
    m.wire(1, h + 1, z)
    for x in (2, 3):
        m.put(x, h + x - 1, z, "glass")
        m.put(x, h + x, z, "wire")
    m.rep(4, h + 3, z, "east")
    m.tower(5, h + 3, z, 4)
    m.rep(0, h + 5, z, "east")
    m.tower(1, h + 5, z, 2)
    # Dos NOR detectan A=0,B=1 (menor) y A=1,B=0 (mayor).
    for y, dz in ((4, 1), (6, -1)):
        for x in (1, 5):
            m.torch(x, h + y + 1, z + dz, "south" if dz == 1 else "north")
        for x in (2, 3, 4):
            m.wire(x, h + y + 1, z + dz)
        m.torch(3, h + y, z + 2 * dz, "south" if dz == 1 else "north")
        m.rep(4, h + y, z + 2 * dz, "east")
        for x in range(5, 9):
            m.wire(x, h + y, z + 2 * dz)
        m.wire(8, h + y, z + dz)
    m.rep(9, h + 4, z + 1, "east")
    m.wire(9, h + 6, z - 1)
    m.rep(10, h + 6, z - 1, "east")
    m.put(11, h + 6, z - 1, COLOR)
    m.wire(11, h + 5, z - 1)
    m.rep(12, h + 5, z - 1, "east")
    m.put(13, h + 5, z - 1, COLOR)
    m.wire(13, h + 4, z - 1)
    m.rep(14, h + 4, z - 1, "east")


def group(m, h, lanes):
    # Un comparador intercalado conserva intensidad suficiente para el primer bit de cuatro.
    first, last = lanes[0], lanes[-1]
    for x, dz in ((10, 1), (15, -1)):
        for z in range(first + dz, last + dz + 1):
            if len(lanes) == 4 and z == first + dz + 1:
                m.comp(x, h + 4, z, "south")
            else:
                m.wire(x, h + 4, z)
    # Emparejar las intensidades exactas. Cada tramo de polvo se alimenta de un comparador.
    for x in range(11, 18):
        if x % 2:
            m.comp(x, h + 4, last + 1, "east")
        else:
            m.wire(x, h + 4, last + 1)
    for x in (16, 17):
        m.comp(x, h + 4, last - 1, "east")
    m.wire(18, h + 4, last - 1)
    m.comp(18, h + 4, last, "south")
    m.comp(18, h + 4, last + 1, "east", True)
    m.rep(19, h + 4, last + 1, "east")
    for x in range(20, 29):
        m.wire(x, h + 4, last + 1)
    m.rep(29, h + 4, last + 1, "east")
    m.tower(30, h + 4, last + 1, 4)
    m.rep(29, h + 8, last + 1, "west")

    # D del grupo es la unión digital de las dos pistas de discrepancias.
    for x, direction, dz in ((12, "south", 1), (18, "north", -1)):
        m.rep(x, h + 4, last + 2 * dz, direction)
        z = last + 3 * dz
        m.tower(x, h + 4, z, 4)
        m.rep(x + 1, h + 8, z, "east")
        for xx in range(x + 2, 23):
            m.wire(xx, h + 8, z)
    m.rail(22, h + 8, last - 3, last + 3)
    m.rep(23, h + 8, last - 1, "east")
    m.tower(24, h + 8, last - 1, 4)
    m.rep(25, h + 8, last - 1, "east")
    m.wire(26, h + 8, last - 1)
    m.rep(27, h + 8, last - 1, "east")
    m.rep(23, h + 12, last - 1, "west")


def floor(m, h, group_size, count):
    lanes = [FIRST + 5 * i for i in range(count)]
    for z in lanes:
        bit_cell(m, h, z)
    # El signo se incorpora en la etapa final, fuera de la prioridad de la magnitud.
    magnitude = lanes[:-1] if h else lanes
    # Evitar un grupo aislado de un bit entre dos grupos cuyo cableado lateral ocupa seis bloques.
    first_size = len(magnitude) % group_size or group_size
    groups = [magnitude[:first_size]]
    groups.extend(
        magnitude[i : i + group_size]
        for i in range(first_size, len(magnitude), group_size)
    )
    for g in groups:
        group(m, h, g)
    ends = {g[-1] for g in groups}
    # Menor del grupo domina. Cuando D=0 el comparador transmite el resultado inferior.
    for z in range(FIRST - 1, END + 1):
        if z + 1 in ends:
            m.comp(28, h + 8, z, "south", True)
        elif z in ends or z - 8 in ends and z - 1 not in ends:
            m.rep(28, h + 8, z, "south")
        else:
            m.wire(28, h + 8, z)
    # Diferencia de cualquiera de los grupos. Los repetidores no ocupan puntos de inyección.
    boosts = range(FIRST + 1, END, 15)
    m.rail(22, h + 12, FIRST - 1, END, boosts)


def rise(m, x, base):
    """Subida plegada en vidrio. La salida conserva el valor digital de entrada."""
    m.wire(x, base, FRONT)

    def glass(distance, height):
        m.put(x - distance, height - 1, FRONT, "glass")
        m.put(x - distance, height, FRONT, "wire")

    levels = (28 - base) // 4
    for level in range(levels + 1):
        y = base + 4 * level
        glass(3, y)
        if level % 2 == 0:
            glass(1, y)
            m.rep(x - 2, y, FRONT, "west")
            if level < levels:
                m.put(x - 4, y, FRONT, COLOR)
                m.put(x - 4, y + 1, FRONT, "wire")
                glass(3, y + 2)
                glass(2, y + 3)
        elif level < levels:
            for dy, dx in enumerate((2, 1, 0), 1):
                glass(dx, y + dy)
    m.rep(x - 3, 28, FRONT + 1, "south")
    m.put(x - 3, 28, FRONT + 2, COLOR)


def merge(m):
    # Una pista por condición. Todas llegan con polaridad positiva al plano superior.
    signals = {"SL": 9, "SG": 15, "HD": 22, "HL": 28, "LL": 34, "LD": 40}
    for x, dz in ((10, 1), (15, -1)):
        if dz == 1:
            m.rail(x, 16, FIRST + 5 * 15 + dz, END)
            x -= 1
            m.rail(x, 16, END, FRONT - 2)
        else:
            m.rail(x, 16, FIRST + 5 * 15 + dz, FRONT - 2)
        m.rep(x, 16, FRONT - 1, "south")
        rise(m, x, 16)
    for x, y in ((22, 24), (28, 20)):
        m.rail(x, y, END + 1, FRONT - 2)
        m.rep(x, y, FRONT - 1, "south")
        rise(m, x, y)
    for x, dest, y in ((28, 34, 8), (22, 40, 12)):
        m.rep(x, y, END + 1, "south")
        for xx in range(x, dest + 1):
            if xx == x + 10:
                m.rep(xx, y, END + 2, "east")
            else:
                m.wire(xx, y, END + 2)
        m.wire(dest, y, END + 3)
        m.rep(dest, y, FRONT - 1, "south")
        rise(m, dest, y)
    signals = {k: x - 3 for k, x in signals.items()}
    front = FRONT + 2
    for x in signals.values():
        m.torch(x + 1, 28, front, "east")
        m.wire(x + 2, 28, front)
        for xx in (x, x + 2):
            m.rep(xx, 28, front + 1, "south")
            m.rail(xx, 28, front + 2, front + 10)
    terms = [
        ({"LD": 0, "HD": 0, "SL": 0, "SG": 0}, ("EQ",)),
        ({"HL": 1, "SL": 0, "SG": 0}, ("LT", "LTU")),
        ({"LL": 1, "HD": 0, "SL": 0, "SG": 0}, ("LT", "LTU")),
        ({"SG": 1}, ("LT",)),
        ({"SL": 1}, ("LTU",)),
    ]
    outs = dict(zip(OUT, (41, 43, 45), strict=True))
    for i, (conditions, names) in enumerate(terms):
        z = front + 2 + 2 * i
        for key, value in conditions.items():
            m.torch(signals[key] + 1, 27, z, "east" if value else "west")
        for x in range(
            min(signals[k] + 1 for k in conditions), max(outs[k] for k in names) + 1
        ):
            if x in (17, 29, 40):
                m.rep(x, 26, z, "east")
            else:
                m.wire(x, 26, z)
        for name in names:
            m.torch(outs[name], 25, z + 1, "south")
    for x in outs.values():
        m.rail(x, 24, front + 3, front + 11)
        m.rep(x, 24, front + 12, "south")
    return {k: [[x, 24, front + 12]] for k, x in outs.items()}


def place(dest, source, offset):
    for (x, y, z), block in source.blocks.items():
        dest.put(x + offset[0], y + offset[1], z + offset[2], block)


def shifted(pts, offset):
    return [[x + offset[0], y + offset[1], z + offset[2]] for x, y, z in pts]


def loads(world, pins):
    lamps = {}
    for name in OUT:
        x, y, z = pins[name][0]
        world.rep(x, y, z + 1, "south")
        world.put(x, y, z + 2, LAMP)
        lamps[name] = [[x, y, z + 2]]
    return lamps


def integration(chip, pins, dest):
    world = Circuit()
    rf, rp = register_file(32, 16)
    rf_origin = (1, 0, 0)
    cmp_origin = (138, 4, 47)
    place(world, rf, rf_origin)
    place(world, chip, cmp_origin)
    controls = {}
    for name in ("RS1", "RS2", "RD", "WD", "WE", "CLK"):
        controls[name] = shifted(rp[name], (0, 0, 0))
        for pt in controls[name]:
            world.on(*pt, LEVER)
    for name in ("A", "B"):
        left = shifted(rp[name], rf_origin)
        right = shifted(pins[name], cmp_origin)
        for (x, y, z), pt in zip(left, right, strict=True):
            assert pt == [x + 3, y, z]
            world.rep(x + 1, y, z, "east")
            world.wire(x + 2, y, z)
    probes = {k: shifted(pins[k], cmp_origin) for k in OUT}
    # Cargas de ejecución: habilitación directa e invertida de los seis tipos de rama.
    for name, inverse in zip(OUT, ("NE", "GE", "GEU"), strict=True):
        x, y, z = probes[name][0]
        world.tower(x, y, z + 1, 2)
        for port, offset in ((name, 0), (inverse, 2)):
            # Arriba se lee el bloque alimentado por la antorcha inversora.
            world.rep(x, y + offset, z + 2, "south")
            world.put(x, y + offset, z + 3, LAMP)
            controls[port] = [[x, y + offset, z + 3]]
    return {
        "origen_RF": rf_origin,
        "origen_CMP": cmp_origin,
        "bloques_RF": len(rf.blocks),
        "caja": world.save(dest / "integracion.schem"),
        "ocupados": len(world.blocks),
        "pines": controls,
        "sondas": probes,
    }


def generate(dest, group_size):
    dest.mkdir(parents=True, exist_ok=True)
    chip = Circuit()
    for h in (0, 12):
        floor(chip, h, group_size, 16)
    pins = merge(chip)
    for name, y in (("A", 1), ("B", 5)):
        pins[name] = [[0, y + 12 * (i // 16), FIRST + 5 * (i % 16)] for i in range(32)]
    box = chip.save(dest / "CMP.schem")
    meta = {
        "revision": 1,
        "grupo": group_size,
        "origen": [0, 0, 0],
        "caja": box,
        "ocupados": len(chip.blocks),
        "paso_con_aire": [d + 1 for d in box],
        "pines": pins,
        "conexion": {
            key: ("salida sur +Z" if key in OUT else "entrada oeste -X") for key in pins
        },
    }
    bench = Circuit()
    place(bench, chip, (1, 0, 0))
    bp = {k: shifted(v, (1, 0, 0)) for k, v in pins.items()}
    test = loads(bench, bp)
    for name in ("A", "B"):
        test[name] = shifted(bp[name], (-1, 0, 0))
        for p in test[name]:
            bench.on(*p, LEVER)
    meta["ensayo"] = {
        "caja": bench.save(dest / "ensayo.schem"),
        "ocupados": len(bench.blocks),
        "pines": test,
        "sondas": {k: bp[k] for k in OUT},
    }
    meta["integracion"] = integration(chip, pins, dest)
    (dest / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--grupo", type=int, choices=(2, 3, 4), default=4)
    ap.add_argument("--destino", type=Path, default=HERE)
    a = ap.parse_args()
    generate(a.destino, a.grupo)
