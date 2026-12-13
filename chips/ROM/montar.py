"""Sustituye el banco de la placa MAP y conecta ADDR[2:K+2] al cartucho."""

import json
import sys
from pathlib import Path

from generar import HERE  # isort: split

from MAP.montar import build


def save(folder):
    m, meta = build(folder)
    info = json.loads((folder / "pines.json").read_text())
    meta.update(
        caja=m.save(folder / "integracion.schem"),
        ocupados=len(m.blocks),
        bancos_rom=info["bancos"],
        transformacion_ROM="(z,y,x)",
    )
    info["integracion"] = meta
    (folder / "pines.json").write_text(json.dumps(info, indent=2) + "\n")
    print(folder, meta["caja"], meta["ocupados"], meta["piezas"])


if __name__ == "__main__":
    save(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
