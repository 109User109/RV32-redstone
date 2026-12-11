"""Colocación por contorno en una cuadrícula de cuatro por ocho bloques."""

from collections import defaultdict
from cableado import Board, Wiring


class Pieces:
    def __init__(self):
        self.parts = {}

    def part(self, name):
        self.parts[name] = Wiring(Board())
        return self.parts[name]

    def assemble(self, places):
        board = Board()
        w = Wiring(board)
        for name, part in self.parts.items():
            dx, dz, mirror, *levels = places[name]
            dy = levels[0] if levels else 0

            def tr(p):
                x, y, z = p
                return (dx - x if mirror else dx + x, y + dy, dz + z)

            for p, b in part.m.blocks.items():
                if mirror:
                    b = (
                        b.replace("east", "TEMP")
                        .replace("west", "east")
                        .replace("TEMP", "west")
                    )
                board.put(*tr(p), b)
            for n, p in part.src.items():
                w.site(n, tr(p), True)
            for n, pts in part.sinks.items():
                for p in pts:
                    w.site(n, tr(p), False)
        return w


def stacked(parts, width, seed=0):
    """Colocación en altura. Las columnas de los bornes inferiores se reservan hasta arriba."""
    maxlevel = 20

    def shape(part, name):
        coords = {(x // 4, y // 8, z // 8) for x, y, z in part.m.blocks}
        sites = list(part.src.values()) + [
            p for pts in part.sinks.values() for p in pts
        ]
        for x, h, z in sites:
            for yy in range(h // 8, maxlevel):
                coords.add((x // 4, yy, z // 8))
        if name == "interfaz":
            # Cajas reservadas frente a los pines: RF girado, IMM, DEC y el
            # espacio previsto para STATE. Se miden también sus aproximaciones.
            for x0, x1, z0, z1 in [
                (8, 138, -138, -1),
                (138, 242, -48, -1),
                (142, 224, -123, -52),
                (246, 380, -80, -1),
            ]:
                for xx in range(x0 // 4, x1 // 4 + 1):
                    for zz in range(z0 // 8, z1 // 8 + 1):
                        for yy in range(maxlevel):
                            coords.add((xx, yy, zz))
        left = min(x for x, y, z in coords)
        north = min(z for x, y, z in coords)
        # Dilatación conservadora de una celda en X y de una en Z a la derecha.
        mask = defaultdict(int)
        for x, y, z in coords:
            for dz in (0, 1):
                mask[z - north + dz, y] |= 3 << (x - left)
        wide = max(row.bit_length() for row in mask.values())
        length = max(z for z, y in mask) + 1
        return left, north, wide, length, mask

    shapes = {n: shape(w, n) for n, w in parts.parts.items()}
    space = defaultdict(int)
    depth = 0
    places = {}
    order = sorted(
        shapes, key=lambda n: (n != "interfaz", -shapes[n][2] * shapes[n][3])
    )
    if seed:
        import random

        rng = random.Random(seed)
        order = order[:1] + sorted(
            order[1:],
            key=lambda n: -shapes[n][2] * shapes[n][3] * rng.uniform(0.4, 1.8),
        )
    for n in order:
        left, north, wide, length, mask = shapes[n]
        best = None
        for floor in (0,) if n == "interfaz" else (0, 4, 8):
            rows = [
                (z, y + floor, v) for (z, y), v in mask.items() if y + floor < maxlevel
            ]
            # El extremo de cada torre queda reservado al mover su origen.
            for flip in (False,) if n == "interfaz" else (False, True):
                grid = [
                    (z, y, int(format(v, f"0{wide}b")[::-1], 2) if flip else v)
                    for z, y, v in rows
                ]
                grid.sort(key=lambda a: -a[2].bit_count())
                for z in range(depth + 2):
                    score0 = max(depth, z + length) + floor * 0.65
                    if best and score0 > best[0][0]:
                        continue
                    for x in range(width - wide + 1):
                        score = (
                            score0,
                            z + floor * 0.75,
                            abs(x + wide / 2 - width / 2),
                            flip,
                        )
                        if best and score >= best[0]:
                            continue
                        if any(
                            space.get((z + rz, h), 0) & (v << x) for rz, h, v in grid
                        ):
                            continue
                        best = (score, x, z, floor, grid, flip)
        if not best:
            raise ValueError((n, width, wide))
        _, x, z, floor, grid, flip = best
        for rz, h, v in grid:
            space[z + rz, h] |= v << x
        depth = max(depth, z + length)
        places[n] = (
            (x + wide + left - 2) * 4 if flip else (x - left) * 4,
            (z - north) * 8,
            flip,
            floor * 8,
        )
    return places
