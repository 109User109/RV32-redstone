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
    phase = (t - 12) % 60
    h = max(0, (phase * (36 - phase) + 16) // 32)
    feet = 6 if h else 3 if t & 4 else 0
    dino = sprite("cuerpo", 6, 12 - h) | sprite("patas", 6, 24 - h, feet, feet + 3)
    cactus = set()
    for k in range(5):
        cactus |= sprite(
            ("saguaro", "par", "alto", "grupo")[k % 4], 41 + 60 * k - t, 19
        )
    assert not (dino & cactus), t
    terreno = {(x, 27) for x in range(64)}
    terreno |= {(x, 29) for x in range(64) if (x + t) % 16 in (9, 10)}
    terreno |= {(x, 30) for x in range(64) if (x + t) % 16 == 14}
    pix = int.from_bytes(raw, "little")
    assert pix == sum(1 << (64 * y + x) for x, y in dino | cactus | terreno), t
