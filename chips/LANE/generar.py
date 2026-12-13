"""Adaptador de memoria little-endian. Cada piso sigue el paso de RAM64."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EX"))
from cableado import COLOR, Board
from EX.logica import pla
from REG.generar import LAMP, LEVER, wall

INPUTS = ("OFF", "F3", "SD", "RWORD")
OUTPUTS = ("WD", "BE", "LD")
CONTROL = ["off0", "off1", "f0", "f1", "f2"]


class Lane(Board):
    shade = "cyan_concrete"


def terms(j):
    # Una fila por byte y por mitad. Los ocho bits comparten la selección.
    rows = []

    def add(n, **literals):
        rows.append((literals, [n]))

    if j == 0:
        for i in range(4):
            add(f"R{i}", f1=0, f0=0, off0=i & 1, off1=i >> 1)
    if j < 2:
        for half in range(2):
            add(f"R{j + half * 2}", f1=0, f0=1, off1=half)
    add(f"R{j}", f1=1)
    if j:
        add("sign", f1=0, f2=0, **({"f0": 0} if j == 1 else {}))
    add(f"W{j}", f1=1)
    add(f"W{j}", f2=1)
    add(f"W{j % 2}", f1=0, f0=1, f2=0)
    add("W0", f1=0, f0=0, f2=0)
    add("BE", f1=0, f0=0, f2=0, off0=j & 1, off1=j >> 1)
    add("BE", f1=0, f0=1, f2=0, off1=j >> 1)
    add("BE", f1=1, f0=0, f2=0)
    return rows


def rail(m, x, h, a, b, step=14):
    # Los puntos de toma están a paso siete. Regenerar entre ellos.
    direction = 1 if b > a else -1
    for z in range(a, b + direction, direction):
        if z == a or z % step == 5 or (h % 16 == 15 and z % 7 == 4):
            m.rep(x, h, z, "south" if direction == 1 else "north")
        else:
            m.wire(x, h, z)


def decoder(m, p, j, centers, span, end):
    base = 16 * j
    rows = terms(j)
    ctrl = {"BE": centers[0] + span + 4, "sign": 4}
    for i, x in enumerate(centers):
        ctrl[f"R{i}"] = x - span
        ctrl[f"W{i}"] = x + span
    outs = [None] * (ctrl["BE"] // 4)
    for _, names in rows:
        for n in names:
            outs[ctrl[n] // 4 - 1] = n
    pi, po = pla(m, CONTROL, rows, outs, (4, base, 2))
    if j == 0:
        for n, (x, y, z) in pi.items():
            m.rep(x, y, 0, "south")
            m.shaft(x, y, 1, y + 48, True)
            p["OFF" if n.startswith("off") else "F3"].append((x, y, 0))
    for n, (x, y, z) in po.items():
        if n == "BE":
            m.shaft(x, y, z + 1, y + 4, True)
            m.line((x + 1, y + 4, z + 1), (end - 3, y + 4, z + 1), [0, 12, 24])
            # La salida BE encaja en la cota 34 de cada byte del banco.
            if z + 1 != 34:
                m.line(
                    (end - 3, y + 4, z + 1 + (1 if z + 1 < 34 else -1)),
                    (end - 3, y + 4, 34),
                )
            m.line((end - 2, y + 4, 34), (end, y + 4, 34), [0, 2])
            p["BE"].append((end, y + 4, 34))
        else:
            level = base + (7 if n.startswith("W") else 15)
            m.shaft(x, y, z + 1, level - 2, True)
            m.put(x, level - 1, z + 1, "redstone_torch[lit=true]")
            m.put(x, level, z + 1, COLOR)
            rail(m, x, level, z + 2, 99 if level == base + 7 else 100)


def product(m, x, y, z, side, span):
    # Entrada en y, selección negada en y+2. Dos antorchas detectan
    # las condiciones falsas y una tercera pasa el producto a la salida.
    along, back = ("east", "west") if side == 1 else ("west", "east")
    ctrl = x + side * span
    wall(m, ctrl + side, y + 1, z, along)
    m.wire(ctrl + side, y, z)
    wall(m, ctrl, y - 1, z, back)
    wall(m, x + side, y - 1, z, along)
    m.line((x + side, y - 2, z), (ctrl, y - 2, z))
    wall(m, x + 2 * side, y - 3, z + side, "south" if side == 1 else "north")


def down(m, x, h, z):
    # La parte descendente ocupa la columna contigua al oeste.
    m.wire(x, h, z)
    for y in range(h, 13, -4):
        wall(m, x - 1, y - 1, z, "west")
        m.wire(x - 1, y - 2, z)
        wall(m, x, y - 3, z, "east")
        m.wire(x, y - 4, z)


def data(m, p, j, k, centers, span, end):
    y = 16 * j
    z = 48 + 7 * k
    x = centers[j]
    m.shade = "cyan_concrete"
    p["SD"].append((0, y + 5, z))
    m.line((0, y + 5, z), (x - 1, y + 5, z), [*range(0, x - 1, 13), x - 1])
    m.shaft(x, y + 5, z, 53 if j < 2 else y + 5, True)
    for source in sorted({0, j % 2, j}):
        xx = centers[source]
        m.rep(xx, y + 5, z + 1, "south")
        m.wire(xx, y + 5, z + 2)
        product(m, xx, y + 5, z + 2, 1, span)
    start = centers[j] + 2
    turn = centers[0] + 7
    m.line(
        (start, y + 1, z + 3),
        (turn, y + 1, z + 3),
        range(2, turn - start, 12 if span == 4 else 8),
    )
    m.line((turn, y + 1, z + 2), (turn, y + 1, z))
    m.line((turn + 1, y + 1, z), (end, y + 1, z), [0, 13, 25, end - turn - 1])
    p["WD"].append((end, y + 1, z))

    m.shade = "light_blue_concrete"
    p["RWORD"].append((end, y + 13, z + 5))
    m.line(
        (end, y + 13, z + 5),
        (x + 1, y + 13, z + 5),
        [*range(0, end - x - 1, 13), end - x - 1],
    )
    down(m, x, y + 13, z + 5)
    sources = ([0, 1, 2, 3], [1, 3], [2], [3])[j]
    for source in sources:
        xx = centers[source]
        m.rep(xx, y + 13, z + 4, "north")
        m.wire(xx, y + 13, z + 3)
        product(m, xx, y + 13, z + 3, -1, span)
    if j:
        product(m, 8, y + 13, z + 3, -1, 4)
    first = x - 2
    boosts = [first - t for t in range(10, first, 12 if span == 4 else 8)]
    m.line((first, y + 9, z + 2), (0, y + 9, z + 2), [*boosts, first - 4, first])
    p["LD"].append((0, y + 9, z + 2))


def signs(m):
    # El último bit ya seleccionado se propaga al byte siguiente.
    # LB encadena las tres extensiones. LH empieza recién en el byte 2.
    for j in range(3):
        x = 2 if j == 1 else 8
        h = 9 + j * 16
        m.rep(x, h, 100, "south")
        if j == 2:
            m.line((8, h, 101), (8, h, 103), [2])
            m.shaft(8, h, 104, h + 20, True)
            m.line((8, h + 20, 103), (8, h + 20, 102), [0])
        else:
            m.rep(x, h, 101, "south")
            m.shaft(x, h, 102, h + 20, True)
        if x != 8:
            m.line((3, h + 20, 102), (8, h + 20, 102), [0])
        rail(m, 8, h + 20, 101, 51)


def design(pitch):
    span = pitch // 2 - 2
    centers = [12 + span + pitch * (3 - i) for i in range(4)]
    end = centers[0] + span + 34
    p = {n: [] for n in INPUTS + OUTPUTS}
    m = Lane()
    for j in range(4):
        m.shade = "yellow_concrete"
        decoder(m, p, j, centers, span, end)
        for k in range(8):
            data(m, p, j, k, centers, span, end)
    signs(m)
    return m, p


def generate(folder, pitch):
    folder.mkdir(parents=True, exist_ok=True)
    m, p = design(pitch)
    box = m.save(folder / "LANE.schem")
    meta = {
        "revision": 1,
        "ancho": 32,
        "paso_interno": pitch,
        "origen": [0, 0, 0],
        "caja": box,
        "ocupados": len(m.blocks),
        "paso_con_aire": [n + 1 for n in box],
        "pines": p,
        "sentidos": {n: "entrada" if n in INPUTS else "salida" for n in p},
        "caras": {
            n: "north"
            if n in ("OFF", "F3")
            else "west"
            if n in ("SD", "LD")
            else "east"
            for n in p
        },
    }
    test = Lane()
    ports = {n: [] for n in p}
    probes = {n: [] for n in OUTPUTS}
    for (x, y, z), b in m.blocks.items():
        test.put(x + 2, y, z + 1, b)
    for n, bus in p.items():
        for x, y, z in bus:
            x += 2
            z += 1
            if n in INPUTS:
                point = (
                    (x, y, z - 1)
                    if n in ("OFF", "F3")
                    else (x + (-1 if n == "SD" else 1), y, z)
                )
                test.on(*point, LEVER)
            else:
                probes[n].append((x, y, z))
                d = -1 if n == "LD" else 1
                test.rep(x + d, y, z, "west" if d < 0 else "east")
                point = (x + 2 * d, y, z)
                test.put(*point, LAMP)
            ports[n].append(point)
    meta["ensayo"] = {
        "caja": test.save(folder / "ensayo.schem"),
        "ocupados": len(test.blocks),
        "pines": ports,
        "sondas": probes,
    }
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(box, len(m.blocks))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--paso", type=int, choices=[8, 12], default=8)
    ap.add_argument("--destino", type=Path, default=HERE)
    a = ap.parse_args()
    generate(a.destino, a.paso)
