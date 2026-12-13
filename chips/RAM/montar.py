"""Placa de memoria de juegos con cartucho de 16 KiB, MAP, CTRL y LANE."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from MAP.montar import build


def save(folder):
    rom = HERE.parent / "ROM" / "juegos"
    m, meta = build(rom, folder)
    path = folder / "pines.json"
    info = json.loads(path.read_text())
    meta.update(
        caja=m.save(folder / "integracion.schem"),
        ocupados=len(m.blocks),
        bancos_rom=json.loads((rom / "pines.json").read_text())["bancos"],
        transformaciones={
            name: "(z,y,x)" if name == "ROM" else "(x,y,z)" for name in meta["origenes"]
        },
        pila=0x10000 + info["bytes"],
        bancos_ram=info["bancos"],
    )
    assert all(a <= b for a, b in zip(meta["caja"], (508, 376, 508)))
    info["integracion"] = meta
    path.write_text(json.dumps(info, indent=2) + "\n")
    print(meta["caja"], meta["ocupados"], meta["piezas"])


if __name__ == "__main__":
    save(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
