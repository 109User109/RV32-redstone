"""Bancos RAM por byte, con interfaz oeste compatible con MAP."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EX"))
from cableado import Board
from RAM64.generar import LAMP, LEVER, bank
from REG.generar import wall


def run(m, p, q):
    x, y, z = p
    a, b, c = q
    assert y == b
    n = abs(x - a) + abs(z - c)
    if n:
        m.line(p, q, [*range(0, n, 13), n])
    else:
        m.rep(*p, "east")


def elbow(m, y, start, end, turn, back=False):
    # Los codos anidados dejan un bloque de aire entre pistas.
    d = 1 if end > start else -1
    m.wire(turn, y, start)
    m.wire(turn, y, end)
    if back:
        run(m, (32, y, end), (turn + 1, y, end))
        run(m, (turn, y, end - d), (turn, y, start + d))
        run(m, (turn - 1, y, start), (0, y, start))
    else:
        run(m, (0, y, start), (turn - 1, y, start))
        run(m, (turn, y, start + d), (turn, y, end - d))
        run(m, (turn + 1, y, end), (33, y, end))


def fanout(m, x, source, taps, clock):
    run(m, (0, 28, source), (x - 1, 28, source))
    m.shaft(x, 20, source, 28, False)
    wall(m, x + 1, 19, source, "east")

    # Troncal invertida. Los puntos de derivación quedan fuera de los repetidores.
    def boost(z):
        return abs(z - source) % 12 == 7

    # MAP ocupa X=0..42, Y=25..36 en la esquina norte. El último
    # byte lo salva por arriba y el reloj cambia de columna en Y=40.
    if clock:
        taps[3] -= 6
    for z in range(min(taps), max(taps) + 1):
        if boost(z):
            m.rep(x + 1, 18, z, "south" if z > source else "north")
        else:
            m.wire(x + 1, 18, z)
    delays = [
        sum(boost(t) for t in range(min(z, source), max(z, source) + 1)) + 6 + 8 * j
        for j, z in enumerate(taps)
    ]
    if clock:
        delays[3] += 2
    for j, z in enumerate(taps):
        wall(m, x + 2, 17, z, "east")
        m.wire(x + 2, 16, z)
        if clock:
            # Compensar tanto el recorrido horizontal como el ascenso de cada byte.
            delay = max(delays) + 3 - delays[j]
            n = max(3, (delay + 3) // 4)
            pos = {29 - round(i * 24 / (n - 1)) for i in range(n)}
            extra = delay - n
            for a in range(5, 30):
                if a in pos:
                    m.rep(a, 16, z, "east", 1 + min(3, extra))
                    extra = max(0, extra - 3)
                else:
                    m.wire(a, 16, z)
        else:
            run(m, (x + 3, 16, z), (29, 16, z))
        y = 28 + 16 * j
        if clock and j == 3:
            m.shaft(30, 16, z, 40, True)
            run(m, (30, 40, z + 1), (30, 40, z + 5))
            z += 6
            m.shaft(30, 40, z, y, True)
        else:
            m.shaft(30, 16, z, y, True)
        run(m, (31, y, z), (33, y, z))


def build(count, lanes):
    if (
        count not in (2, 4, 8, 16, 32)
        or lanes not in (16, 32)
        or 64 * count // lanes > 64
    ):
        raise ValueError("La matriz no cabe en una parcela")
    floors = 64 * count // lanes
    core, local = bank(lanes, words=64 * count, byte_count=1, extension=20)
    m = Board()
    m.shade = "orange_concrete"
    pins = {
        "AW": [],
        "CLK": [(0, 28, 158)],
        "WE": [(0, 28, 150)],
        "BE": [],
        "WD": [],
        "Q": [],
    }
    origins = [(34, 23 + 16 * j, 124 * i) for j, i in enumerate((3, 1, 2, 0))]
    for j, (dx, dy, dz) in enumerate(origins):
        for (x, y, z), block in core.blocks.items():
            m.put(x + dx, y + dy, z + dz, block)
        pins["BE"].append((0, dy + 5, 154))
        elbow(m, dy + 5, 154, dz + 54, 24)
        for k in range(8):
            turn = 6 + 2 * k if j == 3 else 22 - 2 * k
            pins["WD"].append((0, dy + 1, 168 + 7 * k))
            elbow(m, dy + 1, 168 + 7 * k, dz + 68 + 7 * k, turn)
            z = dz + 73 + 7 * k
            top = dy + 1 + 4 * (floors - 1)
            target = dy + 13
            m.wire(33, top, z)
            for h in range(top, target, -4):
                wall(m, 32, h - 1, z, "west")
                m.wire(32, h - 2, z)
                wall(m, 33, h - 3, z, "east")
                m.wire(33, h - 4, z)
            pins["Q"].append((0, target, 173 + 7 * k))
            elbow(m, target, 173 + 7 * k, z, turn, True)
    for i in range(len(local["A"])):
        pins["AW"].append((0, 28, 121 + 4 * i if i < 6 else 117 - 4 * (i - 6)))
    for i, (_, _, source) in enumerate(pins["CLK"] + pins["WE"] + pins["AW"]):
        z = ([local["CLK"], local["WE"]] + local["A"])[i][2]
        fanout(m, 2 + 2 * i, source, [dz + z for _, _, dz in origins], i == 0)
    return m, pins, origins, len(core.blocks) * 4


def generate(folder, count, lanes):
    folder.mkdir(parents=True, exist_ok=True)
    m, pins, origins, cells = build(count, lanes)
    meta = {
        "ancho": 32,
        "bancos": count,
        "bytes": 256 * count,
        "por_piso": lanes,
        "origenes": origins,
        "bloques": len(m.blocks),
        "matrices": cells,
        "caja": m.save(folder / "RAM.schem"),
        "pines": pins,
        "sentidos": {name: "-X" if name == "Q" else "+X" for name in pins},
    }
    meta.update(
        revision=1, origen=[0, 0, 0], paso_con_aire=[a + 1 for a in meta["caja"]]
    )
    meta["puertos"] = {
        name: {
            "ancho": len(bus),
            "sentido": "salida" if name == "Q" else "entrada",
            "cara": "oeste",
            "orden": "LSB primero",
        }
        for name, bus in pins.items()
    }
    meta["pisos_por_byte"] = 64 * count // lanes
    meta["paso_piso"] = 4
    m.blocks = {(x + 1, y, z): b for (x, y, z), b in m.blocks.items()}
    for name, bus in pins.items():
        for p in bus:
            m.on(*p, LAMP if name == "Q" else LEVER)
    probes = {
        "Q": [(1, y, z) for _, y, z in pins["Q"]],
        "CLK": [(dx + 1, dy + 5, dz + 58) for dx, dy, dz in origins],
    }
    meta["ensayo"] = {
        "pines": pins,
        "sondas": probes,
        "caja": m.save(folder / "ensayo.schem"),
        "bloques": len(m.blocks),
    }
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(count, lanes, meta["caja"], meta["bloques"], cells)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--destino", type=Path, default=HERE)
    parser.add_argument("--bancos", type=int, default=32)
    parser.add_argument("--columnas", type=int, default=32)
    args = parser.parse_args()
    generate(args.destino, args.bancos, args.columnas)
