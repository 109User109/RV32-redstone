"""Banco ROM256, bus LSB primero. Coordenadas locales en bloques."""

import argparse
import json
from pathlib import Path
from sponge import Mundo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ADDRESS = [1 + 4 * i for i in range(8)]
DATA = [35 + 2 * i for i in range(32)]
LEVER = "lever[face=floor,facing=north,powered=false]"


def words(path):
    data = path.read_bytes()
    if len(data) > 1024:
        raise ValueError(f"{path}: la capacidad es 1024 bytes")
    padded = data.ljust(1024, b"\0")
    return [int.from_bytes(padded[i : i + 4], "little") for i in range(0, 1024, 4)]


def torch(m, x, y, z, facing):
    m.put(x, y, z, f"redstone_wall_torch[facing={facing},lit=true]")


def riser(m, y, z, layers, output):
    """Vidrio y polvo en escalera. Un repetidor regenera la señal cada dos pisos."""

    def dust(x, h):
        m.put(x, h - 1, z, "glass")
        m.put(x, h, z, "wire")

    if not output:
        m.rep(0, y, z, "east")
        m.wire(1, y, z)
    for layer in range(layers):
        h = y + 4 * layer
        dust(4, h)
        m.put(5, h, z, "stone")
        if layer % 2 == 0:
            if layer or not output:
                dust(2, h)
                m.rep(3, h, z, "east")
            if layer < layers - 1:
                m.put(5, h + 1, z, "wire")
                dust(4, h + 2)
                dust(3, h + 3)
        elif layer < layers - 1:
            for dy, x in enumerate((3, 2, 1), 1):
                dust(x, h + dy)
    if output:
        h = y + 4 * (layers - 1)
        for dy, x in enumerate((3, 2, 1), 1):
            dust(x, h + dy)
        m.rep(0, h + 3, z, "west")


def bank(values, lanes, address_lines=ADDRESS, data_lines=DATA):
    # ROM permite ampliar el decodificador compartiendo los colectores de Q.
    if len(values) != 1 << len(address_lines) or len(values) % lanes:
        raise ValueError("La capacidad debe coincidir con las líneas de dirección y los pisos")
    m = Mundo()
    layers = len(values) // lanes
    last = 10 + 2 * (lanes - 1)
    for z in address_lines:
        riser(m, 5, z, layers, False)
    for z in data_lines:
        riser(m, 1, z, layers, True)
    for layer in range(layers):
        y = 4 * layer
        for bit, z in enumerate(address_lines):
            # Señal directa e inversa. Los bits de piso usan solo una polaridad.
            choices = {((layer * lanes + j) >> bit) & 1 for j in range(lanes)}
            m.rep(6, y + 5, z, "east")
            m.put(7, y + 5, z, "stone")
            for polarity in sorted(choices):
                rail = z if polarity else z + 2
                if not polarity:
                    torch(m, 7, y + 5, z + 1, "south")
                    m.wire(7, y + 5, z + 2)
                m.rep(8, y + 5, rail, "east")
                for x in range(9, last + 1):
                    if x % 16 == 1:
                        m.rep(x, y + 5, rail, "east")
                    else:
                        m.wire(x, y + 5, rail)
        for z in data_lines:
            m.rep(6, y + 1, z, "west")
            for x in range(7, last + 2):
                if x % 16 == 0:
                    m.rep(x, y + 1, z, "west")
                else:
                    m.wire(x, y + 1, z)
        for lane in range(lanes):
            address = layer * lanes + lane
            x = 10 + 2 * lane
            for z in range(1, data_lines[-1] + 1):
                if z % 16 == 0:
                    m.rep(x, y + 3, z, "south")
                else:
                    m.wire(x, y + 3, z)
            for bit, z in enumerate(address_lines):
                rail = z if address >> bit & 1 else z + 2
                torch(m, x, y + 4, z + 1, "south" if rail == z else "north")
            for bit, z in enumerate(data_lines):
                if values[address] >> bit & 1:
                    torch(m, x + 1, y + 2, z, "east")
    return m


def layout(left, right, lanes):
    m = Mundo()
    extent = max(x for x, y, z in left.blocks)
    center = extent + 6
    yq = 4 + 4 * (256 // lanes - 1)

    def transfer(chip, sign):
        for (x, y, z), block in chip.blocks.items():
            if sign == -1:
                block = (
                    block.replace("east", "TMP")
                    .replace("west", "east")
                    .replace("TMP", "west")
                )
            m.put(center + sign * (6 + x), y, z, block)

    transfer(left, -1)
    transfer(right, 1)
    for z in ADDRESS:
        m.on(center, 5, z, LEVER)
        for sign in (-1, 1):
            for i in range(1, 6):
                m.wire(center + sign * i, 5, z)
    # Cada rama: Q_elegida = NOR(!Q, !habilitación).
    for sign in (-1, 1):
        out = "east" if sign == -1 else "west"
        for z in DATA:
            m.put(center + sign * 5, yq, z, "stone")
            torch(m, center + sign * 4, yq, z, out)
            m.wire(center + sign * 3, yq, z)
            torch(m, center + sign * 2, yq - 1, z, out)
            m.rep(center + sign, yq - 1, z, out)
            m.put(center, yq - 1, z, "redstone_lamp[lit=false]")
            torch(m, center + sign * 3, yq + 1, z, "west" if sign == -1 else "east")
        for z in range(DATA[0] - 3 + (sign == -1), DATA[-1] + 1):
            if z % 16 == 0:
                m.rep(center + sign * 2, yq + 2, z, "south")
            else:
                m.wire(center + sign * 2, yq + 2, z)
    zs = DATA[0] - 4
    m.on(center, yq + 2, zs, LEVER)
    m.wire(center + 1, yq + 2, zs)
    m.wire(center + 2, yq + 2, zs)
    # Palanca sobre su soporte: alimentar directamente el inversor mediante repetidor.
    m.rep(center - 1, yq + 2, zs, "west")
    m.put(center - 2, yq + 2, zs, "stone")
    # Inversor antes de la línea negativa.
    torch(m, center - 2, yq + 2, zs + 1, "south")
    return m, center, yq


def save_metadata(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--imagen", type=Path, default=ROOT / "pruebas/rom256.bin")
    p.add_argument("--vecino", type=Path, default=ROOT / "pruebas/rom256_b.bin")
    p.add_argument("--filas", type=int, choices=(8, 16, 32, 64, 128, 256), default=32)
    p.add_argument("--destino", type=Path, default=HERE)
    args = p.parse_args()
    out = args.destino
    out.mkdir(parents=True, exist_ok=True)
    a, b = words(args.imagen), words(args.vecino)
    m = bank(a, args.filas)
    size = m.save(out / "ROM256.schem")
    vecino = bank(b, args.filas)
    vecino.save(out / "ROM256_B.schem")
    pair, c, h = layout(m, vecino, args.filas)
    full = pair.save(out / "pareja.schem")
    pins = {f"A[{i}]": [0, 5, z] for i, z in enumerate(ADDRESS)}
    pins.update({f"Q[{i}]": [0, h, z] for i, z in enumerate(DATA)})
    save_metadata(
        out / "pines.json",
        dict(
            revision=1,
            origen=[0, 0, 0],
            caja=size,
            cara="oeste (-X) en todos los pines",
            entrada="A, flujo +X",
            salida="Q, flujo -X",
            filas_por_piso=args.filas,
            pines=pins,
            paso_aislado_con_dos_bloques_de_aire=[d + 2 for d in size],
            montaje=dict(
                paso_entre_cajas_en_X=size[0] + 11,
                hueco_entre_caras=11,
                enlaces=[
                    "Palanca A[i] -> A[i] de ambos bancos (0..7)",
                    "Palanca A[8] -> selector, 0 banco0, 1 banco1",
                    "Q[i] de ambos bancos -> selector i -> lámpara i (0..31)",
                ],
                banco0=dict(origen=[c - 6, 0, 0], transformacion="(-x,y,z)"),
                banco1=dict(origen=[c + 6, 0, 0], transformacion="(x,y,z)"),
                caja=full,
                palancas=[[c, 5, z] for z in ADDRESS] + [[c, h + 2, DATA[0] - 4]],
                lamparas=[[c, h - 1, z] for z in DATA],
            ),
            ocupados=dict(
                banco0=len(m.blocks), banco1=len(vecino.blocks), pareja=len(pair.blocks)
            ),
        ),
    )
    print(size, full, len(m.blocks), len(pair.blocks))


if __name__ == "__main__":
    main()
