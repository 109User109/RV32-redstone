"""VIDEO. Multiplexor por hilera y cruces de dos niveles para los buses de 32 bits."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EX"))
sys.path.insert(0, str(HERE.parent))
from EX.generar import macro
from REG.generar import LAMP, LEVER, wall
from TILE.frente import compact, coordinates
from TILE.generar import Panel

BASE = 8
CONTROL = [("AW", 0, 6, 96), ("AW", 4, 10, 100), ("AW", 5, 14, 104), ("WE", 0, 18, 108)]


def run(m, x, y, a, b, extra=()):
    step = 1 if b > a else -1
    m.route(x, y, a, b, [*range(a, b, 13 * step), b, *extra])


def split(m, x, y, z, back):
    """Desde el centro hacia ambas parejas. Invertir al bajar y al salir."""
    c = x + 64
    run(m, c, y + 4, back, z + 2)
    m.wire(c, y + 4, z + 1)
    wall(m, c, y + 3, z, "north")
    for tx in (x, x + 128):
        m.line((c, y + 2, z), (tx, y + 2, z), range(1, 64, 13))
        wall(m, tx, y + 1, z - 1, "north")
        m.wire(tx, y, z - 1)
    return c, y + 4, back


def join(m, x, y, z, back):
    """Los dos retornos se aíslan con repetidores antes de unirlos."""
    c = x + 64
    for tx in (x, x + 128):
        run(m, tx, y, 82, z - 1)
        m.shaft(tx, y - 4, z, y, False)
        m.line((tx, y - 4, z), (c, y - 4, z), [*range(1, 64, 13), 63])
    m.shaft(c, y - 8, z, y - 4, False)
    run(m, c, y - 8, z + 1, back)
    return c, y - 8, back


def decoder(m, dx, h, group, half):
    m.shade = "lime_concrete"
    wr, rd = dx + 43, dx + 63
    for key, i, u, z in CONTROL:
        x = dx + u
        for d in [0, 2] if key == "AW" else [0]:
            if d:
                wall(m, x, h + 23, z - 1, "north")
                m.wire(x, h + 23, z - 2)
            m.rep(x + 1, h + 23, z - d, "east")
            m.rail(h + 23, z - d, x + 1, x + 1, rd if key == "AW" else wr, (wr, rd))
        want = (half | group << 4) >> i & 1 if key == "AW" else 1
        for tap in [wr, rd] if key == "AW" else [wr]:
            wall(m, tap, h + 22, z - 1, "north" if want else "south")
    for tap, start in [(wr, 107), (rd, 103)]:
        m.route(tap, h + 21, start, 92, [98, 92])
        if tap == wr:
            m.wire(tap, h + 21, 91)
        else:
            m.put(tap, h + 21, 91, m.shade)
    # WE positivo a la altura de la entrada de la pareja.
    wall(m, wr, h + 20, 90, "north")
    m.wire(wr, h + 19, 90)
    run(m, wr, h + 19, 89, 87)
    m.wire(wr, h + 19, 86)
    for y in (h + 19, h + 15):
        wall(m, wr, y - 1, 85, "north")
        m.wire(wr, y - 2, 85)
        wall(m, wr, y - 3, 86, "south")
        m.wire(wr, y - 4, 86)
    run(m, wr, h + 11, 85, 66)
    # El selector de lectura se invierte cinco veces hasta alcanzar el bus.
    for k in range(1, 11):
        m.put(rd, h + 21 + k, 91, "redstone_torch[lit=true]" if k % 2 else m.shade)
    run(m, rd, h + 31, 90, 79)
    m.wire(rd, h + 31, 78)
    m.rail(h + 31, 78, rd, dx + 2, dx + 126, range(dx + 2, dx + 127, 4))


def build(rows, pitch):
    cells, _ = macro("TILE", "banco")
    pair = json.loads((HERE.parent / "TILE/pines.json").read_text())["banco"]
    back = 98 + 31 * pitch
    top = BASE + 32 * (rows - 1)
    m = Panel()
    pins = {
        k: [None] * w
        for k, w in {"AW": 6, "BE": 4, "WE": 1, "CLK": 1, "WD": 32, "Q": 32}.items()
    }
    face = []
    origins = []
    for g in range(rows):
        h = top - 32 * g
        for half, dx in enumerate([128, 0]):
            origins.append((dx, h, 0))
            for (x, y, z), b in cells.items():
                assert (x + dx, y + h, z) not in m.blocks
                m.put(x + dx, y + h, z, b)
            decoder(m, dx, h, g, half)
            for key in ("ROW", "BE", "CLK"):
                m.shade = "red_concrete" if key == "CLK" else "lime_concrete"
                for x, y, _ in pair["pines"][key]:
                    run(m, x + dx, y + h, 83, 66, [82, 81, 80, 71, 70, 69])
            for x, _, _ in pair["pines"]["WD"]:
                x += dx
                m.shade = "cyan_concrete"
                run(m, x, h + 1, 69, 66)
                # Q rodea el montante WD y recupera la misma X.
                m.shade = "orange_concrete"
                y = h + 29
                m.rep(x, y, 66, "south")
                for z in (67, 74):
                    m.line((x, y, z), (x + 2, y, z))
                run(m, x + 2, y, 68, 73)
                run(m, x, y, 75, 78)
                m.on(x, y, 79, "comparator[facing=north,mode=subtract,powered=false]")
                m.wire(x + 1, y, 79)
                wall(m, x + 1, y + 1, 79, "south")
                m.rep(x, y, 80, "south")
        for row in pair["salidas"]:
            face.extend((x + dx, y + h, z) for dx in (128, 0) for x, y, z in row)

    for i, (x, _, _) in enumerate(pair["pines"]["WD"]):
        z = 94 + pitch * i
        m.shade = "cyan_concrete"
        pins["WD"][i] = split(m, x, 1, z, back)
        for tx in (x, x + 128):
            run(m, tx, 1, z - 2, 71)
            m.shaft(tx, 1, 70, top + 1, True)
        m.shade = "orange_concrete"
        for tx in (x, x + 128):
            m.shaft(tx, BASE + 29, 81, top + 33, True)
        pins["Q"][i] = join(m, x, top + 33, z, back)

    for key in ("BE", "ROW", "CLK"):
        m.shade = "red_concrete" if key == "CLK" else "lime_concrete"
        for i, (x, y, _) in enumerate(pair["pines"][key]):
            z = 116 + pitch * (i + int(key == "CLK") * 3)
            pins["AW" if key == "ROW" else key][i + int(key == "ROW")] = split(
                m, x, BASE + y, z, back
            )
            for tx in (x, x + 128):
                run(m, tx, BASE + y, z - 2, 85)
                m.shaft(tx, BASE + y, 84, top + y, True)
    m.shade = "lime_concrete"
    for j, (key, i, x, d) in enumerate(CONTROL):
        z = 116 + pitch * j
        pins[key][i] = split(m, x, BASE + 19, z, back)
        for tx in (x, x + 128):
            run(m, tx, BASE + 19, z - 2, d + 1)
            m.shaft(tx, BASE + 19, d, top + 23, True)
    return m, pins, face, origins


def generate(out, rows, pitch):
    out.mkdir(parents=True, exist_ok=True)
    m, pins, face, origins = build(rows, pitch)
    grid = [face[i : i + 64] for i in range(0, len(face), 64)]
    m, pins, grid, d = compact(m, pins, grid)
    face = [p for row in grid for p in row]
    meta = {
        "revision": 2,
        "matriz": coordinates(grid, d),
        "ancho": 32,
        "hileras": rows,
        "paso_z": pitch,
        "origenes_bancos": [(x, y, z + d) for x, y, z in origins],
        "caja": m.save(out / "VIDEO.schem"),
        "ocupados": len(m.blocks),
        "pines": pins,
        "sentidos": {k: "+Z" if k == "Q" else "-Z" for k in pins},
    }
    m.shade = "gray_concrete"
    controls = {}
    for key, bus in pins.items():
        controls[key] = []
        for x, y, z in bus:
            controls[key].append((x, y, z + 1))
            m.on(x, y, z + 1, LAMP if key == "Q" else LEVER)
    meta["ensayo"] = {
        "caja": m.save(out / "ensayo.schem"),
        "ocupados": len(m.blocks),
        "pines": controls,
        "sondas": {"Q": pins["Q"], "PIX": face},
    }
    (out / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(meta["caja"], meta["ocupados"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--destino", type=Path, default=HERE)
    p.add_argument("--hileras", type=int, choices=[1, 4], default=4)
    p.add_argument("--paso", type=int, choices=[2, 3], default=2)
    a = p.parse_args()
    generate(a.destino, a.hileras, a.paso)
