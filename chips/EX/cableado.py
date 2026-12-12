"""Pistas ortogonales, derivaciones aisladas y conexiones verticales de EX."""

import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from REG.generar import wall
from ROM256.sponge import Mundo

COLOR = "blue_concrete"


class Board(Mundo):
    shade = COLOR

    def put(self, x, y, z, b):
        super().put(x, y, z, self.shade if b in ("stone", COLOR) else b)

    def shaft(self, x, h, z, top, output):
        assert top >= h and (top - h) % 4 == 0
        if output:
            self.put(x, h, z, COLOR)
            for y in range(h + 1, top + 1):
                self.put(x, y, z, "redstone_torch[lit=true]" if (y - h) % 2 else COLOR)
        else:
            self.wire(x, top, z)
            for y in range(top, h, -4):
                wall(self, x, y - 1, z + 1, "south")
                self.wire(x, y - 2, z + 1)
                wall(self, x, y - 3, z, "north")
                self.wire(x, y - 4, z)

    def line(self, p, q, boosts=(), glass=False):
        x, y, z = p
        tx, ty, tz = q
        assert y == ty and (x == tx or z == tz)
        dx = (tx > x) - (tx < x)
        dz = (tz > z) - (tz < z)
        direction = {
            (1, 0): "east",
            (-1, 0): "west",
            (0, 1): "south",
            (0, -1): "north",
            (0, 0): "south",
        }[dx, dz]
        for i in range(abs(x - tx) + abs(z - tz) + 1):
            xx, zz = x + i * dx, z + i * dz
            if i in boosts:
                self.rep(xx, y, zz, direction)
            elif glass:
                self.put(xx, y - 1, zz, "glass")
                self.put(xx, y, zz, "wire")
            else:
                self.wire(xx, y, zz)


class Wiring:
    def __init__(self, m):
        self.m = m
        self.src = {}
        self.sinks = defaultdict(list)
        self.used = set()

    def site(self, signal, pt, source):
        x, y, z = pt
        assert x % 4 == 0 and y % 4 == 0 and z % 8 == 0, (signal, pt)
        assert (x, z) not in self.used, (signal, pt)
        self.used.add((x, z))
        if source:
            assert signal not in self.src, signal
            self.src[signal] = pt
        else:
            self.sinks[signal].append(pt)

    def connect(self, front=0, compact=True, back=None):
        # El trazado de la revisión 1 permite repetir la comparación original.
        pitch, margin, offsets = (4, 48, (3, 5)) if compact else (8, 16, (4,))
        sites = [p for bus in self.sinks.values() for p in bus] + list(
            self.src.values()
        )
        rows = [
            z + d
            for z in range(min(z for _, _, z in sites), max(z for _, _, z in sites), 8)
            for d in offsets
            if z + d >= front and (back is None or z + d <= back)
        ]
        # Cada tramo pasa por encima de los bloques que cruza; las señales
        # cortas pueden quedarse por debajo de la cubierta más alta.
        base = 4
        roof = {}
        for x, y, z in self.m.blocks:
            k = x // 4, z // 8
            roof[k] = max(roof.get(k, 0), y)

        @lru_cache(None)
        def clearance(axis, fixed, lo, hi):
            if axis == "h":
                cells = (
                    (i, j)
                    for i in range((lo - 2) // 4, (hi + 4) // 4 + 1)
                    for j in range((fixed - 2) // 8, (fixed + 2) // 8 + 1)
                )
            else:
                cells = (
                    (i, j)
                    for i in range((fixed - 2) // 4, (fixed + 4) // 4 + 1)
                    for j in range((lo - 2) // 8, (hi + 2) // 8 + 1)
                )
            return 3 + max((roof.get(k, -3) for k in cells), default=0)

        space = defaultdict(list)
        layers = 0
        lengths = []

        # Primero las señales con más destinos. Las vías Z de salida
        # y entrada a planos contiguos comparten altura y tabla de ocupación.
        def priority(net):
            pts = [self.src[net], *self.sinks[net]]
            return (
                -len(pts),
                -sum(max(p[i] for p in pts) - min(p[i] for p in pts) for i in (0, 2)),
                net,
            )

        before = len(self.m.blocks)
        colors = {
            "A": COLOR,
            "B": COLOR,
            "d": COLOR,
            "shift": COLOR,
            "I": COLOR,
            "Y": "light_blue_concrete",
            "PC": "cyan_concrete",
            "NPC": "cyan_concrete",
        }
        for name in sorted(self.sinks, key=priority):
            origin = self.src[name]
            ends = self.sinks[name]
            columns = defaultdict(list)
            for x, h, z in ends:
                columns[x].append(z)
            xs = list(columns) + [origin[0]]
            xl, xr = min(xs), max(xs)
            zs = [p[2] for p in [origin, *ends]]
            # Concentrar los cruces en el extremo norte de cada red.
            mid = min(zs) + 16 if compact else (min(zs) + max(zs)) / 2
            choices = sorted(rows, key=lambda r: abs(r - mid))
            allowed = {}
            for row in choices:
                if row < min(zs) - margin or row > max(zs) + margin:
                    continue
                source_lim = (
                    clearance(
                        "v", origin[0] + 2, min(row, origin[2]), max(row, origin[2])
                    )
                    - 4
                )
                cols_lim = max(
                    clearance("v", x + 2, min(row, min(dest)), max(row, max(dest)))
                    for x, dest in columns.items()
                )
                allowed[row] = max(
                    source_lim, cols_lim, clearance("h", row, xl, xr) - 2
                )
            for level in range(48):
                plane = base + pitch * level
                for row, limit in allowed.items():
                    if plane < limit:
                        continue
                    paths = [
                        ((plane + 2, row), xl, xr),
                        (
                            (plane + 4, origin[0]),
                            min(row, origin[2]),
                            max(row, origin[2]),
                        ),
                    ]
                    paths.extend(
                        ((plane, x), min(row, min(dest)), max(row, max(dest)))
                        for x, dest in columns.items()
                    )
                    if all(
                        all(b + 2 < lo or a > hi + 2 for lo, hi in space.get(key, ()))
                        for key, a, b in paths
                    ):
                        break
                else:
                    continue
                for key, a, b in paths:
                    space[key].append((a, b))
                break
            else:
                raise ValueError(("no hay capa de cableado", name))
            layers = max(layers, level + 1)
            y = plane
            if compact:
                self.m.shade = colors.get(name[0], "gray_concrete")
            self.route(origin, ends, columns, row, y, compact)
            lengths.append((name, level, row))
        self.m.shade = COLOR
        return {
            "bloques": len(self.m.blocks) - before,
            "planos": layers,
            "redes": len(lengths),
            "altura_inicial": base,
        }

    def route(self, origin, ends, columns, row, y, compact):
        m = self.m
        sx, sh, sz = origin
        src_y = y + 4
        m.shaft(sx, sh, sz, src_y, True)
        m.rep(sx + 1, src_y, sz, "east")
        # Un inversor al entrar y otro al salir de la troncal.
        direction = 1 if row > sz else -1
        before = row - direction
        m.line(
            (sx + 2, src_y, sz),
            (sx + 2, src_y, before),
            range(10, abs(before - sz), 12),
        )
        wall(m, sx + 2, src_y - 1, row, "south" if direction == 1 else "north")
        cy = y + 2
        xs = [x + 2 for x in columns]
        x0 = sx + 2
        m.wire(x0, cy, row)
        for step, end in ((-1, min(xs)), (1, max(xs))):
            if (end - x0) * step <= 0:
                continue
            m.line(
                (x0 + step, cy, row), (end, cy, row), range(8, abs(end - x0) - 1, 12)
            )
        for x, dest in columns.items():
            for step, target in ((-1, min(dest)), (1, max(dest))):
                if (target - row) * step <= 0:
                    continue
                wall(m, x + 2, y + 1, row + step, "south" if step == 1 else "north")
                # Coordenadas de toma múltiplos de ocho. Nunca poner ahí un repetidor.
                start = row + step
                distance = abs(target - start)
                boosters = range(9, distance, 12) if compact else range(6, distance, 8)
                m.line((x + 2, y, start), (x + 2, y, target), boosters)
        for x, h, z in ends:
            m.rep(x + 1, y, z, "west")
            m.shaft(x, h, z, y, False)


def cable(m, points):
    """Cable unidireccional con regeneración en tramos rectos y en los extremos."""

    def heading(a, b):
        dx = b[0] - a[0]
        dz = b[2] - a[2]
        return {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[
            dx, dz
        ]

    straight = {
        i: heading(a, b)
        for i, (a, b, c) in enumerate(zip(points, points[1:], points[2:]), 1)
        if heading(a, b) == heading(b, c) and a[1] == b[1] == c[1]
    }
    last = 0
    for i in range(1, len(points) - 1):
        if i in straight and (i == 1 or i == len(points) - 2 or i - last >= 8):
            m.rep(*points[i], straight[i])
            last = i
        else:
            m.wire(*points[i])
        assert i - last <= 15, ("atenuación", points[i], last, i)


def fan(w, ports, side, west=False):
    """Abre por caras norte/sur los pines hacia columnas separadas de cuatro bloques."""
    if not ports:
        return
    m = w.m
    step = 1 if side == "south" else -1
    dx = -1 if west else 1
    xs = sorted({dx * pt[0] for _, pt, _ in ports})
    dest = {}
    last = xs[0] - 4
    for x in xs:
        last = max(last + 4, (x + 3) // 4 * 4)
        dest[x] = last
    delay = {xs[-1]: 0}
    for left, right in zip(reversed(xs[:-1]), reversed(xs[1:])):
        delay[left] = max(
            0, delay[right] + (2 if right - left == 2 else 0) - max(0, right - left - 3)
        )
    by_col = defaultdict(list)
    for name, pt, source in ports:
        by_col[pt[0]].append((name, pt, source))
    # Los bornes altos quedan dentro, para que sus columnas de subida
    # nunca atraviesen la salida de un piso superior.
    for x, entries in by_col.items():
        previous = None
        for name, pt, source in sorted(entries, key=lambda v: -v[1][1]):
            h = pt[1]
            path = [pt]

            def extend(xx, yy, path=path):
                path.append((xx, yy, path[-1][2] + step))

            for _ in range(3 + delay[dx * x]):
                extend(x, h)
            xx = x
            for i in range(dest[dx * x] - dx * x):
                if i % 4 == 0:
                    extend(xx, h)
                    extend(xx, h)
                extend(xx, h)
                xx += dx
                path.append((xx, h, path[-1][2]))
            height = (h + 3) // 4 * 4
            end = step * path[-1][2] + 9
            if previous is not None:
                end = max(end, previous + 8)
            end = (end + 7) // 8 * 8
            previous = end
            while step * path[-1][2] < end:
                remain = end - step * path[-1][2]
                yy = h + min(height - h, max(0, 7 - remain))
                extend(xx, yy)
            if source:
                cable(m, path)
            else:
                cable(m, list(reversed(path)))
            w.site(name, path[-1], source)
