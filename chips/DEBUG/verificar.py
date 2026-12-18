"""Prueba desde los tres mandos. Se leen las lámparas y las celdas físicas de x1."""

import sys
from pathlib import Path

from generar import HERE  # isort: split

from ADD.verificar import Bench


def press(t):
    x, y, z = t.pins["STEP"][0]
    t.lines.append(f"press {x} {y} {z} 1")


def panel(engine, mode, folder):
    t = Bench(engine, folder, mode)
    widths = {k: len(v) for k, v in t.pins.items()}

    def set_value(k, v):
        if k == "STEP":
            if v:
                press(t)
        else:
            t.drive(k, v)

    for k, n in widths.items():
        for v in [1 << bit for bit in range(n)] + [0]:
            set_value(k, v)
            t.tick(6 if k != "STEP" else 9)
            for name, bus in t.probes.items():
                t.sample(bus, (k, v, name), v if name == k else 0)
    t.tick(20)
    for value in (1, 0):
        for k, n in widths.items():
            set_value(k, ((1 << n) - 1) * value)
        for _ in range(10):
            t.tick(1)
            for k, bus in t.probes.items():
                t.sample(bus, k, None)
    results = t.run()

    def times(k):
        v = results[k]
        mask = (1 << widths[k]) - 1
        assert v[9] == mask and v[-1] == 0
        return [
            max([j + 2 for j, s in enumerate(part) if s != target], default=1)
            for part, target in [(v[:10], mask), (v[10:], 0)]
        ]

    print(mode, folder.name, {k: times(k) for k in results})


def diagnostic(engine, mode, plot=None):
    t = Bench(engine, HERE, mode, "laboratorio")
    if plot:
        t.command = [engine, plot, "lectura", "4", "8", "4"]

    def check(**values):
        for k, v in values.items():
            t.sample(t.probes[k], (cycle, k), v)

    cycle = 0
    addi, stop = 0x02A00093, 0x00100073
    t.tick(1200)
    check(PH=0, PC=0, HALT=0, CAUSE=0, RETIRE=0, ROM=addi, IR_IN=addi, x1=0)
    clocks = ["CLK", "entrada_RF", "entrada_CTRL", "entrada_STATE"]

    def period(manual, off=False):
        nonlocal cycle
        cycle += 1
        if manual:
            press(t)
        for tick in range(1, 769):
            if off and tick == 120:
                t.drive("RUN", 0)
            t.tick(1)
            for k in clocks:
                t.sample(t.probes[k], k, None)

    for manual in (True, False):
        if not manual:
            t.drive("RUN", 1)
        for n, ph in enumerate((1, 2, 0, 1, 3, 3), 1):
            period(manual, n == 6)
            pc = 4 if n >= 3 else 0
            ir = stop if n >= 4 else addi
            reg = 42 if n >= 3 or not manual else 0
            check(
                PH=ph,
                HALT=int(ph == 3),
                CAUSE=3 if ph == 3 else 0,
                PC=pc,
                PC_Q=pc,
                IR=ir,
                DEC_IR=ir,
                IMM_IR=ir,
                ROM=stop if pc else addi,
                IR_IN=stop if pc else addi,
                x1=reg,
                B=reg if n >= 4 else 0,
                entrada_RD=int(n < 4),
                RETIRE=int(n == 2),
                RF_WE=int(n == 2),
                entrada_WE=int(n == 2),
                STORE=0,
                entrada_OP=1 if n < 4 else 10,
                entrada_OP_IMM=1 if n < 4 else 10,
                SYS=0 if n < 4 else 2,
                BAD=0,
            )
            if n >= 2:
                check(TMP=42, WD=42, NEXT=4)
        t.drive("RESET", 1)
        t.tick(150)
        check(PH=3, PC=4, HALT=1, CAUSE=3, RETIRE=0, entrada_WE=0)
        period(True)
        t.drive("RESET", 0)
        t.tick(250)
        check(
            PH=0, PC=0, PC_Q=0, HALT=0, CAUSE=0, RETIRE=0, x1=42, ROM=addi, IR_IN=addi
        )
    results = t.run()

    def edges(values):
        return [
            (i + 1, val)
            for i, val in enumerate(values)
            if val != (values[i - 1] if i else 0)
        ]

    timing = []
    for i in range(cycle):
        rise = []
        for name in clocks:
            e = edges(results[name][768 * i : 768 * (i + 1)])
            assert len(e) == 2 and e[1][0] - e[0][0] == 384, (i, name, e)
            rise.append(e[0][0])
        assert rise[1:] == [rise[0] + 25] * 3, rise
        timing.append(rise[0])
    assert len(set(timing[7:13])) == 1, timing
    print(mode, cycle, "flancos CLK", timing, "x1=42, PC=4, CAUSE=3. RESET OK")


if __name__ == "__main__":
    engine, mode = Path(sys.argv[1]), sys.argv[2]
    if mode == "lectura":
        diagnostic(engine, mode, Path(sys.argv[3]))
    else:
        panel(engine, mode, HERE)
        if len(sys.argv) > 3:
            panel(engine, mode, Path(sys.argv[3]))
        diagnostic(engine, mode)
