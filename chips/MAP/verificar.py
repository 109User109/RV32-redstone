"""Pruebas independientes de rangos, permisos, alineación y selección de datos."""

import json
import random
import sys
from pathlib import Path

from generar import HERE, OUTPUTS  # isort: split

from ADD.verificar import Bench

SIG = (0x12345678, 0x87654321, 0x5AA53CC3, 0xE7)
MASK = 0xFFFFFFFF


def decode(rom, ram, ph, pc, tmp, op, f, data=SIG):
    a = pc if ph == 0 else tmp
    r = a < 1024 * rom
    d = 0x10000 <= a < 0x10000 + 256 * ram
    v = 0x20000 <= a < 0x20100
    k = a == 0x30000
    error = op == 2 and not (r or d or v or k and f == 2) or op == 3 and not (d or v)
    bad = op in (2, 3) and (f in (1, 5) and a & 1 or f == 2 and a & 3)
    return {
        "ADDR": a,
        "RWORD": data[1 if d else 2 if v else 3 if k else 0],
        "RAM_SEL": d,
        "VID_SEL": v,
        "FETCH_OK": r and not a & 3,
        "ALIGN_ERR": bool(bad),
        "MAP_ERR": error,
    }


def vectors(rom, ram):
    for a in (0, 0x10000, 0x20000, 0x30000, MASK):
        yield 2, 4, a, 2, 2, SIG
    for base, size in (
        (0, 1024 * rom),
        (0x10000, 256 * ram),
        (0x20000, 256),
        (0x30000, 1),
    ):
        for a in sorted(
            {
                (base + i) & MASK
                for i in (
                    -1,
                    0,
                    1,
                    2,
                    3,
                    4,
                    size - 4,
                    size - 2,
                    size - 1,
                    size,
                    size + 1,
                )
            }
        ):
            yield 0, a, 0x10004, 0, 0, SIG
            for op, fs in ((2, (0, 1, 2, 4, 5)), (3, (0, 1, 2))):
                for f in fs:
                    yield 2, 4, a, op, f, SIG
    for i in range(32):
        for ph in range(4):
            yield ph, 1 << i, 1 << (31 - i), 2, 2, SIG
        for j, a in enumerate((0, 0x10000, 0x20000, 0x30000)):
            if j != 3 or i < 8:
                data = [MASK, MASK, MASK, 255]
                data[j] = 1 << i
                yield 2, MASK, a, 2, 2, tuple(data)
    rng = random.Random(16032)
    for op in range(16):
        for f in range(8):
            yield (
                rng.randrange(4),
                rng.getrandbits(32),
                rng.choice(
                    (0x30000, 3, 0x10001, 0x20002, 0x40000, rng.getrandbits(32))
                ),
                op,
                f,
                tuple(rng.getrandbits(w) for w in (32, 32, 32, 8)),
            )


def drive(t, row):
    ph, pc, tmp, op, f, data = row
    for name, val in zip(
        ("PH", "PC", "TMP", "OP", "F3", "ROM_Q", "RAM_Q", "VID_Q", "KEYS"),
        (ph, pc, tmp, op, f, *data),
        strict=True,
    ):
        t.drive(name, val)


def test(engine, mode, folder):
    meta = json.loads((folder / "pines.json").read_text())
    sizes = meta["bancos_rom"], meta["bancos_ram"]
    t = Bench(engine, folder, mode)
    for i, row in enumerate(vectors(*sizes), 1):
        drive(t, row)
        t.tick(200)
        for n, v in decode(*sizes, *row).items():
            for bus in (t.probes, t.pins):
                t.sample(bus[n], (i, n, row), v)
    t.run()
    print(folder, mode, sizes, i, "correctos", flush=True)


def timing(engine, mode, folder):
    meta = json.loads((folder / "pines.json").read_text())
    sizes = meta["bancos_rom"], meta["bancos_ram"]
    t = Bench(engine, folder, mode)
    tests = []
    for i, a in enumerate((0, 0x10000, 0x20000, 0x30000)):
        data = [0] * 4
        data[i] = 255 if i == 3 else MASK
        old = (2, 0, a, 2, 2, (0,) * 4)
        new = (*old[:-1], tuple(data))
        tests.append((("ROM_Q", "RAM_Q", "VID_Q", "KEYS")[i], old, new))
        for b in (0, 0x10000, 0x20000, 0x30000, MASK):
            if a == b:
                continue
            tests.append(
                ("PH", (0, a, b, 2, 2, tuple(data)), (2, a, b, 2, 2, tuple(data)))
            )
            tests.append(
                ("TMP", (2, 0, a, 2, 2, tuple(data)), (2, 0, b, 2, 2, tuple(data)))
            )
    tests.append(("PC", (0, 0, 0, 2, 2, SIG), (0, MASK, 0, 2, 2, SIG)))
    tests.append(("OP", (2, 0, 0, 2, 2, SIG), (2, 0, 0, 3, 2, SIG)))
    tests.append(("F3", (2, 0, 0x30000, 2, 2, SIG), (2, 0, 0x30000, 2, 0, SIG)))
    jobs = []
    for name, start, end in tests:
        drive(t, start)
        t.tick(200)
        for a, b in ((start, end), (end, start)):
            src, dst = decode(*sizes, *a), decode(*sizes, *b)
            drive(t, b)
            watch = {}
            for n in OUTPUTS:
                if src[n] != dst[n]:
                    watch[n] = len(jobs)
                    jobs.append((name, n, src[n], dst[n]))
            for _ in range(180):
                t.tick(1)
                for n, key in watch.items():
                    t.sample(t.probes[n], key, None)
    traces = t.run()
    times = {}
    for i, (name, n, old, new) in enumerate(jobs):
        assert traces[i][-1] == new
        old, new = int(old), int(new)
        record = times.setdefault(name + " a " + n, {"subida": 0, "bajada": 0})
        for edge, mask in (("subida", new & ~old), ("bajada", old & ~new)):
            if mask:
                settled = max(
                    (k + 2 for k, v in enumerate(traces[i]) if (v ^ new) & mask),
                    default=1,
                )
                record[edge] = max(record[edge], settled)
    report = {
        "casos": sum(1 for _ in vectors(*sizes)),
        "transiciones": len(tests) * 2,
        "ticks": times,
    }
    (folder / f"tiempos_{mode}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(mode, len(tests) * 2, max(max(x.values()) for x in times.values()))


if __name__ == "__main__":
    args = (
        Path(sys.argv[1]),
        sys.argv[2],
        Path(sys.argv[3]) if len(sys.argv) > 3 else HERE,
    )
    test(*args)
    timing(*args)
