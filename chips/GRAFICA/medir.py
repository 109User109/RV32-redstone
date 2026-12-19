"""Medir cuadros con RUN continuo en una copia de la parcela compilada."""

import json
import subprocess
import sys
from pathlib import Path
from time import perf_counter

from verificar import HERE, compare  # isort: split

from TILE.frente import lamps


def measure(engine, plot):
    meta = json.loads((HERE / "pines.json").read_text())
    data = json.loads((HERE / "medidas.json").read_text())["grafica_filas.bin"]
    pins = meta["pines"]
    probes = meta["sondas"]
    lights = lamps(probes["PIX"])
    # Una actualización de redstone cada 1.000 ticks equivale a 20 lotes/s a 20.000 RTPS.
    cmd = [engine, plot, "lectura-rp", "4", "8", "4"]
    with subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as proc:

        def send(line):
            proc.stdin.write(line + "\n")

        def read(bus):
            value = 0
            for pos in range(0, len(bus), 128):
                chunk = bus[pos : pos + 128]
                for x, y, z in chunk:
                    send(f"read {x} {y} {z} 0")
                proc.stdin.flush()
                for bit in range(len(chunk)):
                    value |= int(proc.stdout.readline()) << (pos + bit)
            return value

        def switch(key, value):
            x, y, z = pins[key][0]
            send(f"set {x} {y} {z} {value}")

        def check(key):
            assert read(probes["PC"]) == data["pc"]
            assert read(probes["PH"]) == 0
            compare(read(lights), key)

        check(0)
        switch("RUN", 1)
        for action, key in (("subir", 1), ("bajar", 0)) * 2:
            switch("BOTONES", key)
            instructions = data[action]
            ticks = 3 * meta["periodo"] * instructions
            start = perf_counter()
            for t in range(0, ticks, 1000):
                send(f"tick {min(1000, ticks - t)}")
            # Barrera de lectura al final del cuadro. La compilación y la lectura
            # completa de las lámparas quedan fuera del intervalo medido.
            halted = read(probes["HALT"])
            elapsed = perf_counter() - start
            assert not halted
            check(key)
            print(
                f"{action} {ticks} ticks en {elapsed:.3f} s, {ticks / elapsed:.0f} RTPS, {instructions / elapsed:.2f} instrucciones/s",
                flush=True,
            )
        switch("RUN", 0)
        proc.stdin.close()
        assert proc.wait() == 0


if __name__ == "__main__":
    measure(Path(sys.argv[1]), Path(sys.argv[2]))
