import runpy

sprites = runpy.run_path(str(fuente / "preparar.py"))["sprites"]


def sprite(key, x, y, start=0, stop=None):
    return {
        (x + i, y + j)
        for j, row in enumerate(sprites[key].strip().splitlines()[start:stop])
        for i, v in enumerate(row)
        if v == "#" and 0 <= x + i < 64
    }


for t, raw in enumerate(frames):
    k, pos = divmod(t + 10, 73)
    x = 63 - pos
    jump = max(0, 29 - x)
    h = max(0, (jump * (34 - jump) + 12) // 32)
    feet = 4 if h else t & 2
    tri = sprite("cuerpo", 6, 16 - h) | sprite("patas", 6, 25 - h, feet, feet + 2)
    rock = sprite(("roca", "agujas", "cresta")[k % 3], x, 20)
    assert not (tri & rock), t
    pix = int.from_bytes(raw, "little")
    assert all((pix >> (y * 64 + i)) & 1 for i, y in tri | rock)
    assert all((pix >> (27 * 64 + i)) & 1 for i in range(64))
    visible = {
        (i, y) for y in range(7, 27) for i in range(64) if (pix >> (y * 64 + i)) & 1
    }
    assert visible == tri | rock | {(3, 8)} | {
        p for p in sprite("luna", 50, 2) if p[1] >= 7
    }, t
