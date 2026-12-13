"""Lee todas las palabras en orden Gray, los cruces y los cambios de banco."""

import argparse
import csv
import hashlib
import json
import struct
from pathlib import Path

from generar import HERE, ROOT  # isort: split

from ADD.verificar import Bench


def expected(folder, path=None):
    meta = json.loads((folder / "pines.json").read_text())
    n = meta["bancos"]
    if path:
        raw = path.read_bytes()
        if len(raw) > n * 1024:
            raise ValueError("imagen demasiado grande")
        words = list(struct.unpack(f"<{n * 256}I", raw.ljust(n * 1024, b"\0")))
    else:
        words = []
        for name in ("rom256.csv", "rom256_b.csv")[:n]:
            with (ROOT / "pruebas" / name).open() as f:
                words.extend(int(row["Q_hex"], 16) for row in csv.DictReader(f))
        for index in range(512, n * 256):
            words.append((0x9E3779B1 * index + 0x317EC052) % 2**32)
    if (
        hashlib.sha256(struct.pack(f"<{len(words)}I", *words)).hexdigest()
        != meta["sha256"]
    ):
        raise ValueError("Usá la misma imagen binaria que en la generación")
    return words


def test(engine, mode, folder, path=None, edges=False):
    values = expected(folder, path)
    size = len(values)
    t = Bench(engine, folder, mode)
    period = 96 if size <= 512 else 260
    transitions = [0, size - 1, 0]
    for a in range(256, size, 256):
        transitions.extend((a - 1, a, a - 1, a + 255, 0))
    transitions.extend((1 << bit) for bit in range(size.bit_length() - 1))

    def read(a):
        for bus in (t.probes, t.pins):
            t.sample(bus["Q"], hex(4 * a), values[a])

    t.tick(period)
    for j, a in enumerate(transitions):
        t.drive("AW", a)
        for _ in range(period):
            t.tick(1)
            t.sample(t.probes["Q"], j, None)
        read(a)
    for i in range(0 if edges else size):
        a = i ^ (i >> 1)
        t.drive("AW", a)
        t.tick(period)
        read(a)
    tr = t.run()
    up = down = 0
    prev = values[0]
    for j, a in enumerate(transitions):
        for k, v in enumerate(tr[j], 1):
            if v & ~prev:
                up = max(up, k)
            if prev & ~v:
                down = max(down, k)
            prev = v
        assert prev == values[a]
    result = {
        "palabras": len(set(transitions)) if edges else size,
        "cruces": size // 256 - 1,
        "transiciones": len(transitions),
        "subida": up,
        "bajada": down,
    }
    (folder / f"{'bordes' if edges else 'tiempos'}_{mode}.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(folder, mode, result, flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("motor", type=Path)
    a.add_argument("modo", choices=("normal", "redpiler"))
    a.add_argument("carpeta", type=Path, nargs="?", default=HERE)
    a.add_argument("imagen", type=Path, nargs="?")
    a.add_argument("--bordes", action="store_true")
    opts = a.parse_args()
    test(opts.motor, opts.modo, opts.carpeta, opts.imagen, opts.bordes)
