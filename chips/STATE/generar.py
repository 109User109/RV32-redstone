"""Cinco registros de flanco con el paso de bus de EX. Eje norte hacia -Z."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EX"))
from cableado import Board, COLOR
from REG.generar import wall, LEVER, LAMP

WORDS = {"PC": 5, "TMP": 9, "NEXT": 17, "SD": 25, "IR": 33}
INPUTS = {"TMP": "Y", "NEXT": "NPC", "SD": "B", "IR": "IR_IN"}
CONTROLS = {
    "RESET": (6, 7, 73),
    "RETIRE": (12, 7, 73),
    "EXEC_EN": (12, 11, 73),
    "FETCH_EN": (12, 35, 73),
    "CLK": (18, 7, 73),
}
# Abanico ordenado desde los dos pisos de B. El orden lógico nunca cambia.
ORDER = [i for j in range(16) for i in (j + 16, j)]
Z0 = 31
ORIGIN = (270, 0, 95)


class State(Board):
    support = "orange_concrete"

    def put(self, x, y, z, b):
        super().put(x, y, z, self.support if b in ("stone", COLOR) else b)


def row(m, h, z):
    """Detector de REG reflejado al norte, bloqueo con paso cuatro."""
    y = h + 2
    m.rep(18, y, z, "north")
    m.put(18, y, z - 1, COLOR)
    for dx, dz in ((1, 1), (2, 1), (2, 2)):
        m.wire(18 + dx, y, z - dz)
    m.rep(19, y, z - 2, "west", 3)
    m.on(18, y, z - 2, "comparator[facing=south,mode=subtract,powered=false]")
    m.rep(16, y, z, "north")
    m.put(16, y, z - 1, COLOR)
    wall(m, 16, y, z - 2, "north")
    m.rep(17, y, z - 2, "east")
    m.wire(18, y, z - 3)
    m.wire(18, y, z - 4)
    m.line((19, y, z - 4), (150, y, z - 4), range(0, 132, 16))
    for x in range(24, 149, 4):
        delay = 7 + (x + 2 - 19) // 16
        for j in range(4):
            d = (delay + 3 - j) // (4 - j)
            m.rep(x, h, z - j, "north", d)
            delay -= d
        m.wire(x, h, z - 4)
        m.rep(x, h, z - 5, "north")
        m.rep(x + 1, h, z - 5, "west")
        m.wire(x + 2, h, z - 5)
        wall(m, x + 2, h + 1, z - 5, "north")


def controls(m, balanced):
    for p in CONTROLS.values():
        m.rep(*p, "north")
    for x in (6, 18):
        m.shaft(x, 7, 72, 35, True)
    for h in WORDS.values():
        y = h + 2
        # Cinco repetidores por rama, hasta 14 ticks extra en el piso inferior.
        extra = (35 - y) // 2 if balanced else 0
        if h == 5 and balanced:
            extra -= 2
        for j in range(5):
            d = min(3, extra)
            m.rep(18, y, 71 - j, "north", 1 + d)
            extra -= d
        m.line((18, y, 66), (18, y, 61))
    for y in (7, 11, 35):
        m.rep(7, y, 72, "east")
        m.line((8, y, 72), (8, y, 70))
        m.line((9, y, 70), (11, y, 70), [2])
        if y == 7:
            m.rep(12, y, 72, "north")
            m.rep(12, y, 71, "north")
        else:
            m.put(12, y, 72, COLOR)
            wall(m, 12, y, 71, "north")
        m.wire(12, y, 70)
        m.rep(12, y, 69, "north")
        if y == 7:
            m.rep(12, y, 68, "north")
            m.rep(12, y, 67, "north")
        else:
            m.put(12, y, 68, COLOR)
            wall(m, 12, y, 67, "north")
        m.line((12, y, 66), (16, y, 66))
        m.line((16, y, 65), (16, y, 62), [3])
        if y == 11:
            m.shaft(16, y, 61, 27, True)
        else:
            m.wire(16, y, 61)
    for x in (16, 18):
        m.line((x, 7, 60), (x, 7, 39), [4, 18])
    # RESET inhibe D de PC independientemente de RETIRE.
    m.rep(5, 11, 72, "west")
    m.line((4, 11, 72), (3, 11, 72))
    m.line((3, 11, 71), (3, 11, 44), [9, 22])
    m.rep(4, 11, 44, "east")
    m.put(5, 11, 44, COLOR)
    wall(m, 6, 11, 44, "east")
    m.line((7, 11, 44), (148, 11, 44), range(10, 142, 16))


def feedback(m, x):
    # NEXT -> (!NEXT OR RESET)' -> PC. La carga de NEXT también da lectura.
    m.put(x, 17, 54, COLOR)
    m.rep(x, 17, 53, "north")
    m.wire(x, 17, 52)
    for y in (17, 13):
        m.wire(x, y, 51)
        wall(m, x, y - 1, 50, "north")
        m.wire(x, y - 2, 50)
        wall(m, x, y - 3, 51, "south")
    m.wire(x, 9, 51)
    m.rep(x, 9, 50, "north")
    m.rep(x, 9, 49, "north")
    m.put(x, 9, 48, COLOR)
    wall(m, x, 9, 47, "north")
    m.wire(x, 9, 46)
    wall(m, x, 10, 45, "south")
    m.wire(x, 9, 45)
    m.wire(x, 9, 44)
    wall(m, x, 8, 43, "north")
    m.wire(x, 7, 43)
    for i in range(4):
        m.wire(x, 7 - min(i, 2), 42 - i)
    # Retorno por debajo del registro hacia EX.PC.
    m.wire(x, 5, 32)
    wall(m, x, 4, 31, "north")
    m.wire(x, 3, 31)
    wall(m, x, 2, 32, "south")
    m.line((x, 1, 32), (x, 1, 79), [1, 16, 31, 46, 47])


def local(p):
    return (150 - p[0], p[1], p[2] - Z0)


def generate(folder, balanced):
    folder.mkdir(exist_ok=True, parents=True)
    m = State()
    pins = {n: [p] for n, p in CONTROLS.items()}
    controls(m, balanced)
    for name, h in WORDS.items():
        row(m, h, 38 if name == "PC" else 60)
        order = ORDER if name == "SD" else range(32)
        xs = [148 - 4 * order.index(i) for i in range(32)]
        pins[name] = [(x, 1, 79) if name == "PC" else (x, h, 55) for x in xs]
        if name == "PC":
            for x in xs:
                feedback(m, x)
        else:
            start = {"SD": 75, "IR": 72}.get(name, 79)
            pins[INPUTS[name]] = [(x, h, start) for x in xs]
            for x in xs:
                m.line((x, h, start), (x, h, 61), [0, 14])
    m.blocks = {
        local(p): b.replace("east", "TEMP")
        .replace("west", "east")
        .replace("TEMP", "west")
        for p, b in m.blocks.items()
    }
    pins = {n: list(map(local, bus)) for n, bus in pins.items()}
    box = m.save(folder / "STATE.schem")
    data = dict(
        revision=1,
        ancho=32,
        origen=[0, 0, 0],
        caja=box,
        ocupados=len(m.blocks),
        paso_con_aire=[v + 1 for v in box],
        pines=pins,
        origen_en_EX=ORIGIN,
        reloj_compensado=balanced,
        orden_SD=ORDER,
        caras={n: "north" if n in INPUTS else "south" for n in pins},
        sentidos={n: "salida" if n in WORDS else "entrada" for n in pins},
    )
    bench = State()
    bench.blocks = m.blocks.copy()
    commands = {}
    for n, bus in pins.items():
        commands[n] = []
        for x, y, z in bus:
            dz = -1 if n in INPUTS else 1
            pt = (x, y, z + dz)
            if n == "NEXT":
                bench.blocks.pop(pt)
            if n in WORDS:
                bench.put(*pt, LAMP)
            else:
                bench.on(*pt, LEVER)
            commands[n].append(pt)
    data["ensayo"] = dict(
        caja=bench.save(folder / "ensayo.schem"),
        ocupados=len(bench.blocks),
        pines=commands,
        sondas=sum((pins[n] for n in WORDS), []),
    )
    (folder / "pines.json").write_text(json.dumps(data, indent=2) + "\n")
    print(box, data["ocupados"])
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--destino", type=Path, default=HERE)
    ap.add_argument("--sin-compensar", action="store_true")
    a = ap.parse_args()
    generate(a.destino, not a.sin_compensar)
