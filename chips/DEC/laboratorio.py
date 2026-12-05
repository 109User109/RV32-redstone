"""Panel jugable del DEC con selección de ECALL, EBREAK y palabra reservada."""

import argparse
import gzip
import json
import struct
from pathlib import Path

from generar import HERE, LEVER, COLOR, bench, design
from ROM256.sponge import tag, nbt_string

ORIGIN = (15, 8, 278)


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


def generate(folder):
    m, ports, probes = bench(*design("lateral"), elevation=2)
    signs = []

    def sign(x, y, z, lines):
        m.put(x, y - 1, z, COLOR)
        m.put(x, y, z, "oak_sign[rotation=0,waterlogged=false]")
        signs.append(([x, y, z], lines))

    for bit, sx, sz, outer, shade in (
        (20, 6, 65, 81, "yellow_concrete"),
        (25, 10, 62, 78, "red_concrete"),
    ):
        end, y, target = ports["IR"][bit]
        del m.blocks[end, y, target]
        ports["IR"][bit] = [sx, 3, sz]
        m.put(sx, 2, sz, shade)
        m.put(sx, 3, sz, LEVER)
        for x in range(sx + 1, outer + 1):
            h = 3 + min(4, max(0, x - 16))
            if x in (sx + 1, 14, 26, 38, 50, 62, 74):
                m.rep(x, h, sz, "east")
            else:
                m.stair(x, h, sz)
        for z in range(sz - 1, target - 1, -1):
            if (sz - z) % 12 == 3 and z > target:
                m.rep(outer, y, z, "north")
            else:
                m.wire(outer, y, z)
        for x in range(outer - 1, end - 1, -1):
            if x == 75:
                m.rep(x, y, target, "west")
            else:
                m.wire(x, y, target)
    for x in range(16):
        for z in range(58, 68):
            m.put(x, 1, z, COLOR)
    for i, label in enumerate(
        ("OP 1", "OP 2", "OP 4", "OP 8", "BAD", "ECALL", "EBREAK")
    ):
        sign(2 * i, 2, 57, [label, "", "", ""])
    sign(3, 3, 64, ["DEC · RV32I", "Amarilla IR20", "0 ECALL", "1 EBREAK"])
    sign(13, 3, 61, ["Roja IR25", "0 normal", "1 ilegal", "Ver BAD"])
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "laboratorio.schem"
    box = m.save(path)
    label_entities(path, signs)
    return {
        "origen_mundial": ORIGIN,
        "caja": box,
        "ocupados": len(m.blocks),
        "pines": ports,
        "sondas": probes,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--destino", type=Path, default=HERE)
    folder = ap.parse_args().destino
    (folder / "laboratorio.json").write_text(
        json.dumps(generate(folder), indent=2) + "\n"
    )
