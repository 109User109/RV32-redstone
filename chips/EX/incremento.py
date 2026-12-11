"""PC+4 dedicado: cuatro planos de ocho bits con acarreo plegado."""

from cableado import Board, COLOR
from REG.generar import wall


def increment():
    chip = Board()
    p = {"A": [], "Y": []}
    for floor in range(4):
        m = Board()
        # El polvo acumula 'algún bit anterior vale cero'. Cada repetidor
        # delante de la inyección impide que un bit alto altere los bajos.
        for t in range(1, 63):
            if t % 8 == 4:
                m.rep(t, 5, 3, "east")
            else:
                m.wire(t, 5, 3)
        if floor < 3:
            m.rep(63, 5, 3, "east")
            for h in range(5, 14):
                m.put(64, h, 3, COLOR if h % 2 else "redstone_torch[lit=true]")
        if floor:
            # El origen es el extremo de la columna del plano previo.
            m.blocks.pop((1, 5, 3))
            m.rep(1, 5, 3, "east")
        for i in range(8):
            bit = floor * 8 + i
            x = 4 + 8 * i
            m.rep(x, 7, 0, "south")
            m.put(x, 7, 1, COLOR)
            wall(m, x + 1, 7, 1, "east")
            m.wire(x + 2, 7, 1)
            for xx, stop in ((x, 3), (x + 2, 7)):
                for z in range(2, stop + 1):
                    if z == 2:
                        m.rep(xx, 7, z, "south")
                    else:
                        m.wire(xx, 7, z)
            if bit >= 2:
                wall(m, x + 1, 6, 3, "east")
            wall(m, x + 3, 6, 7, "east")
            m.wire(x + 3, 5, 7)
            m.rep(x + 3, 5, 8, "south")
            m.put(x + 3, 5, 9, COLOR)
            wall(m, x + 4, 5, 9, "east")
            m.wire(x + 5, 5, 9)
            m.rep(x - 1, 5, 4, "south")
            m.put(x - 1, 5, 5, COLOR)
            wall(m, x, 5, 5, "east")
            m.wire(x + 1, 5, 5)
            for xx, first in ((x - 1, 6), (x + 1, 6), (x + 3, 10), (x + 5, 10)):
                for z in range(first, 15):
                    if z == first:
                        m.rep(xx, 5, z, "south")
                    else:
                        m.wire(xx, 5, z)
            for z, pc, carry in ((12, 1, 0), (14, 0, 1)):
                if bit < 2 and not pc:
                    continue
                wall(m, x + 4, 4, z, "east" if pc else "west")
                if bit >= 2:
                    wall(m, x, 4, z, "west" if carry else "east")
                for xx in range(x if bit >= 2 else x + 2, x + 5):
                    m.wire(xx, 3, z)
                wall(m, x + 2, 2, z + 1, "south")
            for z in range(13, 17):
                m.wire(x + 2, 1, z)
            m.rep(x + 2, 1, 17, "south")
            for n, xx, h, z in (("A", x, 7, 0), ("Y", x + 2, 1, 17)):
                p[n].append(((64 - xx if floor % 2 else xx) + 1, 8 * floor + h, z))
        for (x, h, z), b in m.blocks.items():
            if floor % 2:
                b = (
                    b.replace("east", "TMP")
                    .replace("west", "east")
                    .replace("TMP", "west")
                )
            chip.put((64 - x if floor % 2 else x) + 1, 8 * floor + h, z, b)
    return chip, p
