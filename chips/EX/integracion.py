"""Enchufa las 96 líneas de RF e IMM a EX y prepara su panel de prueba."""

from collections import defaultdict
from cableado import Board
from REG.generar import LAMP, LEVER
from IMM.laboratorio import label_entities

ORIGEN_MUNDO = (1028, 8, 8)


def build(chip, pins, gap, macro, folder):
    dx, dz = gap
    m = Board()
    m.blocks = chip.blocks.copy()
    controls = defaultdict(list)
    probes = []
    sources = {}

    def lever(name, pt):
        m.on(*pt, LEVER)
        controls[name].append(pt)

    for name in ("RF", "IMM"):
        blocks, ports = macro(name)

        def place(pt):
            x, y, z = pt
            if name == "RF":
                return dx + 136 - z, y, dz - 136 + x
            return dx + 140 + x, y, dz - 45 + z

        for pt, block in blocks.items():
            if name == "RF" and "facing=" in block:
                for before, after in zip(
                    ("north", "east", "south", "west"),
                    ("east", "south", "west", "north"),
                ):
                    if "facing=" + before in block:
                        block = block.replace("facing=" + before, "facing=" + after)
                        break
            m.put(*place(pt), block)
        for port, points in ports.items():
            points = [place(p) for p in points]
            if port in ("A", "B", "I"):
                sources[port] = points
                for (x, y, z), target in zip(points, pins[port], strict=True):
                    assert target == (x, y, z + 2)
                    m.rep(x, y, z + 1, "south")
            else:
                direction = 1 if port == "IR" else -1
                for x, y, z in points:
                    lever(
                        "OP_IMM" if name == "IMM" and port == "OP" else port,
                        (x, y, z + direction),
                    )

    for port in ("PC", "OP", "F3", "ALT", "Y", "NPC"):
        for x, y, z in pins[port]:
            if port in ("Y", "NPC"):
                m.rep(x, y, z - 1, "north")
                controls[port].append((x, y, z - 2))
                m.put(x, y, z - 2, LAMP)
                probes.append((x, y, z))
            else:
                lever(port, (x, y, z - 1))

    def frame(path):
        return dict(
            caja=m.save(path),
            ocupados=len(m.blocks),
            pines=controls,
            sondas=probes,
            salidas_vecinos=sources,
        )

    fixture = frame(folder / "integracion.schem")
    # JAL x1,+12 con PC 0x40. El jugador puede cambiar PC[2] a mano.
    initial = {"IR": 0x00C000EF, "PC": 0x40, "OP": 5, "OP_IMM": 5}
    for port, value in initial.items():
        for i, point in enumerate(controls[port]):
            if value >> i & 1:
                m.blocks[point] = LEVER.replace("powered=false", "powered=true")
    signs = []
    for port in ("Y", "NPC"):
        for i, (x, y, z) in enumerate(controls[port]):
            if i % 4 == 0:
                m.put(x, y + 1, z, "oak_sign[rotation=8,waterlogged=false]")
                signs.append(((x, y + 1, z), [f"{port}[{i}]", "", "", ""]))
    x, y, z = controls["PC"][2]
    for xx in range(x - 10, x + 13):
        for zz in range(z - 6, z):
            m.put(xx, y - 1, zz, "blue_concrete")
    for xx, lines in (
        (x, ["PC[2] +4", "JAL x1,+12", "Y = enlace", "NPC = destino"]),
        (x + 8, ["PC inicial 40", "Y 44 / NPC 4C", "Con PC[2]", "Y 48 / NPC 50"]),
    ):
        m.put(xx, y, z - 3, "oak_sign[rotation=8,waterlogged=false]")
        signs.append(((xx, y, z - 3), lines))
    path = folder / "laboratorio.schem"
    lab = frame(path)
    label_entities(path, signs)
    lab.update(origen_mundial=ORIGEN_MUNDO, inicial=initial)
    return fixture, lab
