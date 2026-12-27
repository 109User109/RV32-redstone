"""Ejecutar la ROM en la red de puertas del perfil inicio y registrar cuadros."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "referencia"))
from red import number
from placa import build

PASO = 0x258


def run(folder):
    net = build((folder / "nexo.bin").read_bytes(), "inicio")
    state, _ = net.step({}, RESET=1)
    hist = []
    # Apertura automática y doble línea, tomar control, girar, soltar y reiniciar.
    keys = [0] * 15 + [1, 3, 7, 15, 31, 23, 19, 18, 16, 48]
    for index, key in enumerate(keys):
        for n in range(1, 1201):
            for phase in range(3):
                state, out = net.step(state, TECLAS=key)
                assert out["FASE"] == phase and not out["HALT"], out["CAUSA"]
            pc = number(state, net.outputs["PC"])
            if pc == PASO:
                break
        else:
            raise AssertionError(index)
        frame = number(state, net.outputs["PIXEL"])
        rows = [(frame >> (64 * y)) & 0xffffffff for y in range(32)]
        assert rows[0] == rows[31] == 0xffffffff
        assert all(r & 0x80000001 == 0x80000001 for r in rows)
        score = (frame >> (64 * 27 + 32)) & 0xffffffff
        cleared = 14 <= index <= 18 or 20 <= index <= 23
        assert score == (0x080000D0 if cleared else 0x08000010)
        if index == 13:
            assert rows[28] == rows[30] == 0xFFFFFFFF
        if index in (14, 20):
            assert rows[5:31] == [0x80000001] * 26
        if index == 15:
            assert rows[4] == rows[6] == 0x81C00001
        if index == 16:
            assert rows[6] == rows[8] == 0x8E000001
        if index == 17:
            assert rows[8] == 0x80000001 and rows[10] == 0xFE000001
        if index == 18:
            assert rows[30] == 0xFE000001
        if index in (19, 24):
            assert hex(frame) == hist[0]["pantalla"]
        print(index, key, n, hex(pc), hex(score), flush=True)
        hist.append({"teclas": key, "n": n, "pc": pc, "pantalla": hex(frame)})
    (folder / "traza.json").write_text(json.dumps(hist, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
