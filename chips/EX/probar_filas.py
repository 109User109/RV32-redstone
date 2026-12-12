"""Aísla los carriles de EX del trazado automático y prueba sus tres buses de salida."""

import json
import random
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from generar import LAMP, LEVER, Pieces, bars  # isort: split

from ADD.verificar import Bench


def fixture(folder):
    w = Pieces().part("filas")
    bars(w, 72, 16)
    m = w.m
    ports = {}
    for (name, bit), points in w.sinks.items():
        for x, y, z in points:
            m.wire(x, y, z)
            m.on(x - 1, y, z, LEVER)
            # Si un control tiene varias tomas, todas reciben el mismo nivel.
            ports.setdefault(name, []).append((x - 1, y, z))
    for (name, bit), point in w.src.items():
        m.put(*point, LAMP)
        assert len(ports.setdefault(name, [])) == bit
        ports[name].append(point)
    m.save(folder / "ensayo.schem")
    meta = {"ancho": 32, "ensayo": {"pines": ports, "sondas": []}}
    (folder / "pines.json").write_text(json.dumps(meta))
    return set(ports) - {"A", "B", "I", "PC", "shift", "Y", "NPC", "d"}


def check(engine, folder, mode, controls):
    t = Bench(engine, folder, mode)
    rng = random.Random(11)
    for bit in range(32):
        a, b, immediate, shift = (rng.getrandbits(32) for _ in range(4))
        # Propagar el acarreo de PC+4 hasta cada bit, incluido el desborde.
        pc = ((1 << (bit + 1)) - 4) & 0xFFFFFFFF
        for port, value in zip(
            ("A", "B", "I", "PC", "shift"), (a, b, immediate, pc, shift), strict=True
        ):
            t.drive(port, value)
        for flags, y, npc in [
            ("", 0, pc + 4),
            ("link", pc + 4, pc + 4),
            ("lui", immediate, pc + 4),
            ("yshift", shift, pc + 4),
            ("ysum r", a + b, pc + 4),
            ("ysum sub r", a - b, pc + 4),
            ("ysum", a + immediate, pc + 4),
            ("take relative", 0, pc + immediate),
            ("jr", 0, (a + immediate) & ~1),
            ("slt", 1, pc + 4),
            ("yxor breg", a ^ b, pc + 4),
            ("yor breg", a | b, pc + 4),
            ("yand breg", a & b, pc + 4),
            ("yxor", a ^ immediate, pc + 4),
            ("yor", a | immediate, pc + 4),
            ("yand", a & immediate, pc + 4),
        ]:
            active = set(flags.split())
            assert active <= controls
            for name in sorted(controls):
                t.drive(name, -int(name in active))
            t.tick(500)
            for name, value in (
                ("Y", y),
                ("NPC", npc),
                ("d", b if "breg" in active else immediate),
            ):
                t.sample(t.pins[name], (bit, flags, name), value & 0xFFFFFFFF)
    t.run()
    print(mode, len(t.samples) // 3, "patrones de Y, NPC y d correctos", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        controls = fixture(folder)
        check(Path(sys.argv[1]), folder, sys.argv[2], controls)
