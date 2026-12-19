"""Medir el trabajo de los programas en la red lógica de la placa de inicio."""

import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "referencia"))
from red import number

from placa import build


def curve(key):
    return sum(
        1 << (64 * (28 - (x - 32) ** 2 // 64 - 4 * (key & 1)) + x) for x in range(64)
    )


def run(folder, name):
    program = (folder / name).read_bytes()
    net = build(program, "inicio")
    s, _ = net.step({}, RESET=1)
    phases = []
    key = 0
    stack_top = 0x10100
    low = stack_top
    poll = None
    # Pulsar antes de la lectura. Un segundo bit activo por sí solo no cambia la curva.
    for count in range(4000):
        pc = number(s, net.outputs["PC"])
        for phase in range(3):
            if phase == 2:
                addr = number(s, net.groups["placa/RESULTADO_O_EA"])
                op = number(s, net.outputs["IR"]) & 127
                if op in (3, 35) and 0x10000 <= addr < stack_top:
                    low = min(low, addr)
                if op == 3 and addr == 0x30000:
                    if phases:
                        frame = number(s, net.outputs["PIXEL"])
                        assert frame == curve(key), (
                            name,
                            count,
                            key,
                            hex(frame ^ curve(key)),
                        )
                    if poll is None:
                        poll = pc
                    assert pc == poll, (pc, poll)
                    phases.append(count)
                    if len(phases) == 5:
                        start, rise, hold, fall = [
                            b - a for a, b in itertools.pairwise(phases)
                        ]
                        return {
                            "bytes": len(program),
                            "pc": poll,
                            "arranque": phases[0],
                            "primero": start,
                            "subir": rise,
                            "mantener": hold,
                            "bajar": fall,
                            "ram_utilizada": stack_top - low,
                        }
                    key = (0, 1, 3, 0)[len(phases) - 1]
            s, out = net.step(s, TECLAS=key)
            assert out["FASE"] == phase and not out["HALT"], (
                name,
                count,
                pc,
                out["CAUSA"],
            )
    raise AssertionError(f"{name} no volvió al sondeo")


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    results = {}
    for name in ("grafica_filas.bin", "grafica.bin"):
        results[name] = run(folder, name)
        print(name, results[name], flush=True)
    (folder / "medidas.json").write_text(json.dumps(results, indent=2) + "\n")
