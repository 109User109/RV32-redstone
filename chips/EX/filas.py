"""Camino de datos de 32 carriles. Las únicas conexiones entre bits son
el acarreo de ADD y PC+4 y las líneas comunes de selección."""

from cableado import COLOR  # isort: split

from ADD.generar import design
from REG.generar import wall


def bars(w, left, base):
    m = w.m

    # Coordenadas relativas al primer bit. Z crece hacia los sumadores.
    def pt(x, y, z):
        return (left + x, y, base + z)

    def rep(x, y, z, d="south"):
        m.rep(*pt(x, y, z), d)

    def wire(x, y, z):
        m.wire(*pt(x, y, z))

    def block(x, y, z):
        m.put(*pt(x, y, z), COLOR)

    def torch(x, y, z, d):
        wall(m, *pt(x, y, z), d)

    def line(x, y, z, end, boosts=()):
        direction = 1 if end > z else -1
        for i in range(z, end + direction, direction):
            if i in boosts:
                rep(x, y, i, "south" if direction > 0 else "north")
            else:
                wire(x, y, i)

    def site(key, x, y, z, src=False):
        w.site(key, pt(x, y, z), src)

    def command(name, h, z, inv=True):
        # Un escalón por bloque, bajo los otros tres conectores del octeto.
        start = z // 8 * 8
        a = -left + 4 + 12 * ((z % 8) // 2) + (4 if h == 12 else 0)
        site((name, 0), a, h + 8, start)
        rep(a + 1, h + 8, start, "east")
        line(a + 2, h + 8, start, z)
        rep(a + 3, h + 8, z, "east")
        wire(a + 4, h + 8, z)
        for i in range(1, 7):
            wire(a + 4 + i, h + 8 - i, z)
        for xx in range(a + 11, -7):
            if (xx - a - 11) % 12 == 0:
                rep(xx, h + 2, z, "east")
            else:
                wire(xx, h + 2, z)
        rep(-7, h + 2, z, "east")
        if inv:
            block(-6, h + 2, z)
            torch(-5, h + 2, z, "east")
        else:
            wire(-6, h + 2, z)
            rep(-5, h + 2, z, "east")
        for xx in range(-4, 383):
            if xx % 12 == 2:
                rep(xx, h + 2, z, "east")
            else:
                wire(xx, h + 2, z)

    def product(x, h, z, inputs, out, ctrl=None, north=False, dual=False):
        # Cada antorcha de entrada detecta una condición incumplida.
        # La antorcha inferior sólo conduce cuando se cumple todo el término.
        taps = []
        for offset in inputs:
            dx = 1 if offset in (0, 4) else -1
            taps.append(offset + dx)
            torch(x + offset + dx, h - 1, z, "east" if dx == 1 else "west")
        if ctrl:
            for off, side in [(10, "south"), (8, "north")] if dual else [(10, "south")]:
                torch(x + off, h + 1, z, side)
                wire(x + off, h, z)
                torch(x + off - 1, h - 1, z, "west")
                taps.append(off - 1)
        for xx in range(min(out, *taps), max(out, *taps) + 1):
            wire(x + xx, h - 2, z)
        torch(x + out, h - 3, z + (-1 if north else 1), "north" if north else "south")

    # Selección de entradas, lógica y control de destino.
    # Z del término, desplazamientos en X de entrada y salida,
    # señal de selección y polaridad del control compartido.
    front = [
        (27, 4, 8, "breg", True),
        (29, 8, 8, "breg", False),
        (33, 4, 4, "breg", True),
        (35, 8, 4, "breg", False),
        (37, 0, 0, None, True),
        (39, 2, 8, "yshift", True),
        (41, 8, 8, "lui", True),
        (67, 6, 0, None, True),
        (95, 6, 0, "relative", True),
        (97, 0, 0, "relative", False),
        (99, 4, 4, "r", True),
        (101, 8, 4, "r", False),
    ]
    # En la capa lógica los pares 0/2 y 4/6 son A/!A y D/!D.
    logic = [
        (57, [0, 6], "yxor"),
        (59, [2, 4], "yxor"),
        (61, [0], "yor"),
        (63, [4], "yor"),
        (65, [0, 4], "yand"),
        (67, [8], None),
    ]
    for z, i, o, n, inv in front:
        if n:
            command(n, 24, z - 1, inv)
    for z, ii, n in logic:
        if n:
            command(n, 12, z - 1)
    command("link", 12, 90)
    command("take", 12, 92, False)
    command("jr", 12, 94, False)
    command("ysum", 12, 146)
    command("take", 12, 148)
    command("jr", 12, 150)

    # ADD de 32 bits desplegado en un piso, en el mismo paso que los selectores.
    adder, pins = design(32, 1)
    # Esta geometría permite entregar ambos operandos sin cables de enlace.
    for bit in range(32):
        assert pins["A"][bit] == [5 + 12 * bit, 9, -2]
        assert pins["B"][bit] == [9 + 12 * bit, 9, -2]
        assert pins["Y"][bit] == [8 + 12 * bit, 3, 34]
    assert pins["SUB"] == [[0, 11, -2]]
    for (x, y, z), b in adder.blocks.items():
        m.put(*pt(x - 5, 11 + y, 108 + z), b)
    # SUB y salida del comparador de orden para el bit menos significativo.
    for name, h, z, row, off in [("sub", 22, 106, 104, -5), ("slt", 8, 56, 48, 0)]:
        a = -left + 52
        top = (h + 3) // 4 * 4
        site((name, 0), a, top, row)
        rep(a + 1, top, row, "east")
        line(a + 2, top, row, z)
        for xx in range(a + 3, off):
            yy = max(h, top - (xx - a - 2))
            if xx in (off - 1, off - 9) or (name == "slt" and xx == -14):
                rep(xx, yy, z, "east")
            else:
                wire(xx, yy, z)

    for bit in range(32):
        x = 12 * bit
        for dx, name in enumerate(("A", "B", "I")):
            site((name, bit), x + dx * 4, 24, 16)
            rep(x + dx * 4, 24, 17)
        for dx, name in ((0, "shift"), (4, "PC")):
            site((name, bit), x + dx, 20, 0)
            wire(x + dx, 20, 1)
            wire(x + dx + 1, 20, 1)
            line(x + dx + 2, 20, 1, 18, [2, 14])
            for j in range(1, 5):
                wire(x + dx + 2, 20 + j, 18 + j)
        for dx, end in ((0, 97), (2, 39), (4, 99), (6, 95), (8, 101)):
            line(x + dx, 24, 23 if dx in (2, 6) else 18, end, range(24, 101, 12))
        for z, i, o, n, inv in front:
            product(x, 24, z, [i], o, n, z < 30)
        # El segundo operando de CMP vuelve hacia el frente por debajo de I.
        line(x + 8, 20, 28, 22, [24])
        for j in range(1, 13):
            wire(x + 8, 20 - j, 22 - j)
        line(x + 8, 8, 9, -7, [9, -3, -7])
        site(("d", bit), x + 8, 8, -8, True)
        # A y D con las dos polaridades. SHIFT y LUI comparten salida.
        for dx, start in ((0, 38), (4, 34), (8, 40)):
            line(x + dx, 20, start, 44, [43])
            for j in range(1, 9):
                wire(x + dx, 20 - j, 44 + j)
            rep(x + dx, 12, 53)
            if dx == 8:
                line(x + 8, 12, 54, 67, [55, 64])
            else:
                block(x + dx, 12, 54)
                torch(x + dx + 1, 12, 54, "east")
                wire(x + dx + 2, 12, 54)
                for rail in (dx, dx + 2):
                    line(x + rail, 12, 55, 65, [55])
        for z, ii, n in logic:
            product(x, 12, z, ii, 0, n, True)
        plus_four(x, bit, wire, rep, block, torch, line)
        # PC+4 se copia a Y en enlace y a NPC cuando !take y !jr.
        product(x, 12, 91, [2], 0, ctrl=True, north=True)
        product(x, 12, 93, [2], 4, ctrl=True, north=True, dual=True)
        line(x, 20, 96, 105, [104])
        line(x + 4, 20, 100, 105, [104])
        # ADD.Y está en Z=142 y en Y=14. Bajar dos peldaños.
        wire(x + 3, 14, 143)
        wire(x + 3, 13, 144)
        line(x + 3, 12, 145, 151, [146])
        # Suma hacia Y, salto relativo y JALR. JALR fuerza el bit cero a 0.
        for z in (147, 149, 151):
            if z != 151 or bit:
                product(x, 12, z, [3], 0 if z == 147 else 4, True, True)
        for offset, net, last in ((0, "Y", 146), (4, "NPC", 150)):
            m.shade = "light_blue_concrete" if net == "Y" else "cyan_concrete"
            line(x + offset, 8, last, -7, [*range(143, -5, -12), -7])
            site((net, bit), x + offset, 8, -8, True)
            m.shade = COLOR


def plus_four(x, bit, wire, rep, block, torch, line):
    # Mismo acarreo activo bajo de incremento.py, ahora sin pliegues.
    z = 69
    wire(x, 20, z - 1)
    rep(x, 20, z)
    block(x, 20, z + 1)
    torch(x + 1, 20, z + 1, "east")
    wire(x + 2, 20, z + 1)
    for a, last in ((x, 3), (x + 2, 7)):
        line(a, 20, z + 2, z + last, [z + 2])
    for xx in range(max(0, x - 1), min(x + 11, 383)):
        if xx % 12 == 0 and xx:
            rep(xx, 18, z + 3, "east")
        else:
            wire(xx, 18, z + 3)
    if bit >= 2:
        torch(x + 1, 19, z + 3, "east")
    torch(x + 3, 19, z + 7, "east")
    wire(x + 3, 18, z + 7)
    rep(x + 3, 18, z + 8)
    block(x + 3, 18, z + 9)
    torch(x + 4, 18, z + 9, "east")
    wire(x + 5, 18, z + 9)
    if bit >= 2:
        rep(x - 1, 18, z + 4)
        block(x - 1, 18, z + 5)
        torch(x, 18, z + 5, "east")
        wire(x + 1, 18, z + 5)
        for xx in (x - 1, x + 1):
            line(xx, 18, z + 6, z + 14, [z + 6])
    for xx in (x + 3, x + 5):
        line(xx, 18, z + 10, z + 14, [z + 10])
    for k in (12, 14):
        if bit < 2 and k == 14:
            continue
        torch(x + 4, 17, z + k, "east" if k == 12 else "west")
        if bit >= 2:
            torch(x, 17, z + k, "east" if k == 12 else "west")
        for xx in range(x if bit >= 2 else x + 2, x + 5):
            wire(xx, 16, z + k)
        torch(x + 2, 15, z + k + 1, "south")
    line(x + 2, 14, z + 13, z + 17, [z + 17])
    wire(x + 2, 14, 87)
    wire(x + 2, 13, 88)
    line(x + 2, 12, 89, 93, [90])
