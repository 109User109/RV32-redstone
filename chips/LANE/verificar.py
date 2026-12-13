"""Carga los esquemas en MCHPRS y contrasta pines y lámparas con pack y unpack."""

import json
import random
import sys
from pathlib import Path

from generar import HERE, OUTPUTS

# isort: split
from ADD.verificar import Bench

MASK = 0xFFFFFFFF
WORD = 0x80FEFE81


def oracle():
    sys.path.insert(0, str(HERE.parents[1] / "referencia"))
    from chips import pack, unpack
    from red import Red

    g = Red()
    off = g.input("OFF", 2)
    f3 = g.input("F3", 3)
    f = [g.isval(f3, i) for i in range(8)]
    sd = g.input("SD", 32)
    word = g.input("RWORD", 32)
    wd, be = pack(g, sd, off, f)
    ld = unpack(g, word, off, f)

    def compute(off, f3, sd, word):
        state = g.evaluate({}, OFF=off, F3=f3, SD=sd, RWORD=word)
        return {
            key: sum(state[bit] << i for i, bit in enumerate(bus))
            for key, bus in zip(OUTPUTS, (wd, be, ld), strict=True)
        }

    return compute


def vectors():
    for i in range(4):
        for f in range(8):
            for s, r in [
                (0x12345678, WORD),
                (0, 0),
                (MASK, MASK),
                (0x55AA55AA, 0x807F01FF),
            ]:
                yield i, f, s, r
    for bit in range(32):
        for f in (0, 1, 2, 4, 5):
            yield bit // 8, f, 1 << bit, 1 << bit
    gen = random.Random(1532)
    for _ in range(192):
        yield (
            gen.randrange(4),
            gen.randrange(8),
            gen.getrandbits(32),
            gen.getrandbits(32),
        )


def measure(engine, mode, folder):
    compute = oracle()
    assert compute(3, 0, 0, WORD)["LD"] == 0xFFFFFF80
    assert compute(3, 4, 0, WORD)["LD"] == 0x80
    t = Bench(engine, folder, mode)

    def set_case(row):
        for n, v in zip(("OFF", "F3", "SD", "RWORD"), row, strict=True):
            t.drive(n, v)

    for i, row in enumerate(vectors(), 1):
        set_case(row)
        t.tick(180)
        for name, v in compute(*row).items():
            for bus in (t.probes, t.pins):
                t.sample(bus[name], (i, name, row), v)
    timed = []
    for f in (0, 1, 2, 4, 5):
        for off in range(4):
            for name, port, value in [("RWORD", "LD", MASK), ("SD", "WD", MASK)]:
                start = [off, f, 0, 0]
                end = start.copy()
                end[2 if name == "SD" else 3] = value
                timed.append((name, port, start, end))
    for off in range(4):
        timed.extend(
            [
                ("OFF", "LD", [off, 0, 0, 0x00800080], [off ^ 1, 0, 0, 0x00800080]),
                ("F3", "LD", [off, 0, 0, WORD], [off, 4, 0, WORD]),
                ("F3", "BE", [off, 2, 0, 0], [off, 5, 0, 0]),
                ("F3", "WD", [off, 2, 255, 0], [off, 0, 255, 0]),
            ]
        )
    segments = []
    for name, port, a, b in timed:
        set_case(a)
        t.tick(180)
        for old, new in [(a, b), (b, a)]:
            prev = compute(*old)[port]
            last = compute(*new)[port]
            key = len(segments)
            segments.append((name, port, prev, last))
            t.sample(t.probes[port], ("inicial", key), prev)
            set_case(new)
            for _ in range(150):
                t.tick(1)
                t.sample(t.probes[port], key, None)
            t.sample(t.probes[port], ("final", key), last)
    traces = t.run()
    times = {}
    for idx, (name, port, prev, last) in enumerate(segments):
        path = name + " a " + port
        obs = times.setdefault(path, {"subida": 0, "bajada": 0})
        for direction, mask in [("subida", last & ~prev), ("bajada", prev & ~last)]:
            if mask:
                tick = max(
                    (j + 2 for j, v in enumerate(traces[idx]) if (v ^ last) & mask),
                    default=1,
                )
                obs[direction] = max(obs[direction], tick)
        assert traces[idx][-1] == last
    report = {"casos": i, "transiciones": len(segments), "ticks": times}
    (folder / f"tiempos_{mode}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(mode, report, flush=True)


if __name__ == "__main__":
    measure(
        Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else HERE
    )
