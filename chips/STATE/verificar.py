"""Ensayo por flanco, incluida la ventana alrededor de CLK en los pines externos."""

import argparse
import json
import random
from pathlib import Path

from generar import HERE, WORDS, INPUTS, local
from ADD.verificar import Bench


def test(engine, folder, mode, setup=64, hold=64):
    t = Bench(engine, folder, mode)
    p = json.loads((folder / "pines.json").read_text())["pines"]
    state = dict.fromkeys(WORDS, 0)

    def check(label, loads=True):
        for key, v in state.items():
            t.sample(p[key], (key, label), v)
            if loads:
                t.sample(t.pins[key], ("lámparas", key, label), v)

    def pulse(index, values, en):
        reset, fetch, exe, retire = en
        for k, v in values.items():
            t.drive(k, v)
        for k, v in zip(("RESET", "FETCH_EN", "EXEC_EN", "RETIRE"), en):
            t.drive(k, v)
        t.tick(setup)
        check(("antes", index))
        t.drive("CLK", 1)
        if reset:
            state["PC"] = 0
        else:
            if retire:
                state["PC"] = state["NEXT"]
            if fetch:
                state["IR"] = values["IR_IN"]
            if exe:
                for n in ("TMP", "NEXT", "SD"):
                    state[n] = values[INPUTS[n]]
        t.tick(hold)
        for k, v in values.items():
            t.drive(k, ~v)
        for k, v in zip(("RESET", "FETCH_EN", "EXEC_EN", "RETIRE"), en):
            t.drive(k, 1 - v)
        t.tick(80)
        check(("alto", index))
        t.drive("CLK", 0)
        t.tick(64)
        check(("bajada", index))

    r = random.Random(1212)
    for i in range(128):
        en = [
            (1, 0, 0, 0),
            (0, 1, 0, 0),
            (0, 0, 1, 0),
            (0, 0, 1, 0),
            (0, 0, 0, 0),
            (0, 0, 0, 1),
            (1, 1, 1, 1),
            (0, 1, 1, 1),
        ]
        flags = (
            en[i]
            if i < len(en)
            else (
                (0, 1, 1, 1)
                if i < 42
                else (r.randrange(8) == 0, *[r.randrange(2) for _ in range(3)])
            )
        )
        data = [0, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555]
        v = {
            n: data[i] if i < 4 else 1 << (i - 8) if 8 <= i < 40 else r.getrandbits(32)
            for n in INPUTS.values()
        }
        pulse(i, v, flags)
    t.run()


def timing(engine, folder, mode):
    t = Bench(engine, folder, mode)
    p = json.loads((folder / "pines.json").read_text())["pines"]
    for n in ("FETCH_EN", "EXEC_EN", "RETIRE"):
        t.drive(n, 1)
    for i, d in enumerate((0xFFFFFFFF, 0xFFFFFFFF, 0, 0)):
        for n in INPUTS.values():
            t.drive(n, d)
        t.tick(80)
        t.drive("CLK", 1)
        for _ in range(60):
            t.tick(1)
            for n, h in WORDS.items():
                t.sample(p[n], (i, n), None)
                t.sample(
                    [local((18, h + 2, 38 if n == "PC" else 60))], (i, n, "CLK"), None
                )
        t.drive("CLK", 0)
        t.tick(80)
    traces = t.run()
    result = {}
    for n in WORDS:
        clk = traces[0, n, "CLK"].index(1) + 1
        out = []
        for j in (0, 2):
            v = traces[j + (n == "PC"), n]
            goal = 0 if j else 0xFFFFFFFF
            times = [
                next(k + 1 for k, a in enumerate(v) if ((a ^ goal) >> b) & 1 == 0)
                for b in range(32)
            ]
            assert all(a == goal for a in v[max(times) - 1 :])
            out.append([min(times), max(times)])
        result[n] = dict(clk=clk, subida=out[0], bajada=out[1])
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("motor", type=Path)
    ap.add_argument("folder", type=Path, nargs="?", default=HERE)
    a = ap.parse_args()
    for mode in ("normal", "redpiler"):
        print(mode, timing(a.motor, a.folder, mode), flush=True)
        for setup, hold in ((64, 64), (32, 32), (24, 24)):
            test(a.motor, a.folder, mode, setup, hold)
            print(mode, setup, hold, 128, flush=True)
