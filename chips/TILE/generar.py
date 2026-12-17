"""Pantalla de redstone con lectura combinacional y escritura por byte."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EX"))
from cableado import Board  # isort: split

from REG.generar import LAMP, LEVER, wall
from TILE.frente import compact, coordinates

PORTS = ("ROW", "CLK", "WE", "BE", "WD", "Q")
# Posiciones X de los montantes y de los tres decodificadores
# (lectura, escritura de bits 8..15 y escritura de bits 0..7).
LAYOUT = {
    4: ((0, 3, 7, 11, 15, 19, 23), (35, 27, 43)),
    5: ((1, 4, 8, 11, 14, 18, 21), (43, 33, 48)),
    6: ((1, 5, 10, 14, 19, 23, 28), (52, 40, 58)),
}
SIGNALS = (
    ("ROW", 16),
    ("ROW", 20),
    ("ROW", 24),
    ("WE", 28),
    ("BE", 32),
    ("BE", 36),
    ("CLK", 42),
)


class Panel(Board):
    shade = "cyan_concrete"

    def route(self, x, y, a, b, boosts=()):
        self.line((x, y, a), (x, y, b), [abs(z - a) for z in boosts])

    def rail(self, y, z, source, lo, hi, taps):
        for end, side, d in [(lo, "west", -1), (hi, "east", 1)]:
            last = source
            for x in range(source + d, end + d, d):
                boost = abs(x - source) == 1 or abs(x - last) >= 12
                if boost and x not in taps and x != end:
                    self.rep(x, y, z, side)
                    last = x
                else:
                    self.wire(x, y, z)
                assert abs(x - last) <= 15


def tile(pitch):
    m = Panel()
    columns, dec = LAYOUT[pitch]
    square = pitch == 4
    extra = 4 if square else 0
    lock = 7 if square else 4
    back = 44 + extra
    inputs = [
        (name, x, z + extra) for (name, z), x in zip(SIGNALS, columns, strict=True)
    ]
    w = 16 * pitch
    pins = {key: [] for key in PORTS}
    face = [[] for _ in range(8)]
    offset = max(2, pitch - 3)
    xs = [offset + pitch * i for i in reversed(range(16))]
    middle = w // 2

    # Aislar el polvo paralelo al selector y a cada toma vertical.
    def shield(u, a):
        return any(abs(c - u) == 1 and abs(a - d) <= 1 for _, c, d in inputs) or any(
            abs(c - u) == 1 and 10 + extra <= a <= (23 if c == dec[0] else 41) + extra
            for c in dec
        )

    def pixel(x, h):
        # El registro sirve simultáneamente al frente y a la lectura de CPU.
        m.put(x, h, 0, LAMP)
        m.put(x, h, 1, "black_concrete")
        m.rep(x, h, 2, "north")
        m.put(x, h, 3, m.shade)
        for z in range(4, lock + 3):
            m.rep(x, h, z, "north")
        m.rep(x + 1, h, lock, "west")
        m.wire(x + 2, h, lock)
        wall(m, x + 2, h + 1, lock, "north")
        m.on(x - 1, h, 3, "comparator[facing=east,mode=subtract,powered=false]")
        m.wire(x - 1, h, 2)
        wall(m, x - 1, h + 1, 2, "south")
        if pitch == 6:
            m.rep(x - 2, h, 3, "west")

    for x in xs:
        q = x - offset
        m.shaft(x, 1, lock + 3, 29, True)
        m.shaft(q, 1, 3, 29, True)
        if square:
            # Desviar el retorno un bloque antes del bloqueo vecino. WD y Q
            # comparten la misma X detrás, separados por 28 bloques en Y.
            m.rep(q, 29, 4, "south")
            m.wire(q, 29, 5)
            m.wire(q + 1, 29, 5)
            m.rep(x, 1, 11, "north")
            m.wire(x, 1, 12)
            m.wire(x - 1, 1, 12)
            buses = [(x - 1, 1, 13, "WD"), (q + 1, 29, 6, "Q")]
        else:
            buses = [(x, 1, 8, "WD"), (q, 29, 4, "Q")]
        for u, y, z, key in buses:
            for a in range(z, back + 1):
                if (
                    a in (z, back)
                    or (a - z) % 12 == 0
                    or shield(u, a)
                    or (square and a in (7, 10))
                ):
                    m.rep(u, y, a, "south" if key == "Q" else "north")
                else:
                    m.wire(u, y, a)
            pins[key].append((u, y, back))
    for key, x, z in inputs:
        pins[key].append((x, 3, back))
        m.route(x, 3, back, z + 1, [*range(back, z, -12), z + 1])
        m.shaft(x, 3, z, 31, True)
    for r in range(8):
        h = 1 + 4 * (7 - r)
        for x in xs:
            pixel(x, h)
            face[r].append((x, h, 0))
        # Un par de polaridades por bit de dirección. El reloj y su copia
        # retardada acotan la ventana de escritura al flanco ascendente.
        for key, x, z in inputs:
            m.rep(x + 1, h + 2, z, "east")
            m.rail(h + 2, z, x + 1, x + 1, max(dec), dec)
            if key in ("ROW", "CLK"):
                d = 2 if key == "ROW" else 4
                wall(m, x, h + 2, z - 1, "north")
                for i in range(2, d + 1):
                    m.wire(x, h + 2, z - i)
                m.rep(x + 1, h + 2, z - d, "east", 1 if d == 2 else 4)
                m.rail(h + 2, z - d, x + 1, x + 1, max(dec), dec)
        for j, x in enumerate(dec):
            for bit, z in enumerate((15, 19, 23)):
                wall(m, x, h + 1, z + extra, "north" if r >> bit & 1 else "south")
            if j:
                for z, d in [
                    (27, "north"),
                    (27 + 4 * j, "north"),
                    (41, "north"),
                    (39, "south"),
                ]:
                    wall(m, x, h + 1, z + extra, d)
            boosts = [11, 14, 26] if j else [11, 14]
            m.route(
                x, h, (41 if j else 23) + extra, 11 + extra, [b + extra for b in boosts]
            )
            m.put(x, h, 10 + extra, m.shade)
            m.put(x, h + 1, 10 + extra, "redstone_torch[lit=true]")
            m.put(x, h + 2, 10 + extra, m.shade)
            if j:
                m.route(x, h + 2, 9 + extra, lock + 1, [13, 10] if square else [9, 7])
                taps = [a + 2 for a in xs if (j - 1) * middle <= a < j * middle]
                m.rail(h + 2, lock + 1, x, min(taps), max(taps), taps)
            else:
                m.route(
                    x,
                    h + 2,
                    9 + extra,
                    1,
                    [13, 10, 8, 5, 3] if square else [9, 7, 5, 3],
                )
                m.rail(h + 2, 1, x, min(xs) - 1, max(xs) - 1, [a - 1 for a in xs])
    for y in range(32):
        for x in range(w):
            if (x, y, 0) not in m.blocks:
                m.put(x, y, 0, "black_concrete")
    # El jugador mira al sur. El byte bajo queda al este.
    pins["BE"].reverse()
    return m, pins, face


def pair(body, pins, face, pitch):
    """Una sola dirección y reloj para dos mitades de una palabra de VIDEO."""
    m = Panel()
    w = 16 * pitch
    back = pins["CLK"][0][2]
    end = back + 17
    both = {k: [] for k in PORTS}
    grid = [[] for _ in range(8)]
    for dx in (w, 0):
        for (x, y, z), block in body.blocks.items():
            # En paso 4 la última columna de bloqueo se intercala con el
            # retorno de la pieza siguiente. No deben compartir bloques.
            assert (x + dx, y, z) not in m.blocks
            m.put(x + dx, y, z, block)
        for row, points in zip(grid, face, strict=True):
            row.extend((x + dx, y, z) for x, y, z in points)
        for name in ("WD", "Q", "BE"):
            for x, y, z in pins[name]:
                x += dx
                lo, hi = (z + 1, end) if name == "Q" else (end, z + 1)
                m.route(x, y, lo, hi, [lo, lo + 8 if name == "Q" else lo - 8, hi])
                both[name].append((x, y, end))
    n = 0
    for name in ("ROW", "WE", "CLK"):
        for x, _, _ in pins[name]:
            m.shade = "red_concrete" if name == "CLK" else "lime_concrete"
            z = back + 3 + 3 * n
            n += 1
            center = x + w // 2
            both[name].append((center, 11, end))
            m.route(center, 11, end, z + 1, [end, z + 1])
            m.wire(center, 11, z)
            wall(m, center, 10, z - 1, "north")
            m.wire(center, 9, z - 1)
            wall(m, center, 8, z, "south")
            m.wire(center, 7, z)
            for tx in (x, x + w):
                m.line((center, 7, z), (tx, 7, z), range(1, w // 2, 13))
                m.shaft(tx, 3, z, 7, False)
                m.route(tx, 3, z - 1, back + 1, [z - 1, max(back + 1, z - 9), back + 1])
    return m, both, grid


def fixture(out, name, m, pins, face):
    bench = Panel()
    bench.blocks = m.blocks.copy()
    for key, bus in pins.items():
        for x, y, z in bus:
            bench.on(x, y, z + 1, LAMP if key == "Q" else LEVER)
    return {
        "pines": {k: [(x, y, z + 1) for x, y, z in v] for k, v in pins.items()},
        "sondas": {"Q": pins["Q"], "PIX": [pt for row in face for pt in row]},
        "caja": bench.save(out / (name + ".schem")),
        "ocupados": len(bench.blocks),
    }


def save(out, pitch, layers=2):
    out.mkdir(parents=True, exist_ok=True)
    m, pins, face = tile(pitch)
    board, ports, grid = pair(m, pins, face, pitch)
    if pitch == 4:
        # VIDEO reúne las salidas de varias parejas antes de compactarlas.
        board.blocks = {p: b for p, b in board.blocks.items() if p[2] != 0}
        bank = {
            "caja": board.save(out / "banco.schem"),
            "pines": ports,
            "salidas": grid,
            "ocupados": len(board.blocks),
        }
        m, pins, face, d = compact(m, pins, face, layers)
        board, ports, grid, depth = compact(board, ports, grid, layers)
    box = m.save(out / "TILE.schem")
    info = {
        "revision": 2 if pitch == 4 else 1,
        "ancho": 16,
        "paso_pixel": [2, 2] if pitch == 4 else [pitch, 4],
        "caja": box,
        "ocupados": len(m.blocks),
        "pines": pins,
        "frente": face,
    }
    info.update(
        origen=[0, 0, 0],
        paso=[16 * pitch, 32, box[2] + 1],
        puertos={
            k: {
                "cara": "sur",
                "ancho": len(v),
                "sentido": "salida +Z" if k == "Q" else "entrada -Z",
                "orden": "LSB primero",
            }
            for k, v in pins.items()
        },
    )
    info["ensayo"] = fixture(out, "ensayo", m, pins, face)
    info["pareja"] = {
        "origenes": [[16 * pitch, 0, 0], [0, 0, 0]],
        "caja": board.save(out / "pareja.schem"),
        "pines": ports,
        "frente": grid,
        "ocupados": len(board.blocks),
        "cableado": len(board.blocks) - 2 * len(m.blocks),
    }
    if pitch == 4:
        info["banco"] = bank
        info["matriz"] = coordinates(face, d)
        info["pareja"]["matriz"] = coordinates(grid, depth)
        info["pareja"]["origenes"] = [[64, 0, depth], [0, 0, depth]]
        info["pareja"]["extra_sobre_banco"] = len(board.blocks) - bank["ocupados"]
    info["integracion"] = fixture(out, "integracion", board, ports, grid)
    (out / "pines.json").write_text(json.dumps(info, indent=2) + "\n")
    print(
        out, box, info["ocupados"], info["pareja"]["caja"], info["pareja"]["cableado"]
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--paso", type=int, choices=[4, 5, 6], default=4)
    p.add_argument("--destino", type=Path, default=HERE)
    p.add_argument("--capas", type=int, choices=[1, 2], default=2)
    args = p.parse_args()
    save(args.destino, args.paso, args.capas)
