"""Sumador/restador físico, con propagación simple o salto de acarreo por grupos."""

import argparse
import json
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ROM256"))
from sponge import Mundo

COLOR = "purple_concrete"
LEVER = "lever[face=floor,facing=north,powered=false]"
LAMP = "redstone_lamp[lit=false]"
PITCH = 12
FIRST = 5
DECK_PITCH = 6


class Circuit(Mundo):
    def put(self, x, y, z, b):
        super().put(x, y, z, COLOR if b == "stone" else b)

    def torch(self, x, y, z, facing):
        self.put(x, y, z, f"redstone_wall_torch[facing={facing},lit=true]")

    def comp(self, x, y, z):
        self.on(x, y, z, "comparator[facing=west,mode=subtract,powered=false]")

    def literals(self, x, h, front, end):
        """Distribuye el operando y su complemento por dos pistas paralelas."""
        self.rep(x, h, front, "south")
        self.put(x, h, front + 1, COLOR)
        self.torch(x + 1, h, front + 1, "east")
        self.wire(x + 2, h, front + 1)
        for rail in (x, x + 2):
            self.rep(rail, h, front + 2, "south")
            for z in range(front + 3, end + 1):
                self.wire(rail, h, z)

    def term(self, rails, state, h, z, taps):
        """Cada antorcha detecta una discrepancia. La fila activa sus salidas si coinciden todas."""
        for x, bit in zip(rails, state, strict=True):
            self.torch(x + 1, h - 1, z, "east" if bit else "west")
        for x in range(min(rails[0] + 1, *taps), max(rails[-1] + 1, *taps) + 1):
            self.wire(x, h - 2, z)
        for x in taps:
            self.torch(x, h - 3, z + 1, "south")


def operands(m, x, switchable=True):
    # Se distribuye !SUB a la tercera pista. La tabla calcula P y G con B' = B xor SUB.
    rails = [x, x + 4, x + 8]
    for start in rails[:2]:
        m.rep(start, 9, -2, "south")
        m.wire(start, 9, -1)
    if switchable:
        m.torch(rails[2], 10, -1, "south")
        m.wire(rails[2], 9, -1)
    else:
        rails = rails[:2]
    for start in rails:
        m.literals(start, 9, 0, 14)
    z = 4
    for a, b, add_mode in product((0, 1), repeat=3):
        if not switchable and not add_mode:
            continue
        effective = b ^ (1 - add_mode)
        if a or effective:
            target = x + (5 if a != effective else 9)
            m.term(rails, (a, b, add_mode) if switchable else (a, b), 9, z, [target])
            z += 2
    for rail in (x + 5, x + 9):
        for z in range(5, 16):
            m.wire(rail, 5, z)
        m.rep(rail, 5, 16, "south")
    m.put(x + 5, 5, 17, COLOR)
    m.torch(x + 5, 5, 18, "south")
    m.rep(x + 5, 5, 19, "south")
    m.rep(x + 5, 5, 20, "south")
    for z in (17, 18, 19):
        m.wire(x + 9, 5, z)
    m.rep(x + 9, 5, 20, "south")


def result_bit(m, x):
    # Llevar C y P por debajo de la cadena de acarreo y combinar ambos con XOR.
    m.rep(x + 1, 5, 22, "south")
    m.put(x + 1, 5, 23, COLOR)
    m.wire(x + 1, 4, 23)
    m.rep(x + 1, 4, 24, "south")
    m.put(x + 1, 4, 25, COLOR)
    m.wire(x + 1, 3, 25)

    m.wire(x + 5, 4, 17)
    m.rep(x + 5, 4, 18, "south")
    m.put(x + 5, 4, 19, COLOR)
    m.wire(x + 5, 3, 19)
    m.rep(x + 5, 3, 20, "south")
    for z in range(21, 26):
        m.wire(x + 5, 3, z)

    # XOR en un solo plano. La señal NOR común inhibe ambas antorchas
    # cuando C=P=0. Cuando C y P difieren, solo una antorcha conduce.
    for rail_dx, tap_dx, inward, outward in (
        (1, 2, "east", "west"),
        (5, 4, "west", "east"),
    ):
        lane = x + rail_dx
        inside = x + tap_dx
        m.rep(lane, 3, 26, "south")
        m.wire(lane, 3, 27)
        m.rep(inside, 3, 27, inward)
        m.rep(lane, 3, 28, "south")
        m.put(lane, 3, 29, COLOR)
        m.rep(inside, 3, 29, outward)
        m.torch(lane, 3, 30, "south")
    m.put(x + 3, 3, 27, COLOR)
    m.torch(x + 3, 3, 28, "south")
    m.wire(x + 3, 3, 29)
    for dx in range(1, 6):
        m.wire(x + dx, 3, 31)
    for z in (32, 33):
        m.wire(x + 3, 3, z)
    m.rep(x + 3, 3, 34, "south")


def carry(m, x, last):
    # C' = G OR (P AND C). La salida regenerada también aísla la siguiente celda.
    for dx in range(12 if not last else 11):
        if dx == 5:
            m.comp(x + dx, 5, 21)
        elif dx == 6:
            m.rep(x + dx, 5, 21, "east")
        else:
            m.wire(x + dx, 5, 21)


def bypass(m, start, size, vertical=False, final=False):
    """Línea rápida. Cada grupo incorpora su salida local y puede transmitir su entrada."""
    last = start + (size - 1) * PITCH
    # Volver de la línea rápida a la entrada local.
    m.rep(start, 7, 29, "north")
    m.put(start, 7, 28, COLOR)
    for z in range(23, 29):
        m.wire(start, 6, z)
    m.rep(start, 6, 22, "north")
    m.put(start, 6, 21, COLOR)
    if final:
        m.wire(start, 7, 30)
        return
    # Si todos los bits propagan, aislar la ruta lenta también en la bajada.
    m.rep(last + 10, 5, 22, "south")
    for z in (23, 24):
        m.wire(last + 10, 5, z)
    m.on(last + 10, 5, 25, "comparator[facing=north,mode=subtract,powered=false]")
    m.wire(last + 10, 5, 26)
    for z, h in ((27, 6), (28, 7)):
        m.put(last + 10, h - 1, z, "glass")
        m.put(last + 10, h, z, "wire")
    m.rep(last + 10, 7, 29, "south")
    for x in range(start, last + 12):
        lane = (x - start) % PITCH
        if lane == 5:
            m.put(x, 6, 17, "redstone_torch[lit=true]")
            m.put(x, 7, 17, COLOR)
            m.rep(x, 7, 18, "south")
        if start + 5 <= x <= last + 9:
            if lane == 2:
                m.rep(x, 7, 19, "east")
            else:
                m.wire(x, 7, 19)
        if x in (last + 7, last + 9):
            m.rep(x, 7, 20, "south")
            for z in range(21, (26 if vertical else 29) if x == last + 7 else 25):
                m.wire(x, 7, z)
        if x == last + 9:
            m.torch(x, 6, 25, "south")
            m.wire(x, 5, 25)
        if vertical:
            continue
        if x == last + 7:
            m.rep(x, 7, 29, "south")
            m.comp(x, 7, 30)
        elif x == last + 8 or lane == 2:
            m.rep(x, 7, 30, "east")
        else:
            m.wire(x, 7, 30)
    if vertical:
        # Devolver la inhibición y el acarreo generado a la cabecera del grupo.
        m.rep(last + 7, 7, 26, "south")
        for z in (30, 31, 32):
            m.wire(last + 10, 7, z)
        for z, endpoint in ((27, last + 7), (33, last + 10)):
            for x in range(start + 2, endpoint + 1):
                if (endpoint - x) % 16 == 12:
                    m.rep(x, 7, z, "west")
                else:
                    m.wire(x, 7, z)
        m.rep(start + 2, 7, 28, "south")
        for z in (29, 30, 31):
            m.wire(start + 2, 7, z)
        m.rep(start + 1, 7, 31, "west")
        m.wire(start, 7, 30)
        m.on(start, 7, 31, "comparator[facing=north,mode=subtract,powered=false]")
        m.rep(start, 7, 32, "south")
        m.rep(start + 1, 7, 33, "west")
        m.put(start, 7, 33, COLOR)


def glass_wire(m, x, y, z):
    m.put(x, y - 1, z, "glass")
    m.put(x, y, z, "wire")


def sub_riser(m, decks):
    """Una toma regenerada por piso. La subida cabe en el margen oeste."""
    for deck in range(decks):
        h = 11 + DECK_PITCH * deck
        glass_wire(m, -3, h, -2)
        m.rep(-2, h, -2, "east")
        glass_wire(m, -1, h, -2)
        if deck + 1 == decks:
            break
        m.put(0, h, -2, COLOR)
        m.put(0, h + 1, -2, "wire")
        path = [
            (-1, -2),
            (-2, -2),
            (-3, -2),
            (-4, -2),
        ]
        for dy, (x, z) in enumerate(path, 2):
            glass_wire(m, x, h + dy, z)


def partition(width, group):
    if group >= width:
        return [width]
    count = (width + group - 1) // group
    ends = width - (count - 2) * group
    return [ends // 2] + [group] * (count - 2) + [ends - ends // 2]


def folded(width, group, switchable=True):
    m = Circuit()
    pins = {"A": [], "B": [], "SUB": [[-5, 11, -2]], "Y": []}
    sizes = partition(width, group)
    decks = len(sizes)
    if switchable:
        m.rep(-5, 11, -2, "east")
        m.wire(-4, 11, -2)
        sub_riser(m, decks)
    for deck, size in enumerate(sizes):
        dh = DECK_PITCH * deck
        part = Circuit()
        # Repartir SUB a cada celda del grupo.
        if switchable:
            part.put(0, 11, -2, COLOR)
            part.rep(1, 11, -2, "east")
            part.put(2, 11, -2, COLOR)
            for x in range(3, FIRST + (size - 1) * PITCH + 9):
                if x % 16 == 3 and (x - FIRST) % PITCH != 8:
                    part.rep(x, 11, -2, "east")
                else:
                    part.wire(x, 11, -2)
        for i in range(size):
            x = FIRST + i * PITCH
            operands(part, x, switchable)
            result_bit(part, x)
            carry(part, x, i == size - 1)
            for name, pt in (
                ("A", [x, 9 + dh, -2]),
                ("B", [x + 4, 9 + dh, -2]),
                ("Y", [x + 3, 3 + dh, 34]),
            ):
                pins[name].append(pt)
        final = deck == decks - 1
        bypass(part, FIRST, size, True, final)
        if not final:
            part.wire(FIRST - 1, 7, 33)
            part.wire(3, 7, 33)
            # Escalera de vidrio dentro del margen oeste. Entrada y salida quedan
            # en líneas distintas para aislar eléctricamente dos pisos sucesivos.
            path = [
                (2, 33),
                (1, 33),
                (1, 32),
                (1, 31),
                (1, 30),
                (2, 30),
            ]
            for dy, (x, z) in enumerate(path, 1):
                glass_wire(part, x, 7 + dy, z)
            part.rep(3, 7 + DECK_PITCH, 30, "east")
            part.wire(4, 7 + DECK_PITCH, 30)
        for (x, y, z), block in part.blocks.items():
            m.put(x, y + dh, z, block)
    # La primera entrada de acarreo es el mismo SUB que invierte B.
    if switchable:
        for h, z in ((10, -2), (9, 0), (8, 2)):
            m.wire(2, h, z)
            m.rep(2, h, z + 1, "south")
            m.put(2, h, z + 2, COLOR)
        for z in range(4, 31):
            if z in (12, 24):
                m.rep(2, 7, z, "south")
            else:
                m.wire(2, 7, z)
        m.wire(3, 7, 30)
        m.rep(4, 7, 30, "east")
    return m, pins


def design(width, group):
    m = Circuit()
    pins = {"A": [], "B": [], "SUB": [[0, 11, -2]], "Y": []}
    m.rep(0, 11, -2, "east")
    m.put(1, 11, -2, COLOR)
    for x in range(2, FIRST + (width - 1) * PITCH + 9):
        if x % PITCH == 3:
            m.rep(x, 11, -2, "east")
        else:
            m.wire(x, 11, -2)

    speed = group > 1
    h, z = 11, -2
    height, line = (7, 30) if speed else (5, 21)
    while h > height:
        h -= 1
        m.wire(1, h, z)
        if h > height:
            m.rep(1, h, z + 1, "south")
            z += 2
            m.put(1, h, z, COLOR)
    for zz in range(z + 1, line + 1):
        if zz in (12, 24):
            m.rep(1, h, zz, "south")
        else:
            m.wire(1, h, zz)
    for x in range(2, FIRST):
        if x == 3:
            m.rep(x, h, line, "east")
        else:
            m.wire(x, h, line)

    for i in range(width):
        x = FIRST + PITCH * i
        operands(m, x)
        result_bit(m, x)
        carry(m, x, (speed and (i + 1) % group == 0) or i == width - 1)
        for name, point in (
            ("A", [x, 9, -2]),
            ("B", [x + 4, 9, -2]),
            ("Y", [x + 3, 3, 34]),
        ):
            pins[name].append(point)
    if speed:
        for i in range(0, width, group):
            bypass(m, FIRST + i * PITCH, min(group, width - i))
    return m, pins


def pair(folder, chip, pins):
    """Y del primer chip alimenta A del segundo. Un REG captura el bit de signo."""
    sys.path.insert(0, str(HERE.parent))
    from REG.generar import register

    world = Circuit()
    controls = {}
    bus_offset = pins["A"][0][1] - pins["Y"][0][1]
    origins = [[1, bus_offset, 1], [4, 0, 40]]

    def place(source, origin):
        for (x, y, z), block in source.blocks.items():
            world.put(x + origin[0], y + origin[1], z + origin[2], block)

    def shift(point, origin):
        return [a + b for a, b in zip(point, origin, strict=True)]

    for stage, origin in enumerate(origins):
        place(chip, origin)
        for name in ("A", "B", "SUB") if stage == 0 else ("B", "SUB"):
            dest = controls.setdefault(name + str(stage + 1), [])
            for point in pins[name]:
                x, y, z = shift(point, origin)
                p = [x - 1, y, z] if name == "SUB" else [x, y, z - 1]
                world.on(*p, LEVER)
                dest.append(p)
    for source, target in zip(pins["Y"], pins["A"], strict=True):
        x, y, z = shift(source, origins[0])
        tx, ty, tz = shift(target, origins[1])
        assert (x, y) == (tx, ty) and tz == z + 3
        world.rep(x, y, z + 1, "south")
        world.wire(x, y, z + 2)
    outputs = [shift(p, origins[1]) for p in pins["Y"]]
    controls["Y"] = []
    for x, y, z in outputs:
        world.wire(x, y, z + 1)
        world.rep(x, y, z + 2, "south")
        world.put(x, y, z + 3, LAMP)
        controls["Y"].append([x, y, z + 3])
    # La lámpara por sí sola no retransmite datos. El pin también alimenta la rama de captura.
    x, y, z = outputs[-1]
    world.rep(x + 1, y, z + 1, "east")
    world.wire(x + 2, y, z + 1)
    # La derivación tiene su propio repetidor de aislamiento.
    reg, rp = register(1, 1)
    origin = [x + 2 - rp["D"][0][0], y - 1, z + 5]
    world.wire(x + 2, y, z + 2)
    world.wire(x + 2, y, z + 3)
    world.wire(x + 2, y, z + 4)
    place(reg, origin)
    for name in ("CLK", "EN"):
        bx, by, bz = shift(rp[name], origin)
        controls[name] = [[bx, by, bz - 1]]
        world.on(bx, by, bz - 1, LEVER)
    bx, by, bz = shift(rp["Q"][0], origin)
    world.put(bx, by, bz + 1, LAMP)
    controls["SIGNO"] = [[bx, by, bz + 1]]
    return {
        "origenes": origins,
        "origen_REG1": origin,
        "caja": world.save(folder / "pareja.schem"),
        "ocupados": len(world.blocks),
        "pines": controls,
        "sondas": outputs,
    }


def generate(folder, width, group, floors):
    folder.mkdir(parents=True, exist_ok=True)
    design_world, pins = folded(width, group) if floors else design(width, group)
    chip, bench = Circuit(), Circuit()
    xmin = min(x for x, y, z in design_world.blocks)
    ymin = min(y for x, y, z in design_world.blocks)

    def translate(point):
        x, y, z = point
        return [x - xmin, y - ymin, z + 2]

    for point, block in design_world.blocks.items():
        x, y, z = translate(point)
        chip.put(x, y, z, block)
        bench.put(x + 1, y, z + 1, block)
    pins = {
        name: [translate(point) for point in points] for name, points in pins.items()
    }
    controls = {name: [] for name in pins}
    probes = []
    for name, points in pins.items():
        for x, y, z in points:
            x, z = x + 1, z + 1
            if name == "Y":
                probes.append([x, y, z])
                bench.rep(x, y, z + 1, "south")
                p = [x, y, z + 2]
                bench.put(*p, LAMP)
            else:
                p = [x - 1, y, z] if name == "SUB" else [x, y, z - 1]
                bench.on(*p, LEVER)
            controls[name].append(p)
    box = chip.save(folder / "ADD.schem")
    meta = {
        "revision": 3,
        "ancho": width,
        "grupo": group,
        "plegado": floors,
        "paso_entre_pisos": DECK_PITCH if floors else None,
        "material": COLOR,
        "origen": [0, 0, 0],
        "caja": box,
        "ocupados": len(chip.blocks),
        "paso_con_aire": [d + 1 for d in box],
        "pines": pins,
        "conexion": {
            "A": "entrada norte (-Z)",
            "B": "entrada norte (-Z)",
            "SUB": "entrada oeste (-X)",
            "Y": "salida sur (+Z)",
        },
        "ensayo": {
            "origen_chip": [1, 0, 1],
            "pines": controls,
            "sondas": probes,
            "caja": bench.save(folder / "ensayo.schem"),
            "ocupados": len(bench.blocks),
        },
    }
    if floors:
        fixed, _ = folded(width, group, switchable=False)
        meta["bloques_extra_resta"] = len(chip.blocks) - len(fixed.blocks)
    meta["grupos_por_piso"] = partition(width, group) if floors else [width]
    meta["pareja"] = pair(folder, chip, pins)
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--destino", type=Path, default=HERE)
    ap.add_argument("--ancho", type=int, choices=(4, 8, 32), default=32)
    ap.add_argument("--grupo", type=int, choices=(1, 2, 4, 5, 6, 7, 8, 16))
    ap.add_argument("--plegado", action=argparse.BooleanOptionalAction, default=True)
    a = ap.parse_args()
    if a.grupo is None:
        a.grupo = min(5, a.ancho)
    if a.plegado and (a.grupo < 2 or a.grupo > a.ancho):
        ap.error("el plegado requiere un grupo entre dos bits y el ancho")
    generate(a.destino, a.ancho, a.grupo, a.plegado)
