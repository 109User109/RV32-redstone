"""Traza lógica y comprobación de la cuadrícula completa y del título."""

import json
import sys
from pathlib import Path

from arte import TITLE

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "referencia"))
from red import number
from placa import build

PASO, ESPERAR = 0x260, 0x378
PARED = 0x80000001


def check(frame, index):
    rows = [(frame >> (64 * y)) & 0xFFFFFFFF for y in range(32)]
    right = [(frame >> (64 * y + 32)) & 0xFFFFFFFF for y in range(32)]
    assert rows[0] == rows[31] == 0xFFFFFFFF
    for y in range(1, 31, 3):
        row = rows[y]
        assert row & PARED == PARED
        assert rows[y : y + 3] == [row] * 3
        assert all(row >> x & 7 in (0, 7) for x in range(1, 31, 3))
    for y, pattern in enumerate(TITLE, 2):
        assert f"{right[y]:032b}"[::-1] == "0" + pattern.replace(" ", "0")
    for y in (13, 16, 19):
        row = right[y]
        assert right[y : y + 3] == [row] * 3
        assert all(row >> x & 7 in (0, 7) for x in (12, 15, 18))
    board = rows[1:31:3]
    if index == 0:
        assert board[1:3] == [0x8007FC01, 0x8000E001]
    if index == 7:
        assert board[8:] == [0xFFFFFFFF, 0xFFFFFFFF]
    if index == 8:
        assert board[3:] == [PARED] * 7
        assert right[28] == 0x10000048
    if index == 9:
        assert board[2] == PARED | (511 << 19)
    if index == 10:
        assert board[2] == PARED | (511 << 22)
    if index == 11:
        assert board[0] != PARED
    if index == 12:
        assert board[9] != PARED
    print(index, [hex(x) for x in board if x != PARED], hex(right[28]), flush=True)


def run(folder):
    net = build((folder / "pulso.bin").read_bytes(), "inicio")
    state, _ = net.step({}, RESET=1)
    hist = []
    keys = [0] * 9 + [1, 3, 7, 15, 31, 23, 55]
    for index, key in enumerate(keys):
        for n in range(1, 1101):
            for phase in range(3):
                state, out = net.step(state, TECLAS=key)
                assert out["FASE"] == phase and not out["HALT"], out["CAUSA"]
            pc = number(state, net.outputs["PC"])
            if pc in (PASO, ESPERAR):
                break
        else:
            raise AssertionError(index)
        assert pc == PASO
        frame = number(state, net.outputs["PIXEL"])
        check(frame, index)
        if index in (13, 15):
            assert hex(frame) == hist[0]["pantalla"]
        hist.append({"teclas": key, "n": n, "pc": pc, "pantalla": hex(frame)})
        if not index:
            (folder / "apertura.json").write_text(json.dumps(hist) + "\n")
    (folder / "traza.json").write_text(json.dumps(hist, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
