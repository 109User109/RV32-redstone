"""Pruebas con programas reales en ROM. Las únicas entradas de ejecución son DEBUG."""

import sys
from pathlib import Path

from generar import generate  # isort: split

from ADD.verificar import Bench
from DEBUG.programa import CODE
from DEBUG.programa import check as jumps

from programas import FETCH, MISALIGNED, PARTIAL, ROM_WRITE, write


def pulse(t):
    x, y, z = t.pins["STEP"][0]
    t.lines.append(f"press {x} {y} {z} 1")


def sample(t, cycle, **values):
    for key, value in values.items():
        t.sample(t.probes[key], (cycle, key), value)


def execute(motor, folder, mode, code, expected, stop, pc):
    t = Bench(motor, folder, mode, "laboratorio")
    t.tick(1500)
    t.drive("RUN", 1)
    for i in range(stop + 1):
        if i == stop:
            t.drive("RUN", 0)
        t.tick(768)
        for k in (
            "PH",
            "HALT",
            "CAUSE",
            "PC",
            "SD",
            "LANE_SD",
            "IR",
            "TMP",
            "WD",
            "x1",
            "x2",
            "x3",
            "x4",
            "x5",
            "x6",
            "x7",
            "x8",
            "STORE",
            "RAM_WE",
            "RETIRE",
            "RAM_Q",
            "MAP_ADDR",
            "LANE_LD",
            "LANE_BE",
            "LANE_WD",
            "RF_WE",
            "RAM0",
            "RAM63",
            "MAP_F3",
            "F3",
            "OP",
            "MAP_OP",
            "DATO",
        ):
            t.sample(t.probes[k], k, None)
    v = t.run()

    def ensure(i, **values):
        for k, value in values.items():
            if v[k][i] != value:
                print(
                    {
                        s: [hex(a) for a in vs[max(0, i - 2) : i + 1]]
                        for s, vs in v.items()
                    },
                    flush=True,
                )
                raise AssertionError(
                    (mode, folder.name, i + 1, k, hex(v[k][i]), hex(value))
                )

    for i in range(stop + 1):
        if i < stop - 1:
            ensure(i, PH=(i + 1) % 3, HALT=0, CAUSE=0, IR=code[i // 3])
        else:
            ensure(
                i,
                PH=3,
                HALT=1,
                CAUSE=expected,
                PC=pc,
                RETIRE=0,
                RF_WE=0,
                STORE=0,
                RAM_WE=0,
            )
        ensure(
            i, LANE_SD=v["SD"][i], MAP_F3=v["F3"][i], MAP_OP=v["OP"][i], DATO=v["WD"][i]
        )
    if code == PARTIAL:
        for j, k, w in [
            (3, 3, 0xFFFFFFFF),
            (6, 3, 0xFFFF80FF),
            (7, 4, 0xFFFFFF80),
            (8, 5, 128),
            (11, 3, 0xFEDD80FF),
            (12, 6, 0xFFFFFEDD),
            (13, 7, 0xFEDD),
            (14, 8, code[0]),
            (15, 2, 0),
            (18, 2, 37),
        ]:
            ensure(j * 3 + 1, LANE_LD=w, WD=w)
            ensure(j * 3 + 2, **{f"x{k}": w})
        for j, be, w in [(2, 15, 0xFFFFFFFF), (5, 2, 0xFFFF80FF), (10, 12, 0xFEDD80FF)]:
            ensure(j * 3 + 1, LANE_BE=be, RAM_WE=1)
            ensure(j * 3 + 2, RAM63=w)
        ensure(stop, RAM0=37, RAM63=0xFEDD80FF)
    if code == CASES["diagnostico"][0]:
        ensure(stop, x1=42)
    if expected in (6, 7):
        ensure(stop - 2, STORE=0, RAM_WE=0, RF_WE=0, RETIRE=0)
    if code == MISALIGNED:
        ensure(stop, RAM0=85)
    if code == ROM_WRITE:
        ensure(stop, RAM0=0)
    print(
        mode, folder.name, stop, "flancos PC", pc, "causa", expected, "OK", flush=True
    )


CASES = {
    "bytes": (PARTIAL, 7, 60, 76),
    "alineacion": (MISALIGNED, 6, 12, 12),
    "rom": (ROM_WRITE, 7, 6, 4),
    "fetch": (FETCH, 1, 4, 1024),
    "diagnostico": ([0x02A00093, 0x00100073], 3, 5, 4),
    "saltos": (CODE, 3, 23, 36),
}


def run_case(motor, folder, case, modes):
    code, cause, n, pc = CASES[case]
    folder.mkdir(exist_ok=True, parents=True)
    image = folder / "prueba.bin"
    write(image, code)
    generate(folder, image)
    for mode in modes:
        if case == "saltos":
            jumps(motor, folder, mode)
        else:
            execute(motor, folder, mode, code, cause, n, pc)


if __name__ == "__main__":
    run_case(
        Path(sys.argv[1]), Path(sys.argv[2]) / sys.argv[3], sys.argv[3], sys.argv[4:]
    )
