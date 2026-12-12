"""Dos contadores Johnson de 12 bits. Cada uno recorre 24 palabras distintas."""

from generar import Clock, copy, BUTTON, PINS
from REG.generar import register, wall, LEVER, LAMP


def johnson(m, ox, z):
    reg, p = register(12, 1)
    copy(m, reg, ox, 0, z)
    xs = [x + ox for x, _, _ in p["Q"]]

    def down(x):
        m.wire(x, 5, z - 4)
        wall(m, x, 4, z - 5, "north")
        m.wire(x, 3, z - 5)
        wall(m, x, 2, z - 4, "south")
        m.wire(x, 1, z - 4)

    for i, x in enumerate(xs):
        m.put(x, 1, z + 6, LAMP)
        m.rep(x, 1, z + 7, "south")
        m.shaft(x, 1, z + 8, 5, True)
        m.line((x, 5, z + 7), (x, 5, z - 3), [0, 8])
        if i == 11:
            # La última salida vuelve invertida a D[0].
            m.line((x, 5, z - 4), (x, 5, z - 8), [0])
            m.line((x - 1, 5, z - 8), (ox - 3, 5, z - 8), [0, 14, 28, 39])
            m.line((ox - 3, 5, z - 7), (ox - 3, 5, z - 6))
            wall(m, ox - 3, 4, z - 5, "south")
            m.wire(ox - 3, 3, z - 5)
            wall(m, ox - 3, 2, z - 6, "north")
            m.line((ox - 3, 1, z - 6), (ox - 3, 1, z - 4))
            m.rep(ox - 3, 1, z - 3, "south")
            m.put(ox - 3, 1, z - 2, "stone")
            wall(m, ox - 2, 1, z - 2, "east")
            m.line((ox - 1, 1, z - 2), (ox, 1, z - 2))
        else:
            down(x)
            end = xs[i + 1]
            m.wire(x + 1, 1, z - 4)
            m.line((x + 1, 1, z - 3), (end - 1, 1, z - 3))
            m.line((end - 1, 1, z - 2), (end, 1, z - 2))
        m.rep(x, 1, z - 1, "south")
    m.on(ox + p["EN"][0], 3, z - 1, LEVER.replace("false", "true"))
    return [(x, 1, z + 5) for x in xs]


def counters(chip, balanced):
    m = Clock()
    copy(m, chip, 1, 2, 22)
    pp = {n: [(x + 1, y + 2, z + 22) for x, y, z in pts] for n, pts in PINS.items()}
    for n, b in (("RUN", LEVER), ("STEP", BUTTON)):
        x, y, z = pp[n][0]
        pp[n] = [(x - 1, y, z)]
        m.on(x - 1, y, z, b)
    m.line((10, 3, 21), (10, 3, 2), [13])
    m.line((11, 3, 2), (250, 3, 2), range(6, 239, 16))
    for i, center in enumerate((58, 250)):
        name = ("cerca", "lejos")[i]
        m.line((center, 3, 7), (center, 3, 11))
        for j in range(4):
            m.rep(center, 3, 3 + j, "south", 4 if balanced and not i else 1)
        m.shade = ("yellow_concrete", "cyan_concrete")[i]
        pp[name] = johnson(m, center - 20, 12)
        pp["clk_" + name] = [(center, 3, 12)]
    return m, pp
