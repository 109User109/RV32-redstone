"""Prueba RF e IMM conectados a EX, con el mismo banco y carga en ambas variantes."""

import argparse
import json
from pathlib import Path
from verificar import Bench, MASK, expected
from IMM.verificar import oracle

REGISTROS = (0, 0x21, 2, MASK, 0x80000000, 0x7FFFFFFF, 1, 31)
# Nombre, OP, F3, ALT, instrucción, PC, RS2, RS1 antes/después.
RUTAS = (
    ("acarreo", 0, 0, 0, 0, 0x40, 6, 0, 3),
    ("préstamo", 0, 0, 1, 0, 0x40, 6, 0, 6),
    ("SLT", 0, 2, 0, 0, 0x40, 0, 0, 4),
    ("SRA31", 0, 5, 1, 0, 0x40, 7, 0, 4),
    ("BEQ +2", 4, 0, 0, 0x163, 0x40, 0, 0, 6),
    ("BLT -4", 4, 4, 0, 0xFE004EE3, 0x40, 0, 5, 4),
    ("JALR", 6, 0, 0, 0x67, 0x40, 0, 0, 1),
    ("JALR +1", 6, 0, 0, 0x100067, 0x40, 0, 0, 5),
)


def setup(t):
    t.drive("WE", 1)
    for addr, value in enumerate(REGISTROS[1:], 1):
        t.drive("RD", addr)
        t.drive("WD", value)
        t.tick(100)
        t.drive("CLK", 1)
        t.tick(100)
        t.drive("CLK", 0)
        t.tick(100)
    t.drive("WE", 0)


def drive(t, op, f, alt, ir, pc, b, a):
    for k, v in (
        ("OP", op),
        ("OP_IMM", op),
        ("F3", f),
        ("ALT", alt),
        ("IR", ir),
        ("PC", pc),
        ("RS2", b),
        ("RS1", a),
    ):
        t.drive(k, v)


def run(engine, folder, mode, timing):
    t = Bench(engine, folder, mode, "integracion")
    points = json.loads((folder / "pines.json").read_text())["integracion"][
        "salidas_vecinos"
    ]
    setup(t)
    imm = oracle()
    for label, op, f, alt, ir, pc, b, a in [
        ("JAL", 5, 0, 0, 0x00C000EF, 0x40, 0, 0),
        ("JALR", 6, 0, 0, 0x67, 0x40, 0, 1),
        ("rama falsa", 4, 0, 0, 0x163, 0x40, 2, 1),
        ("LUI", 7, 0, 0, 0xABCDE0B7, 0, 0, 3),
        ("AUIPC", 8, 0, 0, 0xFFFEE117, 4, 0, 1),
        ("SW", 3, 2, 0, 0xFE112E23, 4, 2, 1),
        ("LW", 2, 2, 0, 0xFFC12083, 4, 0, 1),
        ("ADDI", 1, 0, 0, 0xFFF00093, 4, 0, 1),
    ]:
        drive(t, op, f, alt, ir, pc, b, a)
        t.tick(1800)
        immediate = imm(ir, op)
        t.sample(points["I"], label + " IMM", immediate)
        t.sample(points["A"], label + " RF.A", REGISTROS[a])
        t.sample(points["B"], label + " RF.B", REGISTROS[b])
        t.sample(
            t.pins["Y"] + t.pins["NPC"],
            label,
            expected(REGISTROS[a], REGISTROS[b], pc, immediate, op, f, alt),
        )
    windows = {}
    # RS2 atraviesa el selector B/I antes de CMP y SHIFT. Se mide por separado.
    trials = [("A", row) for row in RUTAS] + [
        ("B", row)
        for row in (
            ("acarreo", 0, 0, 0, 0, 0x40, 6, 0, 3),
            ("préstamo", 0, 0, 1, 0, 0x40, 0, 0, 6),
            ("SLTU", 0, 3, 0, 0, 0x40, 5, 0, 4),
            ("SRA", 0, 5, 1, 0, 0x40, 4, 0, 7),
            ("BEQ +2", 4, 0, 0, 0x163, 0x40, 0, 0, 6),
            ("BLTU -4", 4, 6, 0, 0xFE006EE3, 0x40, 5, 0, 4),
        )
    ]
    for port, (label, op, f, alt, ir, pc, b, start, end) in trials:
        drive(
            t,
            op,
            f,
            alt,
            ir,
            pc,
            b if port == "A" else start,
            start if port == "A" else b,
        )
        t.tick(1800)
        for first, last in ((start, end), (end, start)):
            key = f"{port} {label} x{first}→x{last}"

            def value(index):
                lhs, rhs = (index, b) if port == "A" else (b, index)
                return expected(
                    REGISTROS[lhs], REGISTROS[rhs], pc, imm(ir, op), op, f, alt
                )

            word, old = value(last), value(first)
            t.sample(t.probes, key + " anterior", old)
            t.drive("RS1" if port == "A" else "RS2", last)
            if timing:
                rf = points[port]
                windows[key] = (REGISTROS[first], REGISTROS[last], word)
                for _ in range(1400):
                    t.tick(1)
                    t.sample(rf, (key, "RF"), None)
                    t.sample(t.probes, (key, "EX"), None)
            else:
                t.tick(1800)
            t.sample(t.probes, key + " EX", word)
            t.tick(16)
            t.sample(t.pins["Y"] + t.pins["NPC"], key + " lámparas", word)
    traces = t.run()
    print(f"{8 + 2 * len(trials)} casos integrados correctos")
    result = {}
    for k, (start_rf, end_rf, want) in windows.items():
        rf_series = traces[k, "RF"]
        first = next(i + 1 for i, v in enumerate(rf_series) if v != start_rf)
        stable = max((i + 2 for i, v in enumerate(rf_series) if v != end_rf), default=1)
        assert rf_series[-1] == end_rf

        entry = {}
        for shift, port in ((0, "Y"), (32, "NPC")):
            series = [v >> shift & MASK for v in traces[k, "EX"]]
            # Último tick incorrecto entre la maniobra y el final de la ventana.
            settle = max(
                (i + 2 for i, v in enumerate(series) if v != (want >> shift & MASK)),
                default=0,
            )
            if settle:
                assert settle < len(series) - 30
                entry[port] = {
                    "desde_primer_cambio_RF": settle - first,
                    "desde_RF_estable": max(0, settle - stable),
                }
        result[k] = entry
    if timing:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("motor", type=Path)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--modo", choices=("normal", "redpiler"), default="redpiler")
    p.add_argument("--tiempos", action="store_true")
    args = p.parse_args()
    run(args.motor, args.carpeta, args.modo, args.tiempos)
