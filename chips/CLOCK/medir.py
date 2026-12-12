"""Asentamiento tras una escritura de x31, medido donde STATE recibe EX."""

import json
import sys
from pathlib import Path
from generar import HERE
from probar_placa import press
from ADD.verificar import Bench


def measure(engine, mode):
    t = Bench(engine, HERE, mode, "integracion")
    pins = json.loads((HERE.parent / "STATE/pines.json").read_text())["integracion"][
        "puertos"
    ]
    for k, v in (("WE", 1), ("RD", 1), ("WD", 0x7FFFFFFF)):
        t.drive(k, v)
    t.tick(1200)
    press(t)
    t.tick(1000)
    for k, v in (("RD", 31), ("RS2", 31), ("EXEC_EN", 1)):
        t.drive(k, v)
    targets = {}
    for port, op, rs1, ir, other, low, high in [
        ("Y", 0, 1, 0, 0x80000000, 0, 1),
        ("NPC", 4, 0, 0x163, 1, 2, 4),
    ]:
        for k, v in (
            ("RS1", rs1),
            ("OP", op),
            ("OP_IMM", op),
            ("IR_IMM", ir),
            ("F3", 0 if op else 3),
        ):
            t.drive(k, v)
        t.tick(1200)
        out = "TMP" if port == "Y" else "NEXT"
        for d, prev, goal in ((other, low, high), (0, high, low)):
            key = f"{port} {prev} a {goal}"
            targets[key] = goal
            t.drive("WD", d)
            t.tick(64)
            t.sample(pins[port], key, prev)
            press(t)
            t.tick(34)
            for i in range(768):
                t.tick(1)
                if i == 0:
                    for clk in ("entrada_RF", "entrada_STATE"):
                        t.sample(t.pins[clk], clk, 1)
                t.sample(pins[port], key, None)
                if i == 100:
                    t.sample(t.pins[out], key, prev)
            t.sample(pins[port], key, goal)
        t.drive("WE", 0)
        press(t)
        t.tick(900)
        t.sample(t.pins[out], out, low)
        t.drive("WE", 1)
    traces = t.run()
    result = {}
    for key, goal in targets.items():
        settle = 1 + max(i for i, n in enumerate(traces[key]) if n != goal)
        margin = 768 - settle - 24
        assert margin >= 0
        result[key] = {"desde_CLK_en_RF": settle, "margen_con_setup_24": margin}
    print(mode, result, flush=True)
    return result


if __name__ == "__main__":
    result = measure(Path(sys.argv[1]), sys.argv[2])
    (HERE / ("tiempos_" + sys.argv[2] + ".json")).write_text(
        json.dumps(result, indent=2) + "\n"
    )
