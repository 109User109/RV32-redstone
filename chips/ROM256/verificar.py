"""Lecturas físicas a partir del Sponge y vectores independientes."""

import argparse
import csv
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def oracle(name):
    rows = list(csv.DictReader((ROOT / "pruebas" / name).open()))
    assert [int(r["A_local_hex"], 16) for r in rows] == list(range(256))
    return [int(r["Q_hex"], 16) for r in rows]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("motor", type=Path)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--cursor", action="store_true")
    p.add_argument("--normal", action="store_true")
    p.add_argument("--solo", action="store_true")
    args = p.parse_args()
    assembly = json.loads((args.carpeta / "pines.json").read_text())["montaje"]
    a = assembly["palancas"]
    x, y, z = assembly["lamparas"][0]
    expected = oracle("rom256.csv") + oracle("rom256_b.csv")
    if args.cursor:
        data = (ROOT / "software/cursor.bin").read_bytes()
        expected[:256] = [
            int.from_bytes(data[i : i + 4], "little") for i in range(0, 1024, 4)
        ]
    # Permutación biyectiva; cambia de banco y cambia varios bits entre lecturas.
    seq = [0, 255, 256, 511, 0]
    seq += [(n * 237) % 512 for n in range(512)]
    assert len(set(seq)) == 512
    executable = [
        args.motor.resolve(),
        args.carpeta / "pareja.schem",
        "normal" if args.normal else "redpiler",
    ]
    if args.solo:
        if args.normal:
            p.error("--solo mide la latencia con Redpiler")
        a = [[0, 5, 1 + 4 * i] for i in range(8)]
        x, y, z = 0, y + 1, 35
        seq = [n & 255 for n in seq]
        executable = [
            args.motor.resolve(),
            args.carpeta / "ROM256.schem",
            "solo",
            str(y),
        ]
    commands = []
    for address in seq:
        for bit, (xx, yy, zz) in enumerate(a):
            commands.append(f"set {xx} {yy} {zz} {address >> bit & 1}")
        if args.normal:
            commands.append("tick 120")
            for bit, (xx, yy, zz) in enumerate(assembly["lamparas"]):
                commands.append(f"check {xx} {yy} {zz} {expected[address] >> bit & 1}")
        else:
            commands.append(f"trace {x} {y} {z} 120")
    result = subprocess.run(
        executable,
        input="\n".join(commands),
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    metrics = dict(direcciones=len(set(seq)), transiciones=len(seq) - 1)
    if not args.normal:
        trace = iter(result.stdout.splitlines())
        peaks = dict(subida=0, bajada=0, Q31_subida=0, Q31_bajada=0)
        previous = expected[0]
        for address in seq:
            for t in range(1, 121):
                value = int(next(trace), 16)
                rise, fall = value & ~previous, previous & ~value
                for key, mask in zip(peaks, (rise, fall, rise >> 31, fall >> 31)):
                    if mask:
                        peaks[key] = max(t, peaks[key])
                previous = value
            assert value == expected[address], (
                address,
                hex(value),
                hex(expected[address]),
            )
        assert next(trace, None) is None
        metrics.update(peaks)
    print(json.dumps(metrics))


if __name__ == "__main__":
    main()
