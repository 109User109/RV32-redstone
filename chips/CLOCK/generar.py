"""Reloj RUN/STEP. Realimentación corta para completar el pulso y larga para rearmar."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "EX"))
from cableado import Board, COLOR
from REG.generar import LEVER, LAMP

BUTTON = "stone_button[face=floor,facing=north,powered=false]"
PINS = {"RUN": [(0, 1, 3)], "STEP": [(0, 1, 7)], "CLK": [(9, 1, 0)]}


class Clock(Board):
    shade = "purple_concrete"

    def put(self, x, y, z, b):
        super().put(x, y, z, self.shade if b in ("stone", COLOR) else b)


def oscillator(half):
    m = Clock()
    for x, z in ((0, 3), (0, 7), (1, 3), (2, 3), (3, 3), (5, 3), (3, 7)):
        m.rep(x, 1, z, "east")
    # STEP se convierte en un pulso aunque el mando quede activo.
    m.put(1, 1, 7, COLOR)
    m.on(2, 1, 7, "comparator[facing=west,mode=subtract,powered=false]")
    for x, z in ((1, 8), (1, 9), (2, 9)):
        m.wire(x, 1, z)
    m.rep(2, 1, 8, "north", 4)
    m.line((4, 1, 7), (4, 1, 3), [2])
    m.wire(6, 1, 3)
    m.on(7, 1, 3, "comparator[facing=west,mode=subtract,powered=false]")
    m.wire(8, 1, 3)
    m.line((9, 1, 3), (9, 1, 1))
    m.line((8, 1, 1), (6, 1, 1))
    m.rep(6, 1, 2, "south")
    m.rep(9, 1, 0, "north", 4)
    # Serpentín. Sólo se ocupan los tramos rectos con repetidores.
    assert 8 <= half <= 2000
    needed = (half - 1 + 3) // 4
    rows = 2 * max(1, int((needed / 2) ** 0.5) // 2)
    width = max(2, (needed - 2 * rows + rows - 1) // rows + 1)
    path = [(9, 4), (9, 5)]
    for j in range(rows):
        z = 5 + 2 * j
        end = 9 + width if j % 2 == 0 else (7 if j == rows - 1 else 9)
        start = path[-1][0]
        step = 1 if end > start else -1
        path.extend((x, z) for x in range(start + step, end + step, step))
        if j + 1 < rows:
            path.extend([(end, z + 1), (end, z + 2)])
    path.extend((7, zz) for zz in range(z - 1, 3, -1))
    choices = {}
    route = [(9, 3)] + path + [(7, 3)]
    for a, b, c in zip(route, route[1:], route[2:]):
        dx, dz = c[0] - a[0], c[1] - a[1]
        if not (dx and dz):
            choices[b] = {
                (2, 0): "east",
                (-2, 0): "west",
                (0, 2): "south",
                (0, -2): "north",
            }[dx, dz]
    count = min(len(choices), half - 1)
    assert count * 4 >= half - 1
    # En períodos cortos se dejan libres las posiciones intermedias.
    used = {
        list(choices)[round(i * (len(choices) - 1) / (count - 1))] for i in range(count)
    }
    settings = []
    for x, z in path:
        if (x, z) in used:
            d, extra = divmod(half - 1, count)
            d += len(settings) < extra
            m.rep(x, 1, z, choices[x, z], d)
            settings.append([x, 1, z, d])
        else:
            m.wire(x, 1, z)
    return m, settings


def copy(m, b, dx, dy, dz):
    for (x, y, z), v in b.blocks.items():
        m.put(x + dx, y + dy, z + dz, v)


def fixture(chip, button=True):
    m = Clock()
    copy(m, chip, 1, 0, 1)
    p = {
        "RUN": [(0, 1, 4)],
        "STEP": [(0, 1, 8)],
        "CLK": [(10, 1, 1)],
        "L": [(10, 1, 0)],
    }
    m.on(*p["RUN"][0], LEVER)
    m.on(*p["STEP"][0], BUTTON if button else LEVER)
    m.put(*p["L"][0], LAMP)
    return m, p


def save(m, p, folder, name):
    return dict(
        caja=m.save(folder / (name + ".schem")),
        ocupados=len(m.blocks),
        pines=p,
        sondas=p["CLK"],
    )


def generate(folder, half):
    folder.mkdir(parents=True, exist_ok=True)
    m, settings = oscillator(half)
    box = m.save(folder / "CLOCK.schem")
    data = dict(
        revision=1,
        origen=[0, 0, 0],
        ancho=1,
        caja=box,
        ocupados=len(m.blocks),
        pines=PINS,
        caras=dict(RUN="west", STEP="west", CLK="north"),
        sentidos=dict(RUN="entrada", STEP="entrada", CLK="salida"),
        paso_con_aire=[x + 1 for x in box],
        semiperiodo=half,
        ajustes_xyz_ticks=settings,
    )
    for name, button in (("ensayo", True), ("sostenido", False)):
        data[name] = save(*fixture(m, button), folder, name)
    from contadores import counters

    for name, balanced in (("par", True), ("directo", False)):
        data[name] = save(*counters(m, balanced), folder, name)
    (folder / "pines.json").write_text(json.dumps(data, indent=2) + "\n")
    print(box, len(m.blocks), len(settings))
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--destino", type=Path, default=HERE)
    ap.add_argument("--semi", type=int, default=384)
    a = ap.parse_args()
    generate(a.destino, a.semi)
