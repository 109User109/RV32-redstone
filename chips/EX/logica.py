"""Tablas combinacionales para el control y la selección por bit."""

from cableado import COLOR
from REG.generar import wall


def pla(m, source, terms, outputs, origin):
    """Matriz de productos. Cada fila compara literales y aporta a una o más salidas."""
    ox, oy, oz = origin
    zlast = 6 + 2 * len(terms)
    start = ox + 4 * len(outputs)
    for j, name in enumerate(source):
        x = start + 4 * j
        h = oy + 5
        m.rep(x, h, oz, "south")
        m.put(x, h, oz + 1, COLOR)
        wall(m, x + 1, h, oz + 1, "east")
        m.wire(x + 2, h, oz + 1)
        for pol, xx in ((1, x), (0, x + 2)):
            taps = [
                oz + 6 + 2 * i
                for i, (cond, _) in enumerate(terms)
                if cond.get(name) == pol
            ]
            if not taps:
                continue
            for z in range(oz + 2, max(taps) + 1):
                if z == oz + 2 or (z - oz) % 12 == 3 and z > oz + 3:
                    m.rep(xx, h, z, "south")
                else:
                    m.wire(xx, h, z)
    for i, (cond, outs) in enumerate(terms):
        z = oz + 6 + 2 * i
        taps = []
        for name, v in cond.items():
            x = start + 4 * source.index(name)
            wall(m, x + 1, oy + 4, z, "east" if v else "west")
            taps.append(x + 1)
        dest = [ox + 4 * outputs.index(n) for n in outs]
        # Destinos a la izquierda de todas las entradas. El plano de
        # literales y las pistas de salida comparten X a distinta altura.
        for x in range(min(*dest, *taps), max(*dest, *taps) + 1):
            if x % 12 == (ox + 2) % 12:
                m.rep(x, oy + 3, z, "west")
            else:
                m.wire(x, oy + 3, z)
        for x in dest:
            wall(m, x, oy + 2, z + 1, "south")
    for j, name in enumerate(outputs):
        # Las posiciones vacías reservan espacio entre pines de salida.
        if name is None:
            continue
        x = ox + 4 * j
        sel = [oz + 7 + 2 * i for i, (_, o) in enumerate(terms) if name in o]
        for z in range(min(sel), oz + zlast):
            if (z - oz) % 12 == 4:
                m.rep(x, oy + 1, z, "south")
            else:
                m.wire(x, oy + 1, z)
        m.rep(x, oy + 1, oz + zlast, "south")
    return {n: (start + 4 * j, oy + 5, oz) for j, n in enumerate(source)}, {
        n: (ox + 4 * j, oy + 1, oz + zlast) for j, n in enumerate(outputs) if n is not None
    }


def word_terms(bit, shared):
    t = []

    def add(out, **cond):
        t.append((cond, [out]))

    # d se usa en CMP y SHIFT. Para las ramas el segundo operando es B.
    add("d", B=1, breg=1)
    add("d", I=1, breg=0)
    if shared:
        add("sa", PC=1, relative=1)
        add("sa", A=1, relative=0)
        add("sb", B=1, r=1)
        add("sb", I=1, r=0)
    add("Y", sum=1, ysum=1)
    add("Y", shift=1, yshift=1)
    add("Y", A=1, d=0, yxor=1)
    add("Y", A=0, d=1, yxor=1)
    add("Y", A=1, yor=1)
    add("Y", d=1, yor=1)
    add("Y", A=1, d=1, yand=1)
    add("Y", I=1, lui=1)
    add("Y", pc4=1, link=1)
    if not shared:
        add("Y", target=1, au=1)
    if bit == 0:
        add("Y", slt=1)
    add("NPC", pc4=1, take=0, jr=0)
    add("NPC", **{("sum" if shared else "target"): 1, "take": 1})
    if bit:
        add("NPC", sum=1, jr=1)
    return t


def decode_terms(shared):
    t = []

    def add(out, op=None, f=None, **extra):
        cond = {
            **({f"op{i}": op >> i & 1 for i in range(4)} if op is not None else {}),
            **({f"f{i}": f >> i & 1 for i in range(3)} if f is not None else {}),
            **extra,
        }
        t.append((cond, [out]))

    for op in (0, 4):
        add("breg", op)
    for op in (0, 1):
        for f, out in (
            (0, "ysum"),
            (1, "yshift"),
            (5, "yshift"),
            (4, "yxor"),
            (6, "yor"),
            (7, "yand"),
        ):
            add(out, op, f)
        add("slt", op, 2, LT=1)
        add("slt", op, 3, LTU=1)
    for op in (2, 3):
        add("ysum", op)
    add("sub", 0, 0, alt=1)
    add("lui", 7)
    add("jr", 6)
    add("link", 5)
    add("link", 6)
    add("take", 5)
    for f, flag, v in (
        (0, "EQ", 1),
        (1, "EQ", 0),
        (4, "LT", 1),
        (5, "LT", 0),
        (6, "LTU", 1),
        (7, "LTU", 0),
    ):
        add("take", 4, f, **{flag: v})
    if shared:
        for op in (4, 5, 8):
            add("relative", op)
        add("ysum", 8)
        add("r", 0)
    else:
        add("au", 8)
    return t
