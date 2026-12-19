"""Diagnóstico físico de los tres rangos. Código RV32I sin servicios del host."""

from CPU.programas import END, add, load, store

MASCARA = 0x80018000
PRUEBA = [
    0x200B7,
    add(2, 0, -1),
    store(2, 252),
    load(3, 252),
    store(0, 255, 0),
    load(4, 252),
    0x302B7,
    load(6, 0, 2, 5),
    0x103B7,
    store(2, 252, 2, 7),
    load(8, 252, 2, 7),
    load(3, 252),
    MASCARA | (7 << 7) | 0x37,
    store(7, 56),
    add(8, 0, 1),
    store(8, 60),
    store(7, 64),
    load(3, 56),
    load(4, 60),
    load(5, 64),
    END,
]
