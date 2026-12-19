"""Comprueba la escritura, el retorno de lectura, la cancelación y los cuatro relojes."""

import sys
from pathlib import Path

from generar import HERE  # isort: split

from ADD.verificar import Bench

from programas import DEMO
from pruebas import pulse, sample


def diagnostic(engine, folder, mode, plot=None):
    t = Bench(engine, folder, mode, "laboratorio")
    if plot:
        t.command = [engine, plot, "lectura", "4", "8", "4"]
    clocks = ["CLK", "entrada_RF", "entrada_CTRL", "entrada_STATE", "RAM_CLK"]
    t.tick(1600)
    sample(t, 0, PC=0, PH=0, RAM0=0, x1=0, IR_IN=DEMO[0])

    def period(label, manual=True, stop=False):
        if manual:
            pulse(t)
        for tick in range(1, 769):
            if stop and tick == 150:
                t.drive("RUN", 0)
            t.tick(1)
            for k in clocks:
                t.sample(t.probes[k], k, None)
            if label == "cancelar":
                for k in ("RAM_WE", "STORE", "entrada_WE", "RETIRE"):
                    t.sample(t.probes[k], (label, k, tick), 0)
            if label in (8, 9, 11, 12):
                for k in ("RAM_WE", "entrada_WE", "LANE_BE", "RAM_A", "WD", "LANE_WD"):
                    t.sample(t.probes[k], (label, k), None)
        if "DATO" in t.probes:
            for k in ("DATO", "WD"):
                t.sample(t.probes[k], k, None)

    def reset(ram, label):
        t.drive("RESET", 1)
        t.tick(360)
        sample(t, label, RAM0=ram, RAM_WE=0, STORE=0, entrada_WE=0)
        period(label)
        t.drive("RESET", 0)
        t.tick(600)
        sample(t, label, PC=0, PH=0, HALT=0, CAUSE=0, RAM0=ram, IR_IN=DEMO[0], x2=42)

    for i in range(8):
        period("paso")
    sample(t, 8, PH=2, PC=8, RAM_WE=1, STORE=1, LANE_WD=42, RAM0=0)
    reset(0, "cancelar")
    t.drive("RUN", 1)
    for i in range(1, 19):
        period(i, False, i == 18)
        if i <= 15:
            sample(
                t,
                i,
                IR=DEMO[(i - 1) // 3],
                PC=4 * (i // 3),
                PH=i % 3,
                HALT=0,
                CAUSE=0,
                RAM0=42 if i >= 9 else 0,
                STORE=int(i == 8),
                RAM_WE=int(i == 8),
                RETIRE=int(i % 3 == 2),
            )
        if i == 8:
            sample(t, i, LANE_SD=42, LANE_WD=42, LANE_BE=15, MAP_ADDR=65536, SD=42)
        if i == 11:
            sample(t, i, WD=42, LANE_LD=42, RAM_Q=42, LOAD=1)
        if i == 12:
            sample(t, i, x3=42)
        if i >= 17:
            sample(
                t,
                i,
                HALT=1,
                CAUSE=3,
                PC=20,
                x1=65536,
                x2=42,
                x3=42,
                x4=43,
                WD=43,
                STORE=0,
                RAM_WE=0,
            )
    reset(42, "reiniciar")
    v = t.run()
    if "DATO" in v:
        assert v["DATO"] == v["WD"], (v["DATO"], v["WD"])
    edges = []
    for i in range(28):
        for k in clocks:
            trace = v[k][i * 768 : (i + 1) * 768]
            rise = (39 if 9 <= i < 27 else 37) + (0 if k == "CLK" else 67)
            want = [int(rise <= n < rise + 384) for n in range(1, 769)]
            assert trace == want, (
                i,
                k,
                [j + 1 for j in range(768) if trace[j] != trace[j - 1]],
            )
    for i in (8, 11):
        for k in ("RAM_WE", "entrada_WE", "LANE_BE", "RAM_A", "WD", "LANE_WD"):
            values = v[i, k] + v[i + 1, k]
            edge = 768 + 106
            assert len(set(values[edge - 25 : edge + 24])) == 1, (i, k)
            if i == 8 and k == "RAM_WE" or i == 11 and k == "entrada_WE":
                assert values[edge - 1] == 1
                transitions = [
                    j + 1 for j in range(1, len(values)) if values[j] != values[j - 1]
                ]
                edges.append((k, transitions))
    print(
        mode,
        folder.name,
        "28 flancos simultáneos, RESET, SW, LW, x4=43 OK",
        edges,
        flush=True,
    )


if __name__ == "__main__":
    engine = Path(sys.argv[1])
    mode = sys.argv[2]
    if mode == "lectura":
        diagnostic(engine, HERE, mode, Path(sys.argv[3]))
    else:
        diagnostic(engine, Path(sys.argv[3]) if len(sys.argv) > 3 else HERE, mode)
