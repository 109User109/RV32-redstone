"""Cartucho little-endian para el bus MAP. Los 32 retornos mantienen la cota de ROM256."""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.append(str(HERE.parent / "ROM256"))
from REG.generar import LAMP, LEVER, wall
from ROM256.generar import bank
from ROM256.sponge import Mundo


def image(count, path):
    size = 1024 * count
    if path:
        raw = path.read_bytes()
        if len(raw) > size:
            raise ValueError(f"{len(raw)} bytes exceden los {size} instalados")
        return raw.ljust(size, b"\0")
    # Las dos primeras firmas provienen de los vectores del proyecto.
    blob = b"".join(
        (ROOT / "pruebas" / name).read_bytes()
        for name in ("rom256.bin", "rom256_b.bin")[:count]
    )
    # Distinguir también los otros 14 bancos y todas sus palabras.
    return blob + b"".join(
        struct.pack("<I", (i * 0x9E3779B1 + 0x317EC052) & 0xFFFFFFFF)
        for i in range(512, 256 * count)
    )


def cartridge(raw, lanes):
    n = len(raw) // 1024
    bits = n.bit_length() - 1
    shift = 4 * bits
    aw = [shift + 1 + 4 * i for i in range(8)] + [
        shift - 3 - 4 * i for i in range(bits)
    ]
    q = [shift + 35 + 2 * i for i in range(32)]
    levels = n * 256 // lanes
    if levels < 8 or levels > 64:
        raise ValueError("Se requieren de 8 a 64 pisos")
    values = struct.unpack(f"<{n * 256}I", raw)
    core = bank(values, lanes, aw, q)
    base = len(core.blocks)
    pad = 3 if levels > 8 else 0
    m = Mundo()
    for (x, y, z), b in core.blocks.items():
        if b == "stone":
            b = (
                "lime_concrete"
                if z < shift + 33
                else ("purple_concrete" if (y // 4) % 2 == 0 else "blue_concrete")
            )
        m.put(x + pad, y, z, b)
    del core
    if pad:
        for z in aw:
            m.rep(0, 5, z, "east")
            m.wire(1, 5, z)
            m.rep(2, 5, z, "east")
        # Una pareja de antorchas por cuatro bloques de bajada.
        for z in q:
            m.wire(2, 4 * levels, z)
            for y in range(4 * levels, 32, -4):
                wall(m, 1, y - 1, z, "west")
                m.wire(1, y - 2, z)
                wall(m, 2, y - 3, z, "east")
                m.wire(2, y - 4, z)
            m.rep(1, 32, z, "west")
            m.rep(0, 32, z, "west")
    pins = {"AW": [(0, 5, z) for z in aw], "Q": [(0, 32, z) for z in q]}
    return m, pins, base


def generate(folder, n, lanes, path=None):
    raw = image(n, path)
    m, p, base = cartridge(raw, lanes)
    folder.mkdir(parents=True, exist_ok=True)
    size = m.save(folder / "ROM.schem")
    meta = {
        "revision": 1,
        "ancho": 32,
        "origen": [0, 0, 0],
        "caja": size,
        "ocupados": len(m.blocks),
        "paso_con_aire": [i + 1 for i in size],
        "bancos": n,
        "palabras_por_piso": lanes,
        "pisos": n * 256 // lanes,
        "adaptadores": len(m.blocks) - base,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "imagen_de_prueba": path is None,
        "pines": p,
        "caras": {"AW": "west", "Q": "west"},
        "sentidos": {"AW": "entrada", "Q": "salida"},
    }
    test = Mundo()
    for (x, y, z), b in m.blocks.items():
        test.put(x + 2, y, z, b)
    del m
    switches = []
    lamps = []
    probes = []
    for _, y, z in p["AW"]:
        test.on(1, y, z, LEVER)
        switches.append((1, y, z))
    for _, y, z in p["Q"]:
        test.rep(1, y, z, "west")
        test.put(0, y, z, LAMP)
        lamps.append((0, y, z))
        probes.append((2, y, z))
    meta["ensayo"] = {
        "caja": test.save(folder / "ensayo.schem"),
        "ocupados": len(test.blocks),
        "pines": {"AW": switches, "Q": lamps},
        "sondas": {"Q": probes},
    }
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(folder, size, meta["ocupados"], meta["adaptadores"], flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--bancos", type=int, choices=[1, 2, 4, 8, 16], default=2)
    a.add_argument("--filas", type=int, choices=[32, 64, 128])
    a.add_argument("--imagen", type=Path)
    a.add_argument("--destino", type=Path, default=HERE)
    args = a.parse_args()
    generate(
        args.destino, args.bancos, args.filas or min(128, 32 * args.bancos), args.imagen
    )
