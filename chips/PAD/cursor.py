"""Reproduce en cursor.bin las lecturas capturadas en el montaje de PAD y MAP."""

import argparse
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "referencia"))

from placa import build
from red import number

from verificar import BASE, HERE, Bench


def replay(motor, mode):
    samples = [0, 0x11, 0xC0, 1, 1, 2, 128, 0xFE, 0xFF] + [1] * 28
    t = Bench(motor, HERE, mode, "integracion")
    for name, value in {"PH": 2, "OP": 2, "TMP": BASE, "F3": 2}.items():
        t.drive(name, value)
    t.tick(256)
    for i, value in enumerate(samples):
        t.drive("BOTONES", value)
        t.tick(64)
        t.sample(t.probes["MAP_ERR"], i, 0)
        t.sample(t.probes["RWORD"], "teclas", None)
    captures = t.run()["teclas"]
    assert captures == samples
    cpu = build((ROOT / "software/cursor.bin").read_bytes())
    pixel = cpu.groups["placa/video/banco000/w0"]
    state = {}
    pos = 0
    loads = []
    stores = []
    for tick in range(64 + 21 * len(samples)):
        value = captures[len(loads)] if len(loads) < len(captures) else 0
        state, out = cpu.step(state, RESET=tick == 0, TECLAS=value)
        assert not out["CAUSA"]
        if not out["RETIRA"]:
            continue
        if out["PC"] == 24:
            assert number(state, cpu.groups["placa/registros/x5"]) == value
            loads.append(tick)
            pos = (pos + (value & 1)) % 32
        if out["PC"] == 20:
            assert number(state, pixel) == 1 << pos
            stores.append(pos)
            if len(loads) == len(samples):
                break
    assert len(stores) == len(samples) + 1 and stores[-1] == 0
    assert all(b - a == 21 for a, b in itertools.pairwise(loads))
    print(mode, len(loads), "lecturas cada 21 microciclos, posiciones", stores)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motor")
    p.add_argument("modo", choices=["normal", "redpiler"])
    a = p.parse_args()
    replay(a.motor, a.modo)
