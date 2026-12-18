"""Prueba del retorno de RF, dependencias, saltos y parada con una segunda ROM."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from generar import generate  # isort: split

from ADD.verificar import Bench

CODE = [
    0x02A00093,  # ADDI x1, x0, 42
    0xFFF08113,  # ADDI x2, x1, -1
    0x402081B3,  # SUB x3, x1, x2
    0x00519213,  # SLLI x4, x3, 5
    0x003202B3,  # ADD x5, x4, x3
    0x00528463,  # BEQ x5, x5, +8
    0,
    0x0080036F,  # JAL x6, +8
    0,
    0x00100073,  # EBREAK
]


def check(engine, folder, mode):
    t = Bench(engine, folder, mode, "laboratorio")
    t.tick(1200)
    t.drive("RUN", 1)
    q = t.probes
    for reg in range(2, 7):
        q[f"x{reg}"] = [(x, y, z + 4 * (reg - 1)) for x, y, z in q["x1"]]
    for i in range(23):
        t.tick(768)
        for k in (
            "PH",
            "PC",
            "TMP",
            "IR",
            "NEXT",
            "CAUSE",
            "HALT",
            "RETIRE",
            "x1",
            "x2",
            "x3",
            "x4",
            "x5",
            "x6",
        ):
            t.sample(q[k], k, None)
    got = t.run()
    print(
        mode,
        {k: [hex(v) for v in got[k][2::3]] for k in ["PC", "TMP", "IR", "CAUSE"]},
        flush=True,
    )
    for j, (addr, reg, value) in enumerate(
        [
            (4, 1, 42),
            (8, 2, 41),
            (12, 3, 1),
            (16, 4, 32),
            (20, 5, 33),
            (28, 0, 0),
            (36, 6, 32),
        ]
    ):
        cycle = j * 3
        assert got["PC"][cycle + 2] == addr, (j, got["PC"])
        assert got["PH"][cycle : cycle + 3] == [1, 2, 0]
        assert got["RETIRE"][cycle : cycle + 3] == [0, 1, 0]
        if reg:
            assert all(v == value for v in got[f"x{reg}"][cycle + 2 :]), (
                j,
                got[f"x{reg}"],
            )
    assert got["PC"][-1] == 36 and got["HALT"][-1] == 1 and got["CAUSE"][-1] == 3
    print(mode, "7 retiros y EBREAK OK")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        image = folder / "programa.bin"
        image.write_bytes(b"".join(word.to_bytes(4, "little") for word in CODE))
        generate(folder, program=image)
        for mode in sys.argv[2:]:
            check(Path(sys.argv[1]), folder, mode)
