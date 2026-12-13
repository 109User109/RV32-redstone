"""Lee las 32 lámparas visibles al cambiar CRUCE, con PC físico y ROM conectada."""

import argparse
from pathlib import Path

from verificar import HERE, Bench, expected


def run(engine, mode, folder, plot=None, image=None):
    t = Bench(engine, folder, mode, "laboratorio")
    words = expected(folder, image)
    count = len(words) // 256
    if plot:
        t.command = [engine, plot]
    t.tick(700)
    for i in [*range(count), 0]:
        t.drive("CRUCE", i)
        t.tick(400)
        a = i * 256 if i & 1 else (i + 1) * 256 - 1
        q = words[a]
        for key, target in [
            ("ADDR", 4 * a),
            ("ROM_AW", a),
            ("ROM", q),
            ("RWORD", q),
            ("LD", q),
            ("FETCH_OK", 1),
            ("PH", 0),
        ]:
            t.sample(t.probes[key], (i, key), target)
        t.sample(t.pins["LD"], ("panel", i), q)
    t.run()
    print(folder, mode, plot, "panel correcto", count, "bancos")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor", type=Path)
    parser.add_argument("modo", choices=["normal", "redpiler"])
    parser.add_argument("carpeta", type=Path, nargs="?", default=HERE)
    parser.add_argument("--parcela", type=Path)
    parser.add_argument("--imagen", type=Path)
    args = parser.parse_args()
    run(args.motor, args.modo, args.carpeta, args.parcela, args.imagen)
