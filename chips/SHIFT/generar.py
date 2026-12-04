"""Desplazador bidireccional de 32 bits, combinacional, para MCHPRS."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from MUX.generar import LAMP, LEVER
from MUX.generar import Circuit as Base
from REG.generar import register
from sponge import Mundo

COLOR = "yellow_concrete"
FIRST = 24
PITCH = 3
WIDTH = 32
SIGN = FIRST + PITCH * 31 + 5
LEVEL = 12


def lane(i):
    return FIRST + PITCH * i


class Circuit(Base):
    def put(self, x, y, z, block):
        # La clase base sustituye stone por cian. Colorear solo el soporte genérico.
        super().put(x, y, z, COLOR if block == "stone" else block)

    def sub(self, x, y, z, facing):
        self.on(x, y, z, f"comparator[facing={facing},mode=subtract,powered=false]")


def header(m, sign):
    pins = {
        "A": [],
        "N": [None] * 5,
        "RIGHT": [[0, 9, 3]],
        "ARITH": [[SIGN + 3, 5, 0]],
        "Y": [],
    }
    for i in range(WIDTH):
        x = lane(i)
        pins["A"].append([x, 9, 0])
        m.rep(x, 9, 0, "south")
        for z in range(1, 8):
            m.wire(x, 9, z)
    # Un único cálculo de A[31] AND ARITH alimenta los cinco rellenos.
    if sign:
        for dx in range(1, 6):
            m.wire(lane(31) + dx, 10 - dx, 1)
        m.rep(SIGN, 5, 2, "south")
        m.sub(SIGN, 5, 3, "north")
        m.rep(SIGN + 3, 5, 0, "south")
        m.put(SIGN + 3, 5, 1, COLOR)
        m.torch(SIGN + 3, 5, 2, "south")
        m.wire(SIGN + 3, 5, 3)
        m.rep(SIGN + 2, 5, 3, "west")
        m.wire(SIGN + 1, 5, 3)
        m.rep(SIGN, 5, 4, "south")
        for z in (5, 6, 7):
            m.wire(SIGN, 5, z)
    # RIGHT y su complemento acompañan al bus de datos.
    m.rep(0, 9, 3, "east")
    for x in range(1, 17):
        if x == 11:
            m.rep(x, 9, 3, "east")
        else:
            m.wire(x, 9, 3)
    m.rep(6, 9, 4, "south")
    m.put(6, 9, 5, COLOR)
    m.torch(7, 9, 5, "east")
    for x in range(8, 20):
        y = min(13, 9 + x - 8)
        m.stair(x, y, 5)
    for x, h, z0 in ((16, 9, 4), (19, 13, 6)):
        for z in range(z0, 8):
            m.wire(x, h, z)
    return pins


def selection(m, row):
    """Construye tres habilitaciones a partir de N, RIGHT y !RIGHT."""
    start = row - 5
    m.rep(0, 3, start, "east")
    m.wire(1, 3, start)
    for x in range(2, 11):
        m.stair(x, x + 1, start)
    for tap, h in ((2, 3), (6, 7), (10, 11)):
        m.rep(tap, h, start + 1, "south")
        if tap == 2:
            m.put(tap, h, start + 2, COLOR)
            m.torch(tap, h, start + 3, "south")
        else:
            m.wire(tap, h, start + 2)
            m.wire(tap, h, start + 3)
        m.wire(tap, h, start + 4)
        m.wire(tap, h, row)
        ctrl = {7: 17, 11: 20}.get(h)
        for x in range(tap + 1, lane(31) + 2):
            if x == ctrl:
                m.sub(x, h, row, "west")
            elif (
                (tap == 2 and x == 13)
                or x == tap + 1
                or (ctrl and x == ctrl - 1)
                or (x >= FIRST and (x - FIRST) % 12 == 0)
            ):
                m.rep(x, h, row, "east")
            else:
                m.wire(x, h, row)
        if ctrl:
            m.torch(ctrl, h + 1, row - 2, "east")
            m.wire(ctrl, h, row - 2)
            m.rep(ctrl, h, row - 1, "south")
    return [0, 3, start]


def stage(distance, sign):
    m = Circuit()
    # Una escalera descendente de 2 × 2 entrega cada bit en tres planos.
    for i in range(WIDTH):
        x = lane(i)
        m.rep(x, 9, 0, "south")
        m.put(x, 9, 1, COLOR)
        m.wire(x, 9, 2)
        for base in (8, 4):
            for dy, (dx, k) in enumerate(((0, 1), (1, 1), (1, 2), (0, 2))):
                m.wire(x + dx, base - dy, k)
        for h in (1, 5, 9):
            m.rep(x, h, 3, "south")

    # Las diagonales avanzan un bloque lateral por fila, aisladas entre bits.
    for h, delta in ((1, 0), (5, -1), (9, 1)):
        for i in range(WIDTH):
            if not 0 <= i + delta * distance < WIDTH:
                continue
            x = lane(i)
            z = 4
            m.wire(x, h, z)
            for step in range(PITCH * distance):
                if step and step % 6 == 0:
                    z += 1
                    m.rep(x, h, z, "south")
                    z += 1
                    m.wire(x, h, z)
                z += 1
                m.wire(x, h, z)
                x += delta
                m.wire(x, h, z)
    fill_z = z
    gate = fill_z + 2
    row = gate - 1
    sel = selection(m, row)
    end = gate + 3
    for x, h in global_buses(sign):
        # Los puntos de toma requieren polvo. Mantener fuerza útil hasta el siguiente repetidor.
        forbidden = {fill_z} if x == SIGN else {row - 2}
        boost = 0
        for zz in range(end + 1):
            if zz in (0, end) or (zz - boost >= 12 and zz not in forbidden):
                m.rep(x, h, zz, "south")
                boost = zz
            else:
                m.wire(x, h, zz)
    # Un bus corto lleva el signo solo a los destinos sin fuente derecha.
    if sign:
        for x in range(SIGN - 1, lane(WIDTH - distance) - 1, -1):
            if (SIGN - 1 - x) % 12 == 0:
                m.rep(x, 5, fill_z, "west")
            else:
                m.wire(x, 5, fill_z)
    for i in range(WIDTH):
        x = lane(i)
        for h in (1, 5, 9):
            m.rep(x, h, gate - 1, "south")
            m.sub(x, h, gate, "north")
            m.torch(x + 1, h + 1, gate, "south")
            m.wire(x + 1, h, gate)
        # Los bloques de salida de los comparadores inyectan señal en
        # una subida común. Cada rama entra por un diodo independiente.
        for h in (1, 5, 9):
            m.put(x, h, gate + 1, COLOR)
            if h < 9:
                m.put(x, h + 1, gate + 1, "wire")
                m.stair(x + 1, h + 2, gate + 1)
                m.stair(x + 1, h + 3, gate + 2)
                m.stair(x, h + 4, gate + 2)
        m.rep(x, 9, end, "south")
    return m, end, sel


def oriented(block, direction):
    if direction < 0:
        return (
            block.replace("north", "TMP")
            .replace("south", "north")
            .replace("TMP", "south")
        )
    return block


def install(m, part, y, z, direction):
    for (x, h, k), block in part.blocks.items():
        m.put(x, h + y, z + direction * k, oriented(block, direction))


def global_buses(sign):
    return [(16, 9), (19, 13)] + ([(SIGN, 5)] if sign else [])


def layout(order, fold, sign=True):
    m = Circuit()
    pins = header(m, sign)
    y, z, direction = 0, 8, 1
    positions = []
    for j, exponent in enumerate(order):
        part, length, sel = stage(1 << exponent, sign)
        positions.append(
            {"distancia": 1 << exponent, "origen": [0, y, z], "sentido_z": direction}
        )
        install(m, part, y, z, direction)
        pins["N"][exponent] = [sel[0], y + sel[1], z + direction * sel[2]]
        z += direction * length
        if j + 1 == fold:
            for x, h in [(lane(i), 9) for i in range(WIDTH)] + global_buses(sign):
                m.stair(x, y + h, z + direction)
                for dy in range(1, LEVEL + 1):
                    dx, dz = ((1, 1), (1, 2), (0, 2), (0, 1))[(dy - 1) % 4]
                    m.stair(x + dx, y + h + dy, z + direction * dz)
            y += LEVEL
            direction = -direction
    pins["Y"] = [[lane(i), y + 9, z] for i in range(WIDTH)]
    zmin = min(k for x, h, k in m.blocks)
    chip = Circuit()
    install(chip, m, 0, -zmin, 1)
    for pts in pins.values():
        for p in pts:
            p[2] -= zmin
    for pos in positions:
        pos["origen"][2] -= zmin
    return chip, pins, positions, direction


def inputs(world, chip, pins, zoff):
    for (x, h, k), block in chip.blocks.items():
        world.put(x + 1, h, k + zoff, block)
    controls = {}
    for name, points in pins.items():
        if name == "Y":
            continue
        controls[name] = []
        for x, h, k in points:
            x += 1
            k += zoff
            if name in ("N", "RIGHT"):
                x -= 1
            else:
                k -= 1
            world.on(x, h, k, LEVER)
            controls[name].append([x, h, k])
    return controls, [[x + 1, h, k + zoff] for x, h, k in pins["Y"]]


def capture(folder, chip, pins, direction):
    """Acopla los 32 pines al registro de una fase de ejecución."""
    world = Mundo()
    zoff = 22 if direction < 0 else 2
    controls, probes = inputs(world, chip, pins, zoff)
    reg, rp = register(WIDTH, 1)
    x0, h, k = probes[0]
    rz = k + 10 * direction
    front = "south" if direction == 1 else "north"
    for i, (x, y, z) in enumerate(probes):
        world.rep(x, y, z + direction, front)
        dx = rp["D"][i][0] - (x - x0)
        for step in range(2, 10):
            z = k + step * direction
            world.wire(x, y, z)
            if step < 2 + dx:
                x += 1
                world.wire(x, y, z)
        assert x == x0 + rp["D"][i][0]
    install_offset = [x0, h - 1, rz]

    def port(x, y, z):
        return [x0 + x, h - 1 + y, rz + direction * z]

    for point, block in reg.blocks.items():
        world.put(*port(*point), oriented(block, direction))
    for name in ("CLK", "EN"):
        x, y, z = port(*rp[name])
        lever = [x, y, z - direction]
        world.on(*lever, LEVER)
        controls[name] = [lever]
    controls["Q"] = []
    for point in rp["Q"]:
        x, y, z = port(*point)
        world.put(x, y, z + direction, LAMP)
        controls["Q"].append([x, y, z + direction])
    return {
        "origen_chip": [1, 0, zoff],
        "origen_REG": install_offset,
        "sentido_REG_z": direction,
        "caja": world.save(folder / "captura.schem"),
        "ocupados": len(world.blocks),
        "pines": controls,
        "sondas": probes,
    }


def generate(folder, order, fold):
    folder.mkdir(exist_ok=True, parents=True)
    chip, pins, positions, direction = layout(order, fold)
    box = chip.save(folder / "SHIFT.schem")
    bench = Circuit()
    controls, probes = inputs(bench, chip, pins, 2)
    controls["Y"] = []
    for x, h, k in probes:
        bench.rep(x, h, k + direction, "south" if direction == 1 else "north")
        lamp = [x, h, k + 2 * direction]
        bench.put(*lamp, LAMP)
        controls["Y"].append(lamp)
    meta = {
        "revision": 1,
        "ancho": 32,
        "material": COLOR,
        "caja": box,
        "ocupados": len(chip.blocks),
        "bloques_relleno": len(chip.blocks) - len(layout(order, fold, False)[0].blocks),
        "captura": capture(folder, chip, pins, direction),
        "origen": [0, 0, 0],
        "paso_con_aire": [n + 1 for n in box],
        "etapas": positions,
        "pines": pins,
        "caras": {
            "A": "norte",
            "ARITH": "norte",
            "N": "oeste",
            "RIGHT": "oeste",
            "Y": "sur" if direction == 1 else "norte",
        },
        "ensayo": {
            "origen_chip": [1, 0, 2],
            "caja": bench.save(folder / "ensayo.schem"),
            "ocupados": len(bench.blocks),
            "pines": controls,
            "sondas": probes,
        },
    }
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--destino", type=Path, default=HERE)
    ap.add_argument(
        "--orden",
        choices=("ascendente", "descendente", "equilibrado"),
        default="descendente",
    )
    ap.add_argument(
        "--plegar",
        type=int,
        choices=(0, 1, 2, 3, 4),
        default=1,
        help="Plegar después de esta etapa, 0 para plano",
    )
    a = ap.parse_args()
    order = {
        "ascendente": [0, 1, 2, 3, 4],
        "descendente": [4, 3, 2, 1, 0],
        "equilibrado": [3, 0, 2, 4, 1],
    }[a.orden]
    generate(a.destino, order, a.plegar)
