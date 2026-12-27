"""Genera tipografía y rotaciones de Pulso para la ROM de 1 KiB."""

TITLE = [
    "11111 1111 11111 11110 111 0111",
    "00100 1000 00100 10001 010 1000",
    "00100 1000 00100 10001 010 1000",
    "00100 1110 00100 11110 010 0110",
    "00100 1000 00100 10100 010 0001",
    "00100 1000 00100 10010 010 0001",
    "00100 1111 00100 10001 111 1110",
]
# Cada grupo de nueve bits representa una fila, desde arriba hacia abajo.
SHAPES = [
    "111/010",
    "010/111/010",
    "11/11",
    "100/111/001",
    "100/111",
    "111",
    "011/110",
    "101/111",
]


def rotate(cells):
    pts = [(-y, x) for x, y in cells]
    left = min(x for x, y in pts)
    bottom = max(y for x, y in pts)
    return [(x - left, y - bottom + 2) for x, y in pts]


def generate():
    out = [".balign 4", "titulo:"]
    for line in TITLE:
        assert len(line) == 31
        out.append(f"    .word 0x{int(line[::-1].replace(' ', '0'), 2) << 1:08x}")
    out.append("formas:")
    rotations = []
    for shape in SHAPES:
        rows = shape.split("/")
        cells = [
            (x, y + 3 - len(rows))
            for y, row in enumerate(rows)
            for x, c in enumerate(row)
            if c == "1"
        ]
        masks = []
        for _ in range(4):
            masks.append(sum(7 << (x * 3 + y * 9) for x, y in cells))
            cells = rotate(cells)
        rotations.append(masks)
    # Los ocho primeros índices son las orientaciones de aparición.
    # Guardar el sucesor en los cinco bits libres elimina rotaciones repetidas.
    unique = list(dict.fromkeys(m for group in zip(*rotations) for m in group))
    assert len(unique) <= 32
    table = {}
    for group in rotations:
        for m, nxt in zip(group, group[1:] + group[:1]):
            word = m | (unique.index(nxt) << 27)
            stored = table.setdefault(m, word)
            assert stored == word
    for m in unique:
        out.append(f"    .word 0x{table[m]:08x}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(generate(), end="")
