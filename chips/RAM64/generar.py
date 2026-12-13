"""RAM64 de redstone. Coordenadas XYZ y palabras little-endian."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "ROM256"))
from sponge import Mundo

COLOR = "orange_concrete"
LEVER = "lever[face=floor,facing=north,powered=false]"
LAMP = "redstone_lamp[lit=false]"
BITS = [48 + 7 * i for i in range(8)]
WE, BE, CLK = 30, 34, 38
PITCH = 4


class Circuit(Mundo):
    def put(self, x, y, z, block):
        super().put(x, y, z, COLOR if block == "stone" else block)

    def torch(self, x, y, z, direction):
        self.put(x, y, z, f"redstone_wall_torch[facing={direction},lit=true]")

    def tower(self, x, y, z, height):
        for d in range(height + 1):
            self.put(
                x,
                y + d,
                z,
                f"redstone_torch[lit={'true' if d % 4 == 1 else 'false'}]"
                if d % 2
                else COLOR,
            )


def bank(lanes, *, words=64, byte_count=4, extension=0):
    # En RAM se amplía la dirección antes del mismo tramo de lectura y escritura.
    addr = [1 + 4 * i for i in range(words.bit_length() - 1)]
    bits = [z + extension for z in BITS]
    we, be, clk = WE + extension, BE + extension, CLK + extension
    if (
        words < 2
        or lanes <= 0
        or words % lanes
        or words & (words - 1)
        or addr[-1] + 3 > 24 + extension
        or byte_count < 1
    ):
        raise ValueError("Geometría de la matriz de memoria inválida")
    m = Circuit()
    groups = words // lanes
    floors = byte_count * groups
    last = 11 + 5 * (lanes - 1)
    pins = {"A": [], "WD": [], "Q": [], "BE": []}

    def incoming(x, y, z, height):
        m.rep(x, y, z, "east")
        m.tower(x + 1, y, z, height)
        return [x, y, z]

    def control(y, z, levels):
        # Montante de vidrio: ocho bloques de ascenso por regeneración.
        def glass(x, h):
            m.put(x, h - 1, z, "glass")
            m.put(x, h, z, "wire")

        m.rep(0, y, z, "east")
        m.wire(1, y, z)
        for level in range(levels):
            h = y + 4 * level
            glass(4, h)
            m.put(5, h, z, COLOR)
            if level % 2 == 0:
                glass(2, h)
                m.rep(3, h, z, "east")
                if level < levels - 1:
                    m.put(5, h + 1, z, "wire")
                    glass(4, h + 2)
                    glass(3, h + 3)
            elif level < levels - 1:
                for dy, x in enumerate((3, 2, 1), 1):
                    glass(x, h + dy)
        return [0, y, z]

    for z in addr:
        pins["A"].append(control(5, z, floors))
    for name, z in [("WE", we), ("CLK", clk)]:
        pins[name] = control(5, z, floors)
    for byte in range(byte_count):
        y = byte * groups * PITCH
        h = (groups - 1) * PITCH
        pins["BE"].append(control(y + 5, be, groups))
        for z in bits:
            if extension:
                pins["WD"].append(control(y + 1, z, groups))
            else:
                pins["WD"].append(incoming(0, y + 1, z, h))
            m.tower(1, y + 1, z + 5, h)
            m.rep(0, y + 1 + h, z + 5, "west")
            pins["Q"].append([0, y + 1 + h, z + 5])

    def rail(y, z, start, stop, direction):
        for x in range(start, stop + 1):
            if x % 15 == 0 and x >= 15:
                m.rep(x, y, z, direction)
            else:
                m.wire(x, y, z)

    for deck in range(floors):
        y = PITCH * deck
        group = deck % groups
        for bit, z in enumerate(addr):
            choices = {
                (address >> bit) & 1
                for address in range(group * lanes, (group + 1) * lanes)
            }
            m.rep(6, y + 5, z, "east")
            m.put(7, y + 5, z, COLOR)
            for polarity in sorted(choices):
                literal = z if polarity else z + 2
                if not polarity:
                    m.torch(7, y + 5, z + 1, "south")
                    m.wire(7, y + 5, z + 2)
                m.rep(8, y + 5, literal, "east")
                rail(y + 5, literal, 9, last - 2, "east")
        # Los dos caminos de CLK coinciden hasta el ramal de retardo.
        for z in (we, be, clk):
            m.rep(6, y + 5, z, "east")
            m.put(7, y + 5, z, COLOR)
            m.rep(8, y + 5, z, "east")
            rail(y + 5, z, 9, last + 1, "east")
        m.torch(7, y + 5, clk + 1, "south")
        for z in range(clk + 2, clk + 5):
            m.wire(7, y + 5, z)
        m.rep(8, y + 5, clk + 4, "east", 4)
        rail(y + 5, clk + 4, 9, last + 1, "east")
        for z in bits:
            start = 6 if extension else 2
            m.rep(start, y + 1, z, "east")
            rail(y + 1, z, start + 1, last, "east")
            m.rep(2, y + 1, z + 5, "west")
            rail(y + 1, z + 5, 3, last, "west")
        for lane in range(lanes):
            a = group * lanes + lane
            x = 11 + 5 * lane
            read = x - 2
            write = x + 1
            for z in range(2, 25 + extension):
                if z % 16 == 0:
                    m.rep(read, y + 3, z, "south")
                else:
                    m.wire(read, y + 3, z)
            for bit, z in enumerate(addr):
                m.torch(read, y + 4, z + 1, "south" if (a >> bit) & 1 else "north")
            # Una única decodificación de dirección alimenta lectura y escritura.
            m.rep(read + 1, y + 3, 24 + extension, "east")
            m.wire(read + 2, y + 3, 24 + extension)
            for bus, start, end, boosts in ((read, 25, 26, ()), (write, 24, 45, (32,))):
                end += extension
                for z in range(start + extension, end - 1):
                    if z - extension in boosts:
                        m.rep(bus, y + 3, z, "south")
                    else:
                        m.wire(bus, y + 3, z)
                m.rep(bus, y + 3, end - 1, "south")
                m.put(bus, y + 3, end, COLOR)
                m.torch(bus, y + 3, end + 1, "south")
                for z in range(end + 2, bits[-1] + (4 if bus == read else 3)):
                    if z - extension in (40, 54, 68, 82, 96):
                        m.rep(bus, y + 3, z, "south")
                    else:
                        m.wire(bus, y + 3, z)
            for z in (we, be, clk, clk + 4):
                m.torch(
                    write,
                    y + 4,
                    z + 1 if z != clk + 4 else z - 1,
                    "south" if z != clk + 4 else "north",
                )
            for z in bits:
                m.rep(x, y + 1, z + 1, "south")
                m.rep(x, y + 1, z + 2, "south")  # Repetidor que almacena el bit
                m.rep(x + 1, y + 1, z + 2, "west")
                m.wire(x + 2, y + 1, z + 2)
                m.torch(x + 2, y + 2, z + 2, "east")
                m.on(
                    x,
                    y + 1,
                    z + 3,
                    "comparator[facing=north,mode=subtract,powered=false]",
                )
                m.wire(x - 1, y + 1, z + 3)
                m.torch(x - 1, y + 2, z + 3, "east")
                m.rep(x, y + 1, z + 4, "south")
    return m, pins


def compose(chip, pins, pair):
    m = Circuit()
    extent = max(x for x, y, z in chip.blocks)
    center = extent + 6 if pair else 0
    for sign in (-1, 1) if pair else (1,):
        for (x, y, z), b in chip.blocks.items():
            if sign < 0:
                b = (
                    b.replace("east", "TMP")
                    .replace("west", "east")
                    .replace("TMP", "west")
                )
            m.put(center + sign * (x + (6 if pair else 1)), y, z, b)
    p = {}
    for key in ("A", "WD", "BE", "CLK", "WE"):
        poses = pins[key] if key in ("A", "WD", "BE") else [pins[key]]
        p[key] = []
        for _, y, z in poses:
            p[key].append([center, y, z])
            m.on(center, y, z, LEVER)
            if pair and key != "WE":
                for dx in (*range(-5, 0), *range(1, 6)):
                    m.wire(center + dx, y, z)
        if key in ("CLK", "WE"):
            p[key] = p[key][0]
    p["Q"] = []
    p["pinQ"] = []
    if not pair:
        for _, y, z in pins["Q"]:
            p["Q"].append([0, y, z])
            p["pinQ"].append([1, y, z])
            m.put(0, y, z, LAMP)
        return m, p
    heights = sorted({y for _, y, _ in pins["Q"]})
    # Selección compartida: escalera para lectura y ramal inferior para WE.
    p["BANK"] = [center, 3, 43]
    m.on(*p["BANK"], LEVER)
    for z in range(29, 43):
        y = min(3, 1 + max(0, 31 - z, z - 40))
        m.wire(center, y, z)
    m.rep(center, 3, 28, "north")
    m.tower(center, 3, 27, 2)

    def stair(y, z):
        m.put(center, y - 1, z, "glass")
        m.put(center, y, z, "wire")

    stair(3, 44)
    for level in range(1, (heights[-1] + 2 - 3) // 4 + 1):
        base = 3 + 4 * (level - 1)
        path = (45, 44, 43, 44) if level % 2 else (43, 42, 41, 42)
        for dy, z in enumerate(path, 1):
            stair(base + dy, z)
        if level % 2 == 0:
            m.rep(center, base + 4, 43, "south")
            stair(base + 4, 44)
    for sign in (-1, 1):
        inward = "east" if sign < 0 else "west"
        outward = "west" if sign < 0 else "east"
        if sign < 0:
            m.torch(center - 1, 5, 27, "west")
        else:
            m.wire(center + 1, 5, 27)
        m.wire(center + sign, 5, 28)
        m.rep(center + sign, 5, 29, "south")
        m.on(
            center + sign,
            5,
            30,
            f"comparator[facing={inward},mode=subtract,powered=false]",
        )
        for i in range(2, 6):
            m.wire(center + sign * i, 5, 30)
        for y in heights:
            sy = y + 2
            m.rep(center + sign, sy, 44, outward)
            start = 44
            if sign < 0:
                m.put(center - 2, sy, 44, COLOR)
                m.torch(center - 2, sy, 45, "south")
                start = 46
            for z in range(start, BITS[-1] + 6):
                if z in (49, 63, 77, 91):
                    m.rep(center + sign * 2, sy, z, "south")
                else:
                    m.wire(center + sign * 2, sy, z)
            for wz in BITS:
                z = wz + 5
                m.put(center + sign * 5, y, z, COLOR)
                m.torch(center + sign * 4, y, z, inward)
                m.wire(center + sign * 3, y, z)
                m.torch(center + sign * 3, y + 1, z, outward)
                m.torch(center + sign * 2, y - 1, z, inward)
                m.rep(center + sign, y - 1, z, inward)
                m.put(center, y - 1, z, COLOR)
                m.rep(center, y - 1, z + 1, "south")
                m.on(center, y - 1, z + 2, LAMP)
    for _, y, z in pins["Q"]:
        p["pinQ"].append([center, y - 1, z + 1])
        p["Q"].append([center, y - 1, z + 2])
    return m, p


def generate(lanes, out):
    out.mkdir(parents=True, exist_ok=True)
    m, p = bank(lanes)
    info = dict(
        revision=1,
        filas=lanes,
        pines=p,
        origen=[0, 0, 0],
        material=COLOR,
        caja=m.save(out / "RAM64.schem"),
        ocupados=len(m.blocks),
    )
    probes = {}
    groups = 64 // lanes
    for name, address, bit in [("cercana", 0, 0), ("lejana", 63, 31)]:
        x = 11 + 5 * (address % lanes)
        y = PITCH * ((bit // 8) * groups + address // lanes) + 1
        z = BITS[bit % 8] + 2
        probes[name] = dict(
            direccion=address, bit=bit, celda=[x, y, z], bloqueo=[x + 1, y, z]
        )
    info["sondas_locales"] = probes
    info["caras"] = {key: "oeste (-X)" for key in p}
    info["sentidos"] = {key: ("salida -X" if key == "Q" else "entrada +X") for key in p}
    info["paso_reserva_XYZ"] = [d + 2 for d in info["caja"]]
    for name, pair in [("ensayo", False), ("pareja", True)]:
        w, pins = compose(m, p, pair)
        info[name] = dict(
            caja=w.save(out / (name + ".schem")), ocupados=len(w.blocks), pines=pins
        )
    width = info["caja"][0]
    info["pareja"]["instancias"] = [
        dict(banco=0, origen=[width - 1, 0, 0], transformacion="(-x,y,z)"),
        dict(banco=1, origen=[width + 11, 0, 0], transformacion="(x,y,z)"),
    ]
    info["pareja"]["paso_entre_cajas_X"] = width + 11
    info["pareja"]["enlaces"] = [
        "A[5:0], WD, BE y CLK comunes a las dos instancias",
        "WE0=WE AND !BANK; WE1=WE AND BANK",
        "BANK=0 selecciona Q0; BANK=1 selecciona Q1",
    ]
    (out / "pines.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--filas", type=int, choices=(8, 16, 32), default=16)
    ap.add_argument("--destino", type=Path, default=HERE)
    args = ap.parse_args()
    generate(args.filas, args.destino)
