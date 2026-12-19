"""Buscar cajas libres para nuevos bancos sin mover componentes de GRAFICA."""

import gzip
import json
import struct
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def volume():
    # Sponge v2 escrito por ROM256/sponge.py, aire=0 y un byte por índice.
    raw = gzip.decompress((HERE / "GRAFICA.schem").read_bytes())
    info = json.loads((HERE / "pines.json").read_text())
    x, y, z = info["caja"]
    pos = raw.index(b"\x07\x00\x09BlockData") + 12
    assert struct.unpack_from(">i", raw, pos)[0] == x * y * z
    blocks = np.frombuffer(raw, np.uint8, count=x * y * z, offset=pos + 4).reshape(
        y, z, x
    )
    assert np.count_nonzero(blocks) == info["ocupados"]
    # Cuatro bloques de margen desde cada borde, piso a Y=8. Sumas de prefijos
    # en los tres ejes para contar ocupación en cualquier caja con ocho accesos.
    prefix = np.zeros((377, 505, 505), dtype=np.int32)
    prefix[1 : y + 1, 1 : z + 1, 1 : x + 1] = blocks != 0
    for axis in (2, 1, 0):
        np.cumsum(prefix, axis=axis, out=prefix, dtype=np.int32)
    return prefix


def locate(prefix, box):
    # Borde de un bloque libre alrededor de toda la pieza.
    x, y, z = [v + 2 for v in box]
    best = None
    for h in range(prefix.shape[0] - y):
        plane = prefix[h + y] - prefix[h]
        rows = plane[z:] - plane[:-z]
        counts = rows[:, x:] - rows[:, :-x]
        row, col = np.unravel_index(counts.argmin(), counts.shape)
        score = int(counts[row, col])
        candidate = (score, (int(col) + 1, h + 1, int(row) + 1))
        if best is None or score < best[0]:
            best = candidate
        if score == 0:
            break
    return best


if __name__ == "__main__":
    prefix = volume()
    for name in ("RAM64", "ROM", "ROM/juegos", "RAM"):
        x, y, z = json.loads((HERE.parent / name / "pines.json").read_text())["caja"]
        for box in ((x, y, z), (z, y, x)):
            count, origin = locate(prefix, box)
            print(name, box, "origen", origin, "ocupados en la caja y borde", count)
    # Bloque de cinco bancos por piso con los conectores orientados al norte.
    # Se agregan a RAM64 de la CPU. No incluye la lógica de selección.
    x, y, z = json.loads((HERE.parent / "RAM64/pines.json").read_text())["caja"]
    group = (z + 8, 2 * 70 + y, 4 * 100 + x)
    print("15 bancos RAM64 con pasillos", group, locate(prefix, group))
