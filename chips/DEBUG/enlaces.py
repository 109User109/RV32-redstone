"""Ensayo temporal de continuidad con el reloj parado y los tres buses desacoplados."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from generar import generate  # isort: split

from ADD.verificar import Bench


def contents(i):
    return (1 << (i % 32)) ^ ((i >> 5) << 24)


def check(engine, folder, mode):
    t = Bench(engine, folder, mode, "laboratorio")
    t.tick(1000)
    patterns = (
        [0, 0xFFFFFFFF, 0x55555555, 0xAAAAAAAA]
        + [1 << i for i in range(32)]
        + [1 << i for i in range(32)]
        + [0x02A00093, 0x00100073]
    )
    expected = {}
    for i, v in enumerate(patterns):
        pc = (i % 32) << 2
        if i < 32:
            pc = 1 << i
        tmp = patterns[-1 - i]
        for k, w in {"PC_Q": pc, "TMP": tmp, "IR": v}.items():
            t.drive(k, w)
        t.tick(400)
        exp = {
            "PC": pc,
            "AW": (pc >> 2) & 255,
            "ROM": contents((pc >> 2) & 255),
            "IR_IN": contents((pc >> 2) & 255),
            "WD": tmp,
            "DEC_IR": v,
            "IMM_IR": v,
            "entrada_RD": v >> 7 & 31,
            "entrada_RS1": v >> 15 & 31,
            "entrada_RS2": v >> 20 & 31,
            "entrada_F3": v >> 12 & 7,
            "entrada_ALT": v >> 30 & 1,
        }
        expected[i] = exp
        for k in (*exp, "OP", "entrada_OP", "entrada_OP_IMM"):
            t.sample(t.probes[k], k, None)
    got = t.run()
    errors = []
    for i, values in expected.items():
        for k, v in dict(
            **values, entrada_OP=got["OP"][i], entrada_OP_IMM=got["OP"][i]
        ).items():
            if got[k][i] != v:
                errors.append((hex(patterns[i]), k, hex(v), hex(got[k][i])))
    assert not errors, (len(errors), errors[:24])
    print(mode, len(patterns), "vectores de continuidad OK")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        image = folder / "bits.bin"
        image.write_bytes(
            b"".join(contents(i).to_bytes(4, "little") for i in range(256))
        )
        generate(folder, links=True, program=image)
        for mode in sys.argv[2:]:
            check(Path(sys.argv[1]), folder, mode)
