"""Programas RV32I del perfil inicio. Inmediatos de 12 bits."""

from pathlib import Path

END = 0x00100073
BASE = 0x000100B7  # LUI x1,0x10


def add(rd, rs, imm):
    return ((imm & 4095) << 20) | (rs << 15) | (rd << 7) | 0x13


def store(rs, disp=0, f=2, base=1):
    return (
        ((disp & 4064) << 20)
        | (rs << 20)
        | (base << 15)
        | (f << 12)
        | ((disp & 31) << 7)
        | 0x23
    )


def load(rd, disp=0, f=2, base=1):
    return ((disp & 4095) << 20) | (base << 15) | (f << 12) | (rd << 7) | 3


def write(path, code):
    Path(path).write_bytes(b"".join(i.to_bytes(4, "little") for i in code))


DEMO = [BASE, add(2, 0, 42), store(2), load(3), add(4, 3, 1), END]
if __name__ == "__main__":
    write(Path(__file__).with_name("memoria.bin"), DEMO)

# Dos firmas complementarias obligan a transportar los 32 bits de SD y LD.
PARTIAL = [
    BASE,
    add(2, 0, -1),
    store(2, 252),
    load(3, 252),
    add(2, 0, -128),
    store(2, 253, 0),
    load(3, 252),
    load(4, 253, 0),
    load(5, 253, 4),
    add(2, 0, -291),
    store(2, 254, 1),
    load(3, 252),
    load(6, 254, 1),
    load(7, 254, 5),
    load(8, 0, 2, 0),
    load(2, 0),
    add(2, 0, 37),
    store(2),
    load(2),
    store(3, 256),
]
MISALIGNED = [BASE, add(2, 0, 85), store(2), store(0, 1)]
ROM_WRITE = [add(2, 0, 111), store(2, 0, 2, 0)]
FETCH = [0x4000006F]  # JAL x0, +1024
