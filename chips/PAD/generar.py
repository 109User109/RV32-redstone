"""Mando de ocho palancas con conector alineado con MAP.KEYS."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "EX")]
from cableado import Board  # isort: split

from EX.generar import macro
from IMM.laboratorio import label_entities
from REG.generar import LAMP

TITLES = ["IZQUIERDA", "DERECHA", "ARRIBA", "ABAJO", "A", "B", "START", "SELECT"]
COLORS = ["cyan", "cyan", "cyan", "cyan", "lime", "orange", "yellow", "purple"]
SIGN = "oak_sign[rotation=8,waterlogged=false]"
SWITCH = "lever[face=wall,facing=north,powered=false]"


def pad(compact):
    m = Board()
    pins = {"BOTONES": [], "KEYS": []}
    signs = []
    end = 8 if compact else 2
    for i, title in enumerate(TITLES):
        m.shade = COLORS[i] + "_concrete"
        dest = 14 - 2 * i
        x = dest if not compact else (11 - i if i < 4 else 10 - i)
        m.put(x, 1, 0, SWITCH)
        m.put(x, 1, 1, m.shade)
        m.put(x, 2, 1, SIGN)
        signs.append(((x, 2, 1), [title, f"Bit {i}", f"0x{1 << i:02X}", "↓"]))
        pins["BOTONES"].append((x, 1, 0))
        pins["KEYS"].append((dest, 1, end))
        # Los dos haces se abren en espejo. Los repetidores aíslan las
        # pistas contiguas en la parte de paso uno.
        turn = 3 + 2 * min(i, 7 - i)
        for z in range(2, end + 1):
            if x == dest and compact and z == 3:
                # Un polvo sustituye a un repetidor en los dos carriles rectos.
                m.wire(x, 1, z)
            elif x != dest and z == turn:
                m.line((x, 1, z), (dest, 1, z))
            else:
                m.rep(x if z < turn else dest, 1, z, "south")
    return m, pins, signs


def save(m, folder, name, signs):
    out = folder / f"{name}.schem"
    box = m.save(out)
    label_entities(out, signs)
    return {"caja": box, "ocupados": len(m.blocks)}


def integrate(folder, padboard, pins, signs):
    # Sustituir las ocho palancas de ensayo de MAP por el bus de PAD.
    data = json.loads((HERE.parent / "MAP/pines.json").read_text())["ensayo"]
    cells, _ = macro("MAP", "ensayo")
    m = Board()
    m.blocks = cells
    keys = data["pines"].pop("KEYS")
    for x, y, z in keys:
        assert m.blocks[x, y, z].startswith("lever")
        del m.blocks[x, y, z]
        del m.blocks[x, y - 1, z]
    last = pins["KEYS"][0][2]

    def tr(p):
        x, y, z = p
        return 158 - x, 8 + y, 184 + last - z

    for p, b in padboard.blocks.items():
        if "facing=" in b:
            b = (
                b.replace("facing=north", "facing=tmp")
                .replace("facing=south", "facing=north")
                .replace("facing=tmp", "facing=south")
            )
        m.put(*tr(p), b.replace("rotation=8", "rotation=0"))
    data["sondas"]["KEYS"] = list(map(tr, pins["KEYS"]))
    assert data["sondas"]["KEYS"] == list(map(tuple, keys))
    data["pines"]["BOTONES"] = list(map(tr, pins["BOTONES"]))
    data["origen_pad"] = [144, 8, 184]
    data["giro_y"] = 180
    data.update(save(m, folder, "integracion", [(tr(p), s) for p, s in signs]))
    return data


def generate(folder, compact):
    folder.mkdir(parents=True, exist_ok=True)
    m, pins, signs = pad(compact)
    data = {
        "revision": 1,
        "ancho": 8,
        "origen": [0, 0, 0],
        "orden": TITLES,
        "pines": pins,
        "sentidos": {"BOTONES": "jugador al norte", "KEYS": "+Z"},
        "paso_mandos": 1 if compact else 2,
        **save(m, folder, "PAD", signs),
    }
    data["paso_con_aire"] = [n + 1 for n in data["caja"]]
    data["integracion"] = integrate(folder, m, pins, signs)
    lamps = []
    for x, y, z in pins["KEYS"]:
        lamps.append((x, y, z + 1))
        m.put(x, y, z + 1, LAMP)
    data["ensayo"] = {
        "pines": {"BOTONES": pins["BOTONES"], "KEYS": lamps},
        "sondas": {"KEYS": pins["KEYS"]},
        **save(m, folder, "ensayo", signs),
    }
    (folder / "pines.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    )
    for d in (data, data["ensayo"], data["integracion"]):
        print(d["caja"], d["ocupados"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--destino", type=Path, default=HERE)
    p.add_argument("--paso", type=int, choices=[1, 2], default=1)
    a = p.parse_args()
    generate(a.destino, a.paso == 1)
