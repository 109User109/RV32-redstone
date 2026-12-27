"""Ejecutar Pong sobre las puertas de la placa y comprobar mandos, rebotes y gol."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "referencia"))
from red import number
from placa import build

PASO = 0x214
CERO, UNO = [62, 34, 34, 34, 62], [8, 12, 8, 8, 28]


def check(frame, i):
    def byte(x, y):
        return (frame >> (64 * y + x * 8)) & 255

    def column(x):
        return [byte(x, y) for y in range(5)]

    letras = [
        "11110 01110 10001 01111",
        "10001 10001 11001 10000",
        "11110 10001 10101 10111",
        "10000 10001 10011 10001",
        "10000 01110 10001 01110",
    ]
    for y, line in enumerate(letras):
        assert f"{(frame >> (64 * y + 19)) & 0x3FFFFFF:026b}"[::-1] == line.replace(
            " ", "00"
        )
    assert column(0) == CERO
    assert column(7) == (UNO if i == 24 else CERO)
    assert byte(1, 2) == (28 if 18 <= i <= 28 else 0)
    assert byte(6, 2) == (56 if 18 <= i <= 24 else 0)
    for x, mask in ((0, 224), (7, 7)):
        bat = [y for y in range(7, 31) if byte(x, y) == mask]
        assert bat == list(range(bat[0], bat[0] + 8)), (i, bat)
        if i in (0, 18, 25, 29):
            assert bat[0] == 15
        if i == 19:
            assert bat[0] == (11 if x == 0 else 19)
        if i == 20:
            assert bat[0] == 15
    pixels = [
        (x, y)
        for y in range(7, 31)
        for x in range(8, 56)
        if (frame >> (64 * y + x)) & 1
    ]
    assert len(pixels) in (12, 16), (i, pixels)
    pos = (min(x for x, y in pixels), min(y for x, y in pixels))
    expected = {
        0: (28, 17),
        5: (8, 27),
        6: (12, 25),
        16: (52, 9),
        17: (48, 11),
        18: (28, 17),
        23: (8, 27),
        24: (28, 17),
        25: (28, 17),
        29: (28, 17),
    }
    if i in expected:
        assert pos == expected[i], (i, pos)
    return pos


def run(folder):
    net = build((folder / "pong.bin").read_bytes(), "inicio")
    state, _ = net.step({}, RESET=1)
    hist = []
    # Demo completa de ida y vuelta, B, dos mandos simultáneos, gol, A, START.
    keys = [0] * 18 + [32, 41, 47, 47, 47, 47, 47, 63, 61, 63, 63, 127]
    for index, key in enumerate(keys):
        for n in range(1, 601):
            for phase in range(3):
                state, out = net.step(state, TECLAS=key)
                assert out["FASE"] == phase and not out["HALT"], out["CAUSA"]
            pc = number(state, net.outputs["PC"])
            if pc == PASO:
                break
        else:
            raise AssertionError(index)
        frame = number(state, net.outputs["PIXEL"])
        pos = check(frame, index)
        print(index, key, n, pos, flush=True)
        hist.append({"teclas": key, "n": n, "pc": pc, "pantalla": hex(frame)})
        if not index:
            (folder / "apertura.json").write_text(json.dumps(hist) + "\n")
    assert hist[-1]["pantalla"] == hist[0]["pantalla"]
    (folder / "traza.json").write_text(json.dumps(hist, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
