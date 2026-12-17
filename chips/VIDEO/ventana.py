"""Reproduce en los pines el período de CLOCK con cambios alrededor de cada flanco."""

import argparse
import random

from verificar import ALL, HERE, Bench


def test(t, margin):
    rng = random.Random(32020)
    words = [0] * 64
    t.tick(400)
    for i in range(96):
        addr = (i * 31) % 64
        wd = rng.getrandbits(32)
        we = int(i < 64 or i % 3 != 0)
        be = 15 if i < 64 else 1 << (i % 4)
        t.drive("WD", wd)
        t.drive("AW", addr)
        t.drive("WE", we)
        t.drive("BE", be)
        t.tick(margin)
        t.drive("CLK", 1)
        t.tick(margin)
        # Mientras el reloj sigue alto, cambiar simultáneamente todas las entradas.
        t.drive("WD", ALL ^ wd)
        t.drive("AW", 63 ^ addr)
        t.drive("WE", 1 - we)
        t.drive("BE", 15 ^ be)
        mask = sum(255 << (8 * j) for j in range(4) if we and be >> j & 1)
        words[addr] = (words[addr] & ~mask) | (wd & mask)
        t.tick(384 - margin)
        t.sample(
            t.probes["PIX"],
            ("flanco", i, addr),
            sum(w << (32 * j) for j, w in enumerate(words)),
        )
        t.sample(t.probes["Q"], ("otra dirección", i), words[63 ^ addr])
        t.drive("CLK", 0)
        t.tick(384 - margin)
        t.sample(
            t.probes["PIX"],
            ("bajada", i, addr),
            sum(w << (32 * j) for j, w in enumerate(words)),
        )
    t.run()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor")
    p.add_argument("modo", choices=["normal", "redpiler"])
    p.add_argument("--margen", type=int, default=24)
    a = p.parse_args()
    test(Bench(a.motor, HERE, a.modo), a.margen)
    print(a.modo, a.margen, "ticks antes y después, 96 flancos correctos")
