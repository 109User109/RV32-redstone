"""Montaje jugable de SHIFT con dos mandos de modo frente a las 32 lámparas."""

import argparse
import gzip
import json
import struct
from pathlib import Path

from generar import COLOR, HERE, LAMP, LEVER, Circuit, inputs, layout
from sponge import nbt_string, tag

ORIGIN = (12, 8, 395)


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
    folder.mkdir(parents=True, exist_ok=True)
    chip, pins, _, direction = layout([4, 3, 2, 1, 0], 1)
    m = Circuit()
    ports, probes = inputs(m, chip, pins, 11)
    ports["Y"] = []
    signs = []

    def sign(x, y, z, lines):
        m.put(x, y - 1, z, COLOR)
        m.put(x, y, z, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(([x, y, z], lines))

    for i, (x, h, k) in enumerate(probes):
        m.rep(x, h, k + direction, "north")
        m.put(x, h, k + 2 * direction, LAMP)
        ports["Y"].append([x, h, k + 2 * direction])
        if i % 4 == 0 or i == 31:
            sign(x, h - 1, k - 2, [f"Y[{i}]", "", "", ""])
    for name, ox, delta, shade in (
        ("RIGHT", 66, -1, "blue_concrete"),
        ("ARITH", 70, 1, "red_concrete"),
    ):
        ((end, h, k),) = ports[name]
        del m.blocks[end, h, k]
        # El soporte de la antigua palanca pasa a sostener el extremo del cable.
        m.put(ox, 19, 4, shade)
        m.put(ox, 20, 4, LEVER)
        ports[name] = [[ox, 20, 4]]
        facing = "west" if delta < 0 else "east"
        y = 20
        for step in range(1, abs(end - ox) + 1):
            x = ox + delta * step
            if step % 12 not in (0, 1, 2):
                y = max(h, y - 1)
            if step % 12 == 1 and x != end:
                m.rep(x, y, 4, facing)
            else:
                m.wire(x, y, 4)
        for z in range(5, k + 1):
            if (z - 5) % 12 == 0 and z != k:
                m.rep(end, h, z, "south")
            else:
                m.wire(end, h, z)
    # Las palancas quedan a mano desde el mismo punto y las lámparas delante.
    for x in range(probes[0][0] - 1, probes[-1][0] + 2):
        for z in (5, 6, 7):
            m.put(x, 19, z, COLOR)
    sign(64, 21, 6, ["SHIFT · 32 bits", "AZUL: RIGHT", "0 izquierda", "1 derecha"])
    sign(72, 21, 6, ["ROJO: ARITH", "0 con ceros", "1 con signo", "(a la derecha)"])
    for i, (x, h, k) in enumerate(ports["A"]):
        for dx in (-1, 0, 1):
            m.put(x + dx, h - 1, k - 2, COLOR)
        if i % 4 == 0 or i == 31:
            sign(x, h + 1, k - 3, [f"A[{i}]", "", "", ""])
    for i, (x, h, k) in enumerate(ports["N"]):
        sign(x, h + 1, k + 2, [f"N[{i}]", "Distancia", str(1 << i), ""])
    path = folder / "laboratorio.schem"
    box = m.save(path)
    label_entities(path, signs)
    info = {
        "origen_mundial": ORIGIN,
        "caja": box,
        "ocupados": len(m.blocks),
        "pines": ports,
        "sondas": probes,
    }
    (folder / "laboratorio.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--destino", type=Path, default=HERE)
    generate(ap.parse_args().destino)
