"""Registro REG de flanco ascendente y banco de pruebas con dos copias."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "ROM256"))
from sponge import Mundo

LEVER = "lever[face=floor,facing=north,powered=false]"
LAMP = "redstone_lamp[lit=false]"


def wall(world, x, y, z, side):
    world.put(x, y, z, f"redstone_wall_torch[facing={side},lit=true]")


def glass_wire(world, x, y, z):
    world.put(x, y - 1, z, "glass")
    world.put(x, y, z, "wire")


def register(width, floors):
    world = Mundo()
    lanes = (width + floors - 1) // floors
    left = lanes // 2
    center = 3 * left + 2
    positions = [3 * i for i in range(left)] + [
        center + 4 + 3 * i for i in range(lanes - left)
    ]
    pins = {"D": [], "Q": [], "CLK": [center, 3, 0], "EN": [center - 2, 3, 0]}
    # Restar al reloj su copia retardada; !EN inhibe el segundo costado.
    world.rep(center, 3, 0, "south")
    world.put(center, 3, 1, "stone")
    for dx, z in ((1, 1), (2, 1), (2, 2)):
        world.wire(center + dx, 3, z)
    world.rep(center + 1, 3, 2, "west", 3)
    world.on(center, 3, 2, "comparator[facing=north,mode=subtract,powered=false]")
    world.rep(center - 2, 3, 0, "south")
    world.put(center - 2, 3, 1, "stone")
    wall(world, center - 2, 3, 2, "south")
    world.rep(center - 1, 3, 2, "east")
    world.wire(center, 3, 3)
    for floor in range(floors):
        remaining = width - floor * lanes
        if remaining <= 0:
            break
        active = positions[:remaining]
        base = 4 * floor
        y = base + 3
        glass_wire(world, center, y, 4)
        if remaining > lanes:
            world.put(center, y, 5, "stone")
            world.put(center, y + 1, 5, "wire")
            glass_wire(world, center, y + 2, 4)
            glass_wire(world, center, y + 3, 3)
        taps = {x + 2 for x in active}
        extra_delay = {}
        for sign, to in ((-1, "west"), (1, "east")):
            end = max((sign * (x - center) for x in taps), default=0)
            last = 1
            boosters = 0
            for dist in range(1, end + 1):
                x = center + sign * dist
                if dist == 1 or (
                    end - last > 15 and dist - last >= 13 and x not in taps
                ):
                    world.rep(x, y, 4, to)
                    last = dist
                    boosters += 1
                else:
                    world.wire(x, y, 4)
                if x in taps:
                    extra_delay[x] = boosters - 1
        for x in active:
            # Ajuste del camino de D a la llegada local del cierre.
            data_delay = 7 + extra_delay[x + 2]
            for z in range(4):
                delay = (data_delay + 3 - z) // (4 - z)
                world.rep(x, base + 1, z, "south", delay)
                data_delay -= delay
            world.wire(x, base + 1, 4)
            world.rep(x, base + 1, 5, "south")
            world.rep(x + 1, base + 1, 5, "west")
            world.wire(x + 2, base + 1, 5)
            wall(world, x + 2, base + 2, 5, "south")
            pins["D"].append([x, base + 1, 0])
            pins["Q"].append([x, base + 1, 5])
    return world, pins


def generate(width, floors, out):
    chip, pins = register(width, floors)
    out.mkdir(parents=True, exist_ok=True)
    box = chip.save(out / "REG.schem")
    bench = Mundo()
    center = pins["CLK"][0]
    for dz in (1, 9):
        for (x, y, z), block in chip.blocks.items():
            bench.put(x, y, z + dz, block)
    controls = {
        "CLK": [center + 2, 1, 7],
        "ENA": [center - 2, 3, 0],
        "ENB": [center - 2, 3, 8],
        "D": [],
        "QA": [],
        "QB": [],
        "pinQA": [],
        "pinQB": [],
    }
    for name in ("CLK", "ENA", "ENB"):
        bench.on(*controls[name], LEVER)
    for z in range(9):
        if z != 7:
            bench.wire(center + 2, 1, z)
    for z in (0, 8):
        bench.wire(center + 1, 2, z)
        bench.wire(center, 3, z)
    for x, y, _ in pins["D"]:
        bench.rep(x, y, 8, "south")
        for key, z, block in (("D", 0, LEVER), ("QA", 7, LAMP), ("QB", 15, LAMP)):
            pos = [x, y, z]
            bench.on(*pos, block)
            controls[key].append(pos)
        for key, z in (("pinQA", 6), ("pinQB", 14)):
            controls[key].append([x, y, z])
    info = dict(
        revision=1,
        ancho=width,
        pisos=len({y for _, y, _ in pins["D"]}),
        caja=box,
        origen=[0, 0, 0],
        pines=pins,
        paso_con_un_bloque_de_aire=[d + 1 for d in box],
        caras=dict(D="norte (-Z)", Q="sur (+Z)", EN="norte (-Z)", CLK="norte (-Z)"),
        ocupados=len(chip.blocks),
        montaje=dict(
            instancias=[[0, 0, 1], [0, 0, 9]],
            caja=bench.save(out / "cascada.schem"),
            ocupados=len(bench.blocks),
            pines=controls,
        ),
    )
    (out / "pines.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ancho", type=int, choices=range(1, 33), default=32)
    p.add_argument("--pisos", type=int, choices=(1, 2, 4), default=4)
    p.add_argument("--destino", type=Path, default=HERE)
    a = p.parse_args()
    generate(a.ancho, min(a.ancho, a.pisos), a.destino)
