"""Visor frontal de dos paneles. Dos palancas gobiernan los píxeles de la unión."""

import json

from generar import HERE, LAMP, LEVER, Panel  # isort: split

from EX.generar import macro
from IMM.laboratorio import label_entities

BUTTON = "stone_button[face=floor,facing=north,powered=false]"
WORLD = (8196, 8, 4)
ORIGIN = (2, 12, 104)


def display():
    path = HERE / "pines.json"
    meta = json.loads(path.read_text())
    if meta["paso_pixel"] != [4, 4]:
        raise ValueError("El visor usa la pareja con paso de cuatro bloques.")
    blocks, _ = macro("TILE", "pareja")
    m = Panel()

    def move(pt):
        return tuple(a + b for a, b in zip(pt, ORIGIN, strict=True))

    for pt, block in blocks.items():
        m.put(*move(pt), block)
    source = meta["pareja"]
    probes = {name: list(map(move, bus)) for name, bus in source["pines"].items()}
    probes["PIX"] = list(map(move, [pt for row in source["frente"] for pt in row]))
    pins = {}
    for name, bus in source["pines"].items():
        pins[name] = []
        for i, pt in enumerate(bus):
            x, y, z = move(pt)
            if name == "CLK" or (name == "WD" and i in (15, 16)):
                pins[name].append(None)
                continue
            pins[name].append((x, y, z + 1))
            m.on(x, y, z + 1, LAMP if name == "Q" else LEVER)
    # Tres líneas en un canal bajo la pantalla. La del botón cruza las de datos.
    for x in (63, 65, 67):
        step = x == 65
        y = 5 if step else 1
        m.shade = "red_concrete" if step else "cyan_concrete"
        point = (x, 25, 7)
        if step:
            pins["CLK"] = [point]
        else:
            i = 15 if x == 67 else 16
            assert probes["WD"][i] == (x, 13, 169)
            pins["WD"][i] = point
        m.on(*point, BUTTON if step else LEVER)
        m.rep(x, 25, 8, "south")
        m.shaft(x, y, 9, 25, False)
        last = 178 if step else 180
        m.route(x, y, 10, last, [*range(10, last, 13), last])
        if not step:
            m.shaft(x, y, 181, 13, True)
            m.route(x, 13, 180, 170, [180, 170])
        else:
            assert probes["CLK"] == [(57, 23, 169)]
            m.wire(x, 5, 179)
            m.line((64, 5, 179), (58, 5, 179), [0, 6])
            m.shaft(57, 5, 179, 21, True)
            m.rep(57, 21, 178, "north")
            for d in range(4):
                m.wire(57, 21 + min(d, 2), 177 - d)
            m.route(57, 23, 173, 170, [173, 170])
    for x in range(132):
        for y in range(10, 46):
            if 2 <= x < 130 and 12 <= y < 44:
                continue
            edge = x in (0, 131) or y in (10, 45)
            shade = "cyan_concrete" if edge else "gray_concrete"
            if edge and y in (10, 45) and x in (65, 66):
                shade = "yellow_concrete"
            m.put(x, y, 104, shade)
    for x in (3, 128):
        for y in range(10):
            for z in range(104, 108):
                m.put(x, y, z, "gray_concrete")
    # Corredor cerrado y balcón con espacio para ver la imagen entera.
    for z in range(11, 169):
        for x in range(61, 70):
            m.put(x, 7, z, "cyan_concrete" if x in (61, 69) else "gray_concrete")
        for x in (61, 69):
            for y in range(7):
                m.put(x, y, z, "gray_concrete")
    for x in range(55, 76):
        for z in range(1, 9):
            if (x, 24, z) not in m.blocks:
                edge = x in (55, 75) or z in (1, 8)
                m.put(x, 24, z, "cyan_concrete" if edge else "light_gray_concrete")
    for x in (56, 74):
        for y in range(24):
            m.put(x, y, 4, "gray_concrete")
    signs = []
    for x, lines in [
        (69, ["IZQUIERDA", "Bit 15", "Panel A", "Palanca"]),
        (61, ["DERECHA", "Bit 16", "Panel B", "Palanca"]),
        (66, ["GUARDAR", "Elegir luces", "Esperar 1 s", "Pulsar boton"]),
    ]:
        pt = (x, 25, 8)
        m.put(*pt, "oak_sign[rotation=8,waterlogged=false]")
        signs.append((pt, lines))
    out = HERE / "laboratorio.schem"
    meta["laboratorio"] = {
        "origen_mundial": WORLD,
        "origen_pareja": ORIGIN,
        "pines": pins,
        "sondas": probes,
        "caja": m.save(out),
        "ocupados": len(m.blocks),
    }
    label_entities(out, signs)
    path.write_text(json.dumps(meta, indent=2) + "\n")
    print(meta["laboratorio"]["caja"], len(m.blocks))


if __name__ == "__main__":
    display()
