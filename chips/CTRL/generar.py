"""Control de tres fases con registros de fase, parada y diagnóstico."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EX"))
from cableado import COLOR, Board
from EX.logica import pla
from REG.generar import LAMP, LEVER, wall

STATE = ["N", "E", "C", "H", "K0", "K1", "K2"]
OUT = ["RF_WE", "STORE", "PH0", "PH1", "RETIRE", "EXEC_EN", "FETCH_EN"]
EXT = [
    "RESET",
    "FETCH_OK",
    "BAD",
    "SYS0",
    "SYS1",
    "ALIGN_ERR",
    "MAP_ERR",
    "OP0",
    "OP1",
    "OP2",
    "OP3",
    "NPC0",
    "NPC1",
]
INPUTS = ["CLK", "RESET", "OP", "BAD", "SYS", "NPC", "FETCH_OK", "ALIGN_ERR", "MAP_ERR"]
OUTPUTS = ["PH", "FETCH_EN", "EXEC_EN", "RETIRE", "RF_WE", "STORE", "CAUSE", "HALT"]


def table(reverse):
    terms = []

    def add(cond, *names):
        terms.append((dict(RESET=0, **cond), names))

    def fault(code, **cond):
        add(cond, "DN", "DH", *("DK" + str(i) for i in range(3) if code >> i & 1))

    # N significa fase distinta de FETCH. Al inicializar, todos los bits son cero.
    add({"N": 0, "FETCH_OK": 1}, "FETCH_EN", "DN", "DE")
    fault(1, N=0, FETCH_OK=0)
    fault(4, E=1, BAD=1)
    fault(2, E=1, BAD=0, SYS0=1)
    fault(3, E=1, BAD=0, SYS0=0, SYS1=1)
    valid = {"E": 1, "BAD": 0, "SYS0": 0, "SYS1": 0}
    fault(5, **valid, NPC0=1)
    fault(5, **valid, NPC0=0, NPC1=1)
    add(dict(valid, NPC0=0, NPC1=0), "EXEC_EN", "DN", "DC")
    memory = {"C": 1, "OP3": 0, "OP2": 0, "OP1": 1}
    fault(6, **memory, ALIGN_ERR=1)
    fault(7, **memory, ALIGN_ERR=0, MAP_ERR=1)
    for op in range(10):
        cond = {"OP" + str(i): op >> i & 1 for i in range(4)}
        if op in (2, 3):
            cond.update(ALIGN_ERR=0, MAP_ERR=0)
        names = ["RETIRE"]
        if op == 3:
            names.append("STORE")
        elif op not in (4, 9):
            names.append("RF_WE")
        add(dict(cond, C=1), *names)
    add({"H": 1}, "DN", "DH")
    for i in range(3):
        key = "K" + str(i)
        add({"H": 1, key: 1}, "D" + key)
    # PH depende únicamente de las salidas retenidas, incluso con RESET alto.
    terms.extend([({"E": 1}, ["PH0"]), ({"C": 1}, ["PH1"]), ({"H": 1}, ["PH0", "PH1"])])
    return terms[::-1] if reverse else terms


class Controller(Board):
    shade = "yellow_concrete"


def register(m, r):
    # Detector por sustracción de REG, habilitado permanentemente.
    m.line((0, 3, r - 2), (24, 3, r - 2), [0, 13, 23])
    m.wire(24, 3, r - 1)
    m.rep(24, 3, r, "south")
    m.put(24, 3, r + 1, COLOR)
    for dx, dz in [(1, 1), (2, 1), (2, 2)]:
        m.wire(24 + dx, 3, r + dz)
    m.rep(25, 3, r + 2, "west", 3)
    m.on(24, 3, r + 2, "comparator[facing=north,mode=subtract,powered=false]")
    m.wire(24, 3, r + 3)
    m.line((24, 3, r + 4), (54, 3, r + 4), [1, 15])
    for i in range(7):
        x = 28 + 4 * i
        for j, delay in enumerate((2, 2, 2, 1 + int(x + 2 > 39))):
            m.rep(x, 1, r + j, "south", delay)
        m.wire(x, 1, r + 4)
        m.rep(x, 1, r + 5, "south")
        m.rep(x + 1, 1, r + 5, "west")
        m.wire(x + 2, 1, r + 5)
        wall(m, x + 2, 2, r + 5, "south")


def loop(m, x, tx, z, row):
    # Siete retornos anidados en un único plano, por encima de la matriz.
    m.shaft(x, 1, z, 9, True)
    m.line((x, 9, z - 1), (x, 9, row), range(0, z - 1 - row, 13))
    m.line((x + 1, 9, row), (tx, 9, row), [0, 13, 25])
    m.line((tx, 9, row - 1), (tx, 9, 2), range(0, row - 3, 12))
    wall(m, tx, 8, 1, "north")
    m.wire(tx, 7, 1)
    wall(m, tx, 6, 2, "south")
    m.wire(tx, 5, 2)


def design(reverse=False, balanced=True):
    m = Controller()
    terms = table(reverse)
    pi, po = pla(m, STATE + EXT, terms, OUT + ["D" + n for n in STATE], (0, 0, 3))
    # Compensar los términos de PH antes de reunirlos con HALT. Se evita
    # pasar fugazmente por FETCH al salir de EXEC.
    if balanced and not reverse:
        for row, (cond, names) in enumerate(terms):
            if cond in ({"E": 1}, {"C": 1}):
                pt = (14, 3, 9 + 2 * row)
                assert m.blocks.pop(pt).startswith("repeater")
                m.rep(*pt, "west", 3 if "E" in cond else 2)
    last = po["PH0"][2]
    r = last + 5
    register(m, r)
    outz = r + 10
    pins = {"CLK": [(0, 3, r - 2)]}
    for n in EXT:
        key = n.rstrip("0123")
        pins.setdefault(key, []).append(pi[n])
    # Se expone NPC completo. Sólo los dos bits de alineación tienen carga interna.
    for i in range(30):
        pos = (2 * i, 13, 3)
        m.rep(*pos, "south")
        pins["NPC"].append(pos)
    for name in OUT:
        x = po[name][0]
        m.line((x, 1, last + 1), (x, 1, outz), [0, 11, outz - last - 1])
        if balanced and not reverse and name in ("EXEC_EN", "RETIRE"):
            del m.blocks[x, 1, outz]
            m.rep(x, 1, outz, "south", 3 if name == "EXEC_EN" else 2)
        pins.setdefault(name.rstrip("01"), []).append((x, 1, outz))
    for i, name in enumerate(STATE):
        x = po["D" + name][0]
        m.line((x, 1, last + 1), (x, 1, r - 1), [0])
        loop(m, x, pi[name][0], r + 6, 6 + 2 * i)
        if i >= 3:
            m.line((x, 1, r + 7), (x, 1, outz), [0, 3])
            pins.setdefault("HALT" if i == 3 else "CAUSE", []).append((x, 1, outz))
    # Los siete diagnósticos definidos caben en tres bits.
    m.rep(56, 1, outz, "south")
    pins["CAUSE"].append((56, 1, outz))
    return m, pins


def generate(folder, reverse, balanced=True):
    folder.mkdir(parents=True, exist_ok=True)
    m, p = design(reverse, balanced)
    box = m.save(folder / "CTRL.schem")
    meta = {
        "revision": 1,
        "ancho": 32,
        "origen": [0, 0, 0],
        "caja": box,
        "ocupados": len(m.blocks),
        "paso_con_aire": [v + 1 for v in box],
        "pines": p,
        "caras": {
            n: "west" if n == "CLK" else "north" if n in INPUTS else "south" for n in p
        },
        "sentidos": {n: "entrada" if n in INPUTS else "salida" for n in p},
        "compensado": balanced and not reverse,
        "orden": "inverso" if reverse else "directo",
    }
    b = Controller()
    for (x, y, z), v in m.blocks.items():
        b.put(x + 1, y, z, v)
    ports = {}
    for name, bus in p.items():
        ports[name] = []
        for x, y, z in bus:
            if name in INPUTS:
                pt = (x, y, z) if name == "CLK" else (x + 1, y, z - 1)
                b.on(*pt, LEVER)
            else:
                b.rep(x + 1, y, z + 1, "south")
                pt = (x + 1, y, z + 2)
                b.put(*pt, LAMP)
            ports[name].append(pt)
    meta["ensayo"] = {
        "caja": b.save(folder / "ensayo.schem"),
        "ocupados": len(b.blocks),
        "pines": ports,
        "sondas": {n: [(x + 1, y, z) for x, y, z in p[n]] for n in OUTPUTS},
    }
    (folder / "pines.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(box, len(m.blocks))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--destino", type=Path, default=HERE)
    ap.add_argument("--inverso", action="store_true")
    ap.add_argument("--sin-compensar", action="store_true")
    a = ap.parse_args()
    generate(a.destino, a.inverso, not a.sin_compensar)
