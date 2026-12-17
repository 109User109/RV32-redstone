"""Visor de la parcela 17. Dos mandos escriben los ojos del robot en VRAM."""

import json

from generar import HERE, LAMP, LEVER, Panel, macro, run  # isort: split

from IMM.laboratorio import label_entities

ORIGIN = (2, 8, 176)
WORLD = (8708, 8, 4)
EYES = (range(9, 13), range(19, 23))
BUTTON = "stone_button[face=floor,facing=north,powered=false]"


def display():
    path = HERE / "pines.json"
    meta = json.loads(path.read_text())
    assert meta["caja"] == [257, 138, 161]
    cells, source = macro("VIDEO")
    m = Panel()

    def move(p):
        return tuple(a + b for a, b in zip(p, ORIGIN, strict=True))

    for pt, b in cells.items():
        m.put(*move(pt), b)
    probes = {k: list(map(move, v)) for k, v in source.items()}
    probes["PIX"] = list(map(move, meta["ensayo"]["sondas"]["PIX"]))
    pins = {}
    for key, ports in probes.items():
        if key in ("PIX", "CLK"):
            continue
        pins[key] = []
        for i, (x, y, z) in enumerate(ports):
            if key == "WD" and any(i in group for group in EYES):
                run(m, x, y, 340, 337)
                m.rep(x, y, 342, "north")
                z = 342
            pins[key].append((x, y, z + 1))
            m.on(x, y, z + 1, LAMP if key == "Q" else LEVER)

    # Los ocho repetidores traseros pueden activar cada bit por separado.
    # Desde el balcón se inyecta una máscara de cuatro bits por ojo.
    pins["OJOS"] = []
    for x, group in [(131, EYES[0]), (127, EYES[1]), (129, None)]:
        clk = group is None
        y = 5 if clk else 1
        m.shade = "red_concrete" if clk else "cyan_concrete"
        point = (x, 81, 7)
        if clk:
            pins["CLK"] = [point]
        else:
            pins["OJOS"].append(point)
        m.on(*point, BUTTON if clk else LEVER)
        m.rep(x, 81, 8, "south")
        m.shaft(x, y, 9, 81, False)
        z = 346 if clk else 343
        run(m, x, y, 10, z - 1)
        m.wire(x, y, z)
        if clk:
            assert probes["CLK"] == [(121, 31, 336)]
            m.line((128, y, z), (122, y, z), [0, 6])
            m.shaft(121, y, z, 29, True)
            m.rep(121, 29, 345, "north")
            m.shade = "stone"
            for k in range(3):
                m.put(121, 28 + k, 344 - k, "stone")
                m.put(121, 29 + k, 344 - k, "wire")
            run(m, 121, 31, 341, 337)
        else:
            taps = [probes["WD"][i][0] for i in group]
            m.rail(y, z, x, min([x, *taps]), max([x, *taps]), taps)
            for tx in taps:
                m.rep(tx, y, 342, "north")
                m.shaft(tx, y, 341, 13, True)

    for x in range(260):
        for y in range(14, 146):
            if 2 <= x < 258 and 16 <= y < 144:
                continue
            edge = x in (0, 259) or y in (14, 145)
            color = "cyan_concrete" if edge else "gray_concrete"
            if edge and x % 64 in (1, 2):
                color = "yellow_concrete"
            m.put(x, y, 176, color)
    for x in (3, 256):
        for y in range(14):
            for z in range(176, 180):
                m.put(x, y, z, "gray_concrete")
    for z in range(11, 337):
        for x in range(125, 134):
            edge = x in (125, 133)
            m.put(x, 7, z, "cyan_concrete" if edge else "gray_concrete")
            if edge:
                for y in range(7):
                    m.put(x, y, z, "gray_concrete")
    for x in range(113, 146):
        for z in range(1, 9):
            if (x, 80, z) in m.blocks:
                continue
            edge = x in (113, 145) or z in (1, 8)
            m.put(x, 80, z, "cyan_concrete" if edge else "light_gray_concrete")
    for x in (114, 144):
        for y in range(80):
            m.put(x, y, 4, "gray_concrete")
    signs = []
    for x, lines in [
        (133, ["OJO IZQUIERDO", "Bits 9 a 12", "Palanca", "↓"]),
        (125, ["OJO DERECHO", "Bits 19 a 22", "Palanca", "↓"]),
        (130, ["GUARDAR", "Elegir ojos", "Esperar 1 s", "Pulsar boton"]),
    ]:
        pt = (x, 81, 8)
        m.put(*pt, "oak_sign[rotation=8,waterlogged=false]")
        signs.append((pt, lines))
    out = HERE / "laboratorio.schem"
    meta["laboratorio"] = {
        "origen_mundial": WORLD,
        "origen_video": ORIGIN,
        "caja": m.save(out),
        "ocupados": len(m.blocks),
        "pines": pins,
        "sondas": probes,
    }
    label_entities(out, signs)
    path.write_text(json.dumps(meta, indent=2) + "\n")
    print(meta["laboratorio"]["caja"], len(m.blocks))


if __name__ == "__main__":
    display()
