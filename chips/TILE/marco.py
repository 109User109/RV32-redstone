"""Bisel frontal y tapas escalonadas que cubren las salidas desde el puesto."""


def cabinet(m, points):
    xmin = min(p[0] for p in points)
    xmax = max(p[0] for p in points) + 1
    ymin = min(p[1] for p in points)
    ymax = max(p[1] for p in points) + 1
    z = points[0][2]
    w = (xmax - xmin + 1) // 2
    h = (ymax - ymin + 1) // 2
    center = xmin + w
    black = "black_concrete"
    slate = "gray_concrete"
    cyan = "cyan_concrete"
    ice = "light_gray_concrete"
    gold = "yellow_concrete"
    # Dos juntas oscuras, carcasa y cantoneras turquesa.
    for x in range(xmin - 5, xmax + 6):
        for y in range(ymin - 5, ymax + 6):
            dx = max(xmin - x, x - xmax)
            dy = max(ymin - y, y - ymax)
            dist = max(dx, dy)
            if dist <= 0:
                continue
            color = black if dist in (1, 2, 5) else slate
            if dist in (3, 4) and (dx > -9 and dy > -9):
                color = cyan
            if dy == 3 and y < ymin and 0 < x - xmin < 10:
                color = gold if (x - xmin) % 3 else black
            m.put(x, y, z, color)
            if dist == 5:
                for d in range(1, 9):
                    m.put(x, y, z + d, slate if d < 3 else black)
    # La primera tapa conserva el hueco para los circuitos del frente.
    top = ymax + h + 1
    bottom = ymin - h - 1
    for x in range(xmin - 5, xmax + 6):
        u = min(x - xmin, xmax - x)
        for y in range(bottom, top + 1):
            v = max(ymin - y, y - ymax)
            if v <= 5:
                continue
            color = black
            if v in (6, 7, h, h + 1):
                color = slate
            if h >= 16:
                if 10 <= v <= 13 and 0 <= u < 21 and u % 3 == 0:
                    color = slate
                if 16 <= v <= 18 and 0 <= u < 36 - v:
                    color = cyan
                if 22 <= v <= 23 and abs(x - center) < 4:
                    color = gold
            m.put(x, y, z + 8, color)
    for side in (-1, 1):
        edge = xmin - 5 if side < 0 else xmax + 5
        for y in range(bottom, top + 1):
            for d in range(9, 48 if w == 64 else 24):
                m.put(edge, y, z + d, black)
            for k in range(1, w - 2):
                u = edge + side * k
                color = slate if k in (1, w - 3) else black
                if 3 <= k <= 6:
                    color = cyan
                if k in (10, 13, 16) and ymin <= y <= ymax and y % 5 < 3:
                    color = slate
                m.put(u, y, z + (47 if w == 64 else 23), color)
        for y in range(bottom):
            for d in range(4):
                for r in range(3):
                    m.put(
                        edge - side * r,
                        y,
                        z + 8 + d,
                        ice if r == 1 and d == 0 else slate,
                    )
