"""Secuencia de prueba sobre las puertas del perfil inicio con la ROM real."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "referencia"))
from red import number

from placa import build

PASO, FIN = 0x1D8, 0x394


def scenario():
    # Incluye pulsar izquierda cuando todavía va hacia la derecha.
    # Giro arriba después de la primera fruta y tres giros para morder el cuerpo.
    yield from [0, 1, 1, 1, 5, 5, 5, 5, 5, 7, 15, 14, 14, 30]
    # Tras reiniciar, seguir derecho hasta chocar contra el borde.
    yield from [30] * 18
    yield 14


def run(folder):
    net = build((folder / "snake.bin").read_bytes(), "inicio")
    state, _ = net.step({}, RESET=1)
    hist = []
    for index, key in enumerate(scenario()):
        for n in range(1, 201):
            for phase in range(3):
                state, out = net.step(state, TECLAS=key)
                assert out["FASE"] == phase and not out["HALT"], out["CAUSA"]
            pc = number(state, net.outputs["PC"])
            if pc in (PASO, FIN):
                break
        else:
            raise AssertionError(index)
        assert (pc == FIN) == (index in (11, 12, 31)), (index, n, pc)
        frame = number(state, net.outputs["PIXEL"])

        def row(y, bits=frame):
            return (bits >> (64 * y)) & 0xFFFFFFFF

        assert row(0) == row(31) == 0xFFFFFFFF
        assert all(row(y) & 0x80000001 == 0x80000001 for y in range(1, 31))
        if index in (0, 13, 32):
            assert row(16) == 0x80013F01
            if index:
                assert hex(frame) == hist[0]["pantalla"]
        if index in (3, 16):
            assert row(16) == 0x8001FC01 and row(11) == 0x80010001
        if index == 8:
            assert all(row(y) & (1 << 16) for y in range(11, 17))
            assert (frame >> (26 * 64 + 32)) & 0xFFFFFFFF == 0x08000070
        if pc == FIN:
            assert (frame >> (16 * 64 + 32)) & 0xFFFFFFFF == 0x1C000
        hist.append({"teclas": key, "n": n, "pc": pc, "pantalla": hex(frame)})
        print(index, key, n, hex(pc), flush=True)
    (folder / "traza.json").write_text(json.dumps(hist, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
