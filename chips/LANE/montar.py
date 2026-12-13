"""Une un banco RAM64 a LANE con un solo repetidor por señal."""

import json
import sys
from pathlib import Path

from generar import HERE, LAMP, LEVER, Lane

# isort: split
from EX.generar import macro


def build(folder, dx=2, dz=1):
    meta = json.loads((folder / "pines.json").read_text())
    m = Lane()
    ram = dx + meta["caja"][0] + 1
    p = {}
    probes = {}

    def place(chip, x0):
        # El esquema de LANE puede pertenecer a la variante de prueba.
        cells, pins = macro(str(folder.resolve()) if chip == "LANE" else chip, chip)

        def pos(pt):
            x, y, z = pt
            return x + x0, y, z + dz

        for pt, b in cells.items():
            m.put(*pos(pt), b)
        return {
            k: [pos(v) for v in ([bus] if k in ("WE", "CLK") else bus)]
            for k, bus in pins.items()
        }

    lanep = place("LANE", dx)
    ramp = place("RAM64", ram)
    before = len(m.blocks)
    for name, other in (("WD", "WD"), ("BE", "BE"), ("RWORD", "Q")):
        m.shade = "light_blue_concrete" if name == "RWORD" else "cyan_concrete"
        for (x, y, z), target in zip(lanep[name], ramp[other], strict=True):
            assert (x + 2, y, z) == target
            m.rep(x + 1, y, z, "west" if other == "Q" else "east")
        probes[other] = ramp[other]
    assert len(m.blocks) - before == 136
    for name, pts in (
        ("A", ramp["A"]),
        ("WE", ramp["WE"]),
        ("CLK", ramp["CLK"]),
        ("SD", lanep["SD"]),
        ("F3", lanep["F3"]),
        ("OFF", lanep["OFF"]),
    ):
        m.shade = (
            "orange_concrete"
            if name in ramp
            else "yellow_concrete"
            if name != "SD"
            else "cyan_concrete"
        )
        p[name] = []
        for x, y, z in pts:
            pin = (x, y, z - 1) if name in ("OFF", "F3") else (x - 1, y, z)
            m.on(*pin, LEVER)
            p[name].append(pin)
    p["LD"] = []
    probes["LD"] = lanep["LD"]
    m.shade = "light_blue_concrete"
    for x, y, z in probes["LD"]:
        m.rep(x - 1, y, z, "west")
        p["LD"].append((x - 2, y, z))
        m.put(x - 2, y, z, LAMP)
    fixture = {
        "pines": p,
        "sondas": probes,
        "origen_LANE": [dx, 0, dz],
        "origen_RAM64": [ram, 0, dz],
        "repetidores_enlace": 68,
    }
    return m, fixture, meta


def save(folder):
    m, fixture, meta = build(folder)
    fixture.update(caja=m.save(folder / "integracion.schem"), ocupados=len(m.blocks))
    meta["integracion"] = fixture
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(fixture["caja"], fixture["ocupados"])


if __name__ == "__main__":
    save(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
