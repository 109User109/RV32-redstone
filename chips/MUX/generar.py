"""Selector combinacional y árbol de cuatro entradas con soportes de hormigón cian."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "ROM256"))
from sponge import Mundo

COLOR = "cyan_concrete"
LEVER = "lever[face=floor,facing=north,powered=false]"
LAMP = "redstone_lamp[lit=false]"


class Circuit(Mundo):
    def put(self, x, y, z, block):
        super().put(x, y, z, COLOR if block == "stone" else block)

    def torch(self, x, y, z, direction):
        self.put(x, y, z, f"redstone_wall_torch[facing={direction},lit=true]")

    def stair(self, x, y, z):
        self.put(x, y - 1, z, "glass")
        self.put(x, y, z, "wire")


def selector(width, floors):
    lanes = (width + floors - 1) // floors
    m = Circuit()
    pins = dict(A=[], B=[], Y=[], S=[0, 5, 3])
    m.rep(0, 5, 3, "east")
    m.stair(1, 5, 3)
    for level in range(floors):
        count = min(lanes, width - level * lanes)
        y = 5 + 6 * level
        if level:
            boost = level == 1 and floors >= 3
            path = (4, 3, 2, 1, 0, 1) if boost else (4, 3, 2, 1, 2, 3)
            for dy, z in enumerate(path, 1):
                m.stair(1, y - 6 + dy, z)
            if boost:
                m.rep(1, y, 2, "south")
                m.stair(1, y, 3)
        # Dos carriles de habilitación, uno para cada palabra.
        m.rep(2, y, 3, "east")
        m.put(3, y, 3, COLOR)
        m.torch(3, y, 2, "north")
        m.wire(3, y, 1)
        taps = [6 + 2 * lane for lane in range(0, count, 2)]
        for z in (1, 3):
            for x in range(4, taps[-1] + 1):
                if (x - 4) % 16 == 0 and x not in taps:
                    m.rep(x, y, z, "east")
                else:
                    m.wire(x, y, z)
        for x in taps:
            for z in (0, 2):
                m.torch(x, y - 1, z, "north")
                m.wire(x, y - 2, z)
        for lane in range(count):
            x = 5 + 2 * lane
            for name, z, facing in [("A", 0, "north"), ("B", 2, "south")]:
                m.on(
                    x,
                    y - 2,
                    z,
                    f"comparator[facing={facing},mode=subtract,powered=false]",
                )
                pins[name].append([x, y - 2, z])
            # Las salidas de los comparadores miran al mismo bloque conductor.
            m.put(x, y - 2, 1, COLOR)
            m.wire(x, y - 3, 1)
            m.rep(x, y - 4, 2, "south")
            pins["Y"].append([x, y - 4, 2])
    return m, pins


def place(dest, source, offset, sign=1):
    def transform(pos):
        x, y, z = pos
        return [x + offset[0], y + offset[1], offset[2] + sign * z]

    for xyz, block in source.blocks.items():
        if sign < 0:
            block = (
                block.replace("north", "TMP")
                .replace("south", "north")
                .replace("TMP", "south")
            )
        dest.put(*transform(xyz), block)
    return transform


def instruments(m, pins, name, locations, block, dx=0, dz=0):
    pins[name] = []
    for x, y, z in locations:
        p = [x + dx, y, z + dz]
        m.on(*p, block)
        pins[name].append(p)


def isolated(chip, ports):
    m = Circuit()
    t = place(m, chip, [1, 0, 1])
    p = {}
    for name, dz in [("A", -1), ("B", 1), ("Y", 2)]:
        instruments(
            m, p, name, map(t, ports[name]), LAMP if name == "Y" else LEVER, dz=dz
        )
    p["pinY"] = list(map(t, ports["Y"]))
    for x, y, z in p["pinY"]:
        m.rep(x, y, z + 1, "south")
    x, y, z = t(ports["S"])
    p["S"] = [x - 1, y, z]
    m.on(*p["S"], LEVER)
    return m, p


def tree(chip, ports):
    m = Circuit()
    # Dos primeras etapas enfrentadas. Sus salidas quedan al nivel de las entradas de la raíz.
    origins = [[4, 2, 1], [4, 2, 16], [4, 0, 7]]
    lo = place(m, chip, origins[0])
    hi = place(m, chip, origins[1], -1)
    root = place(m, chip, origins[2])
    p = {}
    for idx, (t, name, dir_) in enumerate(
        ((lo, "A", -1), (lo, "B", 1), (hi, "A", 1), (hi, "B", -1))
    ):
        instruments(m, p, f"I{idx}", map(t, ports[name]), LEVER, dz=dir_)
    # Cada hoja entrega fuerza 15 y su enlace llega al comparador de la raíz.
    for t, sign, dist in ((lo, 1, 4), (hi, -1, 5)):
        for xyz in ports["Y"]:
            x, y, z = t(xyz)
            # Conservar fuerza 15 también en los comparadores en resta.
            m.put(x, y, z + sign, COLOR)
            for step in range(2, dist - 1):
                m.stair(x, y, z + step * sign)
            m.rep(x, y, z + (dist - 1) * sign, "south" if sign > 0 else "north")
    patterns = (0, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555)
    for i, word in enumerate(patterns):
        for bit, pos in enumerate(p[f"I{i}"]):
            if word >> bit & 1:
                m.blocks[tuple(pos)] = LEVER.replace("false", "true")
    instruments(m, p, "Y", map(root, ports["Y"]), LAMP, dz=2)
    p["pinY"] = list(map(root, ports["Y"]))
    for x, y, z in p["pinY"]:
        m.rep(x, y, z + 1, "south")
    # Distribución simétrica de S0 entre las dos hojas.
    zlo, zhi = lo(ports["S"])[2], hi(ports["S"])[2]
    mid = (zlo + zhi) // 2
    p["S0"] = [0, 7, mid]
    m.on(*p["S0"], LEVER)
    for z in range(zlo, zhi + 1):
        if z != mid:
            m.wire(0, 7, z)
    for z in (zlo, zhi):
        for x in range(1, 4):
            m.wire(x, 7, z)
    x, y, z = root(ports["S"])
    p["S1"] = [x - 1, y, z]
    m.on(*p["S1"], LEVER)
    return m, p, origins


def generate(width, floors, out):
    out.mkdir(parents=True, exist_ok=True)
    chip, ports = selector(width, floors)
    test, p = isolated(chip, ports)
    cascade, cp, origins = tree(chip, ports)
    info = dict(
        revision=1,
        ancho=width,
        pisos=floors,
        material=COLOR,
        origen=[0, 0, 0],
        caras=dict(A="norte", B="sur", S="oeste", Y="sur"),
        pines=ports,
    )
    for label, obj, file, extra in [
        ("chip", chip, f"MUX{width}", {}),
        ("aislado", test, "ensayo", dict(pines=p)),
        (
            "arbol",
            cascade,
            "arbol4",
            dict(pines=cp, origenes=origins, signos_Z=[1, -1, 1]),
        ),
    ]:
        box = obj.save(out / (file + ".schem"))
        info[label] = dict(caja=box, ocupados=len(obj.blocks), **extra)
    info["paso_con_un_bloque_de_aire"] = [n + 1 for n in info["chip"]["caja"]]
    (out / "pines.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ancho", type=int, choices=(16, 32), default=32)
    parser.add_argument("--pisos", type=int, choices=(1, 2, 4))
    parser.add_argument("--destino", type=Path, default=HERE)
    args = parser.parse_args()
    generate(args.ancho, args.pisos or args.ancho // 8, args.destino)
