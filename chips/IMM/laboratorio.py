"""Panel jugable del conjunto DEC e IMM con dos bits del inmediato a mano."""

import gzip
import json
import struct
from copy import deepcopy

from REG.generar import LEVER, wall
from ROM256.sponge import nbt_string, tag

ORIGIN = (532, 8, 20)


def label_entities(path, signs):
    """Completa la lista vacía de entidades del escritor Sponge v2 del proyecto."""

    def integer(n):
        return struct.pack(">i", n)

    entities = []
    for xyz, lines in signs:
        msgs = b"".join(
            nbt_string(json.dumps({"text": s}, ensure_ascii=False)) for s in lines
        )
        side = tag(9, "messages", b"\x08" + integer(4) + msgs) + b"\0"
        entities.append(
            tag(8, "Id", nbt_string("minecraft:sign"))
            + tag(11, "Pos", integer(3) + b"".join(map(integer, xyz)))
            + tag(10, "front_text", side)
            + tag(10, "back_text", side)
            + b"\0"
        )
    tail = tag(9, "Entities", b"\x0a" + integer(0)) + b"\0"
    previous = tag(9, "BlockEntities", b"\x0a" + integer(0)) + tail
    raw = gzip.decompress(path.read_bytes())
    assert raw.endswith(previous)
    block_entities = tag(
        9, "BlockEntities", b"\x0a" + integer(len(signs)) + b"".join(entities)
    )
    path.write_bytes(
        gzip.compress(raw[: -len(previous)] + block_entities + tail, mtime=0)
    )


def build(m, fixture, folder):
    m = deepcopy(m)
    meta = deepcopy(fixture)
    panel = meta["sondas"][0][2] + 5
    signs = []
    for bit, shade in ((30, "yellow_concrete"), (31, "red_concrete")):
        x, y, row = meta["pines"]["IR"][bit]
        # El mando frontal alimenta el camino corto a IMM y el retorno a DEC.
        # Las dos inversiones en cada subida conservan la polaridad.
        for z in range(panel - 1, row + 1):
            del m.blocks[x, 7, z]
        for pos in ((x, 8, row), (x, 9, row), (x + 1, 9, row), (x + 2, 9, row)):
            del m.blocks[pos]
        m.put(x, 2, panel + 2, shade)
        m.put(x, 3, panel + 2, LEVER)
        meta["pines"]["IR"][bit] = [x, 3, panel + 2]
        m.rep(x, 3, panel + 1, "north")
        m.put(x, 3, panel, "magenta_concrete")
        del m.blocks[x, 6, panel]
        for h in (4, 6):
            m.put(x, h, panel, "redstone_torch[lit=true]")
        for h in (5, 7):
            m.put(x, h, panel, "magenta_concrete")
        m.rep(x, 7, panel - 1, "north")
        for z in range(panel + 1, row):
            if z == panel + 1 or z == row - 1 or (z - panel) % 14 == 1:
                m.rep(x, 7, z, "south")
            else:
                m.wire(x, 7, z)
        m.put(x, 7, row, "magenta_concrete")
        m.put(x, 8, row, "redstone_torch[lit=true]")
        m.put(x, 9, row, "magenta_concrete")
        wall(m, x + 1, 9, row, "east")
        m.rep(x + 2, 9, row, "east")
    for x in range(2, 101):
        for z in range(panel + 1, panel + 6):
            m.put(x, 1, z, "magenta_concrete")
    for i, (x, y, z) in enumerate(meta["pines"]["I"]):
        m.put(x, y + 1, z, "oak_sign[rotation=0,waterlogged=false]")
        signs.append(([x, y + 1, z], [f"I[{i}]", "", "", ""]))
    for x, lines in (
        (68, ["IMM + DEC", "ADDI x1,x0", "Amarilla IR30", "Suma 1024"]),
        (80, ["Roja IR31", "Signo", "Resta 2048", "Ambas: -1"]),
    ):
        m.put(x, 2, panel + 3, "magenta_concrete")
        m.put(x, 3, panel + 3, "oak_sign[rotation=0,waterlogged=false]")
        signs.append(([x, 3, panel + 3], lines))
    path = folder / "laboratorio.schem"
    meta.update(caja=m.save(path), ocupados=len(m.blocks), origen_mundial=ORIGIN)
    label_entities(path, signs)
    return meta
