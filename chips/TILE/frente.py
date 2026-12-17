"""Frente continuo. Cada bit alimenta una pareja de antorchas aislada."""

from REG.generar import LAMP, wall


def pixel(m, x, h):
    # Dos antorchas encienden la fila inferior y los dos bloques encima.
    # El polvo que une cada par se alterna en Z para aislar los vecinos.
    d = 4 + (x // 2) % 2
    for u in (x, x + 1):
        for j in (0, 1):
            m.put(u, h + j, 0, LAMP)
        wall(m, u, h, 1, "north")
        m.put(u, h + 1, 1, "gray_concrete")
        m.put(u, h, 2, "gray_concrete")
        for z in range(3, d):
            m.rep(u, h, z, "north")
        m.wire(u, h, d)
    m.rep(x, h, d + 1, "north")
    wall(m, x, h, d + 2, "north")
    m.put(x, h, d + 3, m.shade)
    for z in range(d + 4, 10):
        m.rep(x, h, z, "north")


def straight(m, x, h, a, b):
    if a == b:
        m.rep(x, h, a, "north")
    elif a > b:
        m.route(x, h, a, b, range(a, b - 1, -13))


def vertical(m, x, h, target, turn, start):
    # Una columna por bit. La pareja más central gira primero.
    invert = abs(h - target) % 4 == 2
    straight(m, x, h, start, turn + 4)
    if invert:
        m.put(x, h, turn + 3, m.shade)
        wall(m, x, h, turn + 2, "north")
    else:
        for z in (turn + 3, turn + 2):
            m.wire(x, h, z)
    m.rep(x, h, turn + 1, "north")
    if target >= h:
        m.put(x, h, turn, m.shade)
        for y in range(h + 1, target + 1):
            m.put(x, y, turn, "redstone_torch[lit=true]" if (y - h) % 2 else m.shade)
    else:
        m.wire(x, h, turn)
        other = turn - 1
        for y in range(h, target, -2):
            wall(m, x, y - 1, other, "north" if other < turn else "south")
            m.wire(x, y - 2, other)
            turn, other = other, turn
    straight(m, x, target, turn - 1, 10)


def horizontal(m, x, h, target, turn, back, end, high):
    m.rep(x, h, back, "north")
    for i in range(3):
        m.wire(x, h + (i if high else 0), back - 1 - i)
        m.wire(target, h + (i if high else 0), end + 1 + i)
    y = h + 2 * high
    straight(m, x, y, back - 4, turn + 1)
    m.line((x, y, turn), (target, y, turn), range(1, abs(x - target), 13))
    straight(m, target, y, turn - 1, end + 4)


def compact(board, pins, grid, layers=2):
    """Acepta las salidas de paso cuatro de uno o varios bancos, en orden de lectura."""
    rows, width = len(grid), len(grid[0])
    assert layers in (1, 2) and width % 4 == 0 and rows % 2 == 0
    low = min(y for row in grid for _, y, _ in row)
    # El frente ocupa Z=0…9. El tramo siguiente reduce la distancia
    # vertical. En el último, dos pisos intercalados comparten cada giro.
    start = 12 + rows + 4
    back = start + 10 + width // layers
    m = type(board)()
    m.shade = "cyan_concrete"
    for (x, y, z), b in board.blocks.items():
        if z > 0:
            m.put(x, y, z + back, b)
    face = []
    for row in grid:
        points = []
        for x, h, _ in row:
            col = (x - 2) // 4
            r = (h - low) // 4
            u = width + 2 * col
            y = low + rows + 2 * r
            rank = min(col, width - 1 - col)
            z = start + 5 + 2 * (rank // layers)
            horizontal(m, x, h, u, z, back, start, rank % layers)
            vertical(m, u, h, y, 12 + rows - abs(rows - 2 * r), start)
            pixel(m, u, y)
            points.append((u, y, 0))
        face.append(points)
    ports = {k: [(x, y, z + back) for x, y, z in v] for k, v in pins.items()}
    points = lamps([p for row in face for p in row])
    assert len(set(points)) == 4 * rows * width
    assert all(m.blocks[p] == LAMP for p in points)
    return m, ports, face, back


def lamps(points):
    return [(x + i, y + j, z) for x, y, z in points for j in (0, 1) for i in (0, 1)]


def coordinates(grid, depth):
    x, y, z = grid[-1][-1]
    return {
        "origen_inferior": [x, y, z],
        "columnas": len(grid[0]),
        "filas": len(grid),
        "lamparas_por_pixel": [2, 2],
        "paso_columna": [-2, 0, 0],
        "paso_fila": [0, -2, 0],
        "sonda": "esquina inferior de menor X de cada grupo",
        "fondo_adaptador": depth,
    }
