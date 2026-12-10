"""Banco DEC→IMM con una entrada física común de 32 bits."""

from DEC.generar import design as decoder
from REG.generar import LAMP, LEVER
from ROM256.sponge import OPP


def build(chip, pins):
    m = type(chip)()
    dec, dp, _ = decoder("lateral")
    ix, iz = 0, 10
    dx = max(x for x, _, _ in chip.blocks) + 9
    dz = iz + max(z for _, _, z in chip.blocks) + 8

    def imm_pos(pt):
        x, y, z = pt
        return x + ix, y, z + iz

    def dec_pos(pt):
        x, y, z = pt
        return dx + 72 - x, 4 + y, dz + 53 - z

    def turn(block):
        for direction, opp in OPP.items():
            if "facing=" + direction in block:
                return block.replace("facing=" + direction, "facing=" + opp)
        return block

    for pt, b in chip.blocks.items():
        m.put(*imm_pos(pt), b)
    for pt, b in dec.blocks.items():
        m.put(*dec_pos(pt), turn(b))
    controls = {"IR": [None] * 32, "I": []}
    probes = []
    # El bus horizontal está dos bloques por encima del vertical. Solo cada
    # palanca alimenta ambos niveles a través de su propio soporte.
    turns = sorted((dec_pos(pt)[0], i) for i, pt in enumerate(dp["IR"]) if pt[2] == 0)
    extra_rows = {i: dz + 56 + 2 * n for n, (_, i) in enumerate(turns)}
    for bit, (a, b) in enumerate(zip(pins["IR"], dp["IR"], strict=True)):
        x, h, z = imm_pos(a)
        tx, ty, tz = dec_pos(b)
        row = extra_rows.get(bit, tz)
        m.on(x, ty, row, LEVER)
        controls["IR"][bit] = [x, ty, row]
        for zz in range(row, z, -1):
            if (row - zz) % 14 == 1:
                m.rep(x, h, zz, "north")
            else:
                m.wire(x, h, zz)
        last = tx if bit in extra_rows else tx - 1
        for xx in range(x + 1, last + 1):
            if (xx - x) % 14 == 1 and (xx != tx or bit not in extra_rows):
                m.rep(xx, ty, row, "east")
            else:
                m.wire(xx, ty, row)
        if bit in extra_rows:
            for zz in range(row - 1, tz, -1):
                if (row - zz) % 14 == 1:
                    m.rep(tx, ty, zz, "north")
                else:
                    m.wire(tx, ty, zz)
    # Rutas anidadas por el norte. Las cuatro salidas de DEC llegan a los
    # cuatro pines OP de IMM con restauración y una subida de seis bloques.
    for i, (a, b) in enumerate(zip(dp["OP"], pins["OP"], strict=True)):
        x, h, z = dec_pos(a)
        tx, th, tz = imm_pos(b)
        row = 1 + 2 * i
        for zz in range(z - 1, row - 1, -1):
            if (z - zz) % 14 == 1 and zz != row:
                m.rep(x, h, zz, "north")
            else:
                m.wire(x, h, zz)
        for xx in range(x - 1, tx - 1, -1):
            height = h + max(0, min(th - h, 100 - xx))
            if xx != tx and (
                xx == x - 1 or xx in (92, 101) or xx % 12 == 0 and not 92 <= xx <= 101
            ):
                m.rep(xx, height, row, "west")
            elif 93 <= xx <= 100:
                m.put(xx, height - 1, row, "glass")
                m.put(xx, height, row, "wire")
            else:
                m.wire(xx, height, row)
        for zz in range(row + 1, tz):
            if zz == row + 1:
                m.rep(tx, th, zz, "south")
            else:
                m.wire(tx, th, zz)
    for pt in pins["I"]:
        x, y, z = imm_pos(pt)
        probes.append([x, y, z])
        m.rep(x, y, z + 1, "south")
        m.put(x, y, z + 2, LAMP)
        controls["I"].append([x, y, z + 2])
    return m, {
        "origen_IMM": [ix, 0, iz],
        "origen_DEC_rotado_180": [dx, 4, dz],
        "pines": controls,
        "sondas": probes,
    }
