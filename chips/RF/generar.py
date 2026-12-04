"""Banco RF de 2 lectores y 1 escritor. Sponge v2 para MCHPRS."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ROM256"))
from sponge import Mundo

COLOR = "lime_concrete"
LEVER = "lever[face=floor,facing=north,powered=false]"
LAMP = "redstone_lamp[lit=false]"
PORTS = ("RD", "RS1", "RS2")
WE, CLK = 32, 36
FIRST_BIT = 45
ROW_START, ROW_PITCH = 11, 4


class Circuit(Mundo):
    def put(self, x, y, z, block):
        super().put(x, y, z, COLOR if block == "stone" else block)

    def torch(self, x, y, z, direction):
        self.put(x, y, z, f"redstone_wall_torch[facing={direction},lit=true]")

    def rail(self, y, z, start, end):
        for x in range(start, end + 1):
            if x >= 16 and x % 16 == 0:
                self.rep(x, y, z, "east")
            else:
                self.wire(x, y, z)

    def riser(self, y, z, decks):
        """Tres niveles de cuatro bloques separan dos tomas del mismo puerto."""

        def glass(x, h):
            self.put(x, h - 1, z, "glass")
            self.put(x, h, z, "wire")

        self.rep(0, y, z, "east")
        self.wire(1, y, z)
        for level in range(3 * (decks - 1) + 1):
            h = y + 4 * level
            glass(4, h)
            if level % 3 == 0:
                self.put(5, h, z, COLOR)
            if level % 2 == 0:
                glass(2, h)
                self.rep(3, h, z, "east")
                if level < 3 * (decks - 1):
                    self.put(5, h, z, COLOR)
                    self.put(5, h + 1, z, "wire")
                    glass(4, h + 2)
                    glass(3, h + 3)
            elif level < 3 * (decks - 1):
                for dy, x in enumerate((3, 2, 1), 1):
                    glass(x, h + dy)
        return [0, y, z]


def chip(registers, columns):
    m = Circuit()
    decks = 32 // columns
    # Solo x1..xN tienen una celda física. x0 deja ambos buses en cero.
    rows = {reg: ROW_START + ROW_PITCH * (reg - 1) for reg in range(1, registers)}
    east = max(rows.values()) + 3
    bits = [FIRST_BIT + 5 * bit for bit in range(columns)]
    pins = {key: [] for key in (*PORTS, "WD", "A", "B", "WE", "CLK")}
    for layer, name in enumerate(PORTS):
        h0 = 1 + 4 * layer
        write = name == "RD"
        addresses = [1 + 2 * layer + 6 * i for i in range(5)]
        for z in addresses:
            pins[name].append(m.riser(h0 + 4, z, decks))
        if write:
            for key, z in (("WE", WE), ("CLK", CLK)):
                pins[key].append(m.riser(h0 + 4, z, decks))

        for deck in range(decks):
            h = h0 + 12 * deck
            top = h + 4
            for z in addresses:
                m.rep(6, top, z, "east")
                m.put(7, top, z, COLOR)
                m.torch(7, top, z + 1, "south")
                m.wire(7, top, z + 2)
                for literal in (z, z + 2):
                    m.rep(8, top, literal, "east")
                    m.rail(top, literal, 9, east - (1 if write else 5))
            if write:
                for z in (WE, CLK):
                    m.rep(6, top, z, "east")
                    m.put(7, top, z, COLOR)
                    m.rep(8, top, z, "east")
                    m.rail(top, z, 9, east - 1)
                m.torch(7, top, CLK + 1, "south")
                for z in range(CLK + 2, CLK + 5):
                    m.wire(7, top, z)
                m.rep(8, top, CLK + 4, "east", 4)
                m.rail(top, CLK + 4, 9, east - 1)
            for s in bits:
                if write:
                    m.rep(0, h, s, "east")
                    m.rail(h, s, 1, east - 3)
                    pins["WD"].append([0, h, s])
                else:
                    m.rail(h, s + 6, 11, east - 1)
                    m.rep(east, h, s + 6, "east")
                    pins["A" if layer == 1 else "B"].append([east, h, s + 6])

            for reg, x in rows.items():
                bus = x + 2 if write else x - 2
                for i, z in enumerate(addresses):
                    m.torch(bus, h + 3, z + 1, "south" if reg >> i & 1 else "north")
                taps = {z + 1 for z in addresses}
                if write:
                    for z, direction in (
                        (WE + 1, "south"),
                        (CLK + 1, "south"),
                        (CLK + 3, "north"),
                    ):
                        m.torch(bus, h + 3, z, direction)
                        taps.add(z)
                end = max(taps) + 3
                last_boost = min(taps) - 1
                for z in range(min(taps), end - 1):
                    if z >= last_boost + 13 and z not in taps:
                        m.rep(bus, h + 2, z, "south")
                        last_boost = z
                    else:
                        m.wire(bus, h + 2, z)
                m.rep(bus, h + 2, end - 1, "south")
                m.put(bus, h + 2, end, COLOR)
                m.torch(bus, h + 2, end + 1, "south")
                offset = 2 if write else 4
                last_boost = end + 1
                for z in range(end + 2, bits[-1] + offset + 1):
                    if z >= last_boost + 13 and (z - bits[0]) % 5 != offset:
                        m.rep(bus, h + 2, z, "south")
                        last_boost = z
                    else:
                        m.wire(bus, h + 2, z)
                for s in bits:
                    if write:
                        m.rep(x, h, s + 1, "south")
                        m.rep(x, h, s + 2, "south")
                        m.rep(x + 1, h, s + 2, "west")
                        m.wire(x + 2, h, s + 2)
                        m.wire(x + 3, h, s + 2)
                        m.torch(x + 3, h + 1, s + 2, "east")
                        # Un solo bit retenido alimenta ambos lectores a alturas +4 y +8.
                        for dy in range(9):
                            block = (
                                COLOR
                                if dy % 2 == 0
                                else "redstone_torch[lit="
                                + ("true]" if dy % 4 == 1 else "false]")
                            )
                            m.put(x, h + dy, s + 3, block)
                    else:
                        m.on(
                            x,
                            h,
                            s + 4,
                            "comparator[facing=north,mode=subtract,powered=false]",
                        )
                        m.wire(x - 1, h, s + 4)
                        m.torch(x - 1, h + 1, s + 4, "east")
                        m.rep(x, h, s + 5, "south")
    return m, pins


def generate(out, registers, columns):
    out.mkdir(parents=True, exist_ok=True)
    m, pins = chip(registers, columns)
    box = m.save(out / "RF.schem")
    bench = Circuit()
    for (x, y, z), block in m.blocks.items():
        bench.put(x + 1, y, z, block)
    controls, probes = {}, {}
    for name, points in pins.items():
        controls[name] = []
        for x, y, z in points:
            if name in ("A", "B"):
                # Repetidor externo y lámpara representan una entrada de ejecución.
                bench.rep(x + 2, y, z, "east")
                bench.put(x + 3, y, z, LAMP)
                controls[name].append([x + 3, y, z])
                probes.setdefault(name, []).append([x + 1, y, z])
            else:
                bench.on(0, y, z, LEVER)
                controls[name].append([0, y, z])
    data = {
        "revision": 1,
        "registros": registers,
        "bits_por_grupo": columns,
        "material": COLOR,
        "origen": [0, 0, 0],
        "caja": box,
        "ocupados": len(m.blocks),
        "paso_con_un_bloque_de_aire": [v + 1 for v in box],
        "pines": pins,
        "conexion": {
            k: ("salida este (+X)" if k in ("A", "B") else "entrada oeste (-X)")
            for k in pins
        },
        "ensayo": {
            "origen_chip": [1, 0, 0],
            "caja": bench.save(out / "ensayo.schem"),
            "ocupados": len(bench.blocks),
            "pines": controls,
            "sondas": probes,
            "inhibicion_we_extrema": [
                ROW_START + ROW_PITCH * (registers - 2) + 3,
                4 + 12 * (32 // columns - 1),
                WE + 1,
            ],
            "bloqueo_extremo": [
                ROW_START + ROW_PITCH * (registers - 2) + 2,
                1 + 12 * (32 // columns - 1),
                FIRST_BIT + 2 + 5 * (columns - 1),
            ],
        },
    }
    (out / "pines.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--destino", type=Path, default=HERE)
    p.add_argument("--registros", type=int, choices=(4, 32), default=32)
    p.add_argument("--columnas", type=int, choices=(4, 8, 16, 32), default=16)
    args = p.parse_args()
    generate(args.destino, args.registros, args.columnas)
