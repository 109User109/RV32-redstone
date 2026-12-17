"""Amplía la comprobación de cada punto lógico a sus cuatro lámparas físicas."""

from ADD.verificar import Bench as Base
from TILE.frente import lamps

NIBBLES = [
    sum(15 << (4 * i) for i in range(8) if v >> i & 1).to_bytes(4, "little")
    for v in range(256)
]


def expand(value, width):
    data = value.to_bytes((width + 7) // 8, "little")
    return int.from_bytes(b"".join(NIBBLES[b] for b in data), "little")


class Bench(Base):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.panels = {
            id(bus): lamps(bus)
            for key, bus in self.probes.items()
            if key.startswith("PIX")
            and len(bus) > 1
            and abs(bus[0][0] - bus[1][0]) == 2
        }

    def sample(self, points, label, target):
        if target is not None and id(points) in self.panels:
            target = expand(target, len(points))
            points = self.panels[id(points)]
        super().sample(points, label, target)


def preview(folder, points, value):
    """Dibuja cada lámpara leída. El mosaico conserva la escala 1:1 en X e Y."""
    xs = [x for x, _, _ in points]
    ys = [y for _, y, _ in points]
    left, top = max(xs), max(ys)
    w, h = left - min(xs) + 1, top - min(ys) + 1
    assert len(set(points)) == w * h
    assert all(value >> i & 15 in (0, 15) for i in range(0, len(points), 4))
    svg = [
        f"""<svg xmlns="http://www.w3.org/2000/svg" width="{8 * (w + 8)}" height="{8 * (h + 8)}" viewBox="-4 -4 {w + 8} {h + 8}">
<title>{folder.name} · {w} × {h} lámparas de la parcela guardada</title>
<defs>
<pattern id="off" width="1" height="1" patternUnits="userSpaceOnUse">
<rect width="1" height="1" fill="#24191b"/><rect x=".09" y=".09" width=".82" height=".82" fill="#3b2925"/>
<path fill="#4a342a" d="M.5 .05 .95 .5 .5 .95 .05 .5Z"/>
</pattern>
<pattern id="on" width="1" height="1" patternUnits="userSpaceOnUse">
<rect width="1" height="1" fill="#de8841"/><rect x=".06" y=".06" width=".88" height=".88" fill="#ffcb69"/>
<path fill="#fff4bc" d="M.5 0 1 .5 .5 1 0 .5Z"/>
</pattern>
</defs>
<rect x="-4" y="-4" width="{w + 8}" height="{h + 8}" fill="#167682"/>
<rect x="-3" y="-3" width="{w + 6}" height="{h + 6}" fill="#444b54"/>
<rect x="-2" y="-2" width="{w + 4}" height="{h + 4}" fill="#101318"/>
<rect width="{w}" height="{h}" fill="url(#off)"/>"""
    ]
    lit = "".join(
        f"M{left - x} {top - y}h1v1h-1Z"
        for i, (x, y, _) in enumerate(points)
        if value >> i & 1
    )
    svg.append(f'<path fill="url(#on)" d="{lit}"/>')
    (folder / "visor.svg").write_text("\n".join([*svg, "</svg>", ""]))
