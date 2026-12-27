logo = sum(
    1 << (64 * y + x)
    for y, row in enumerate((fuente / "logo.txt").read_text().splitlines())
    for x, v in enumerate(row)
    if v == "#"
)
corners = []
for n, frame in enumerate(frames):
    x = 39 - abs((16 + n) % 78 - 39)
    y = 21 - abs((17 - n) % 42 - 21)
    assert int.from_bytes(frame, "little") == logo << (64 * y + x), n
    if x in (0, 39) and y in (0, 21):
        corners.append((n, x, y))
assert corners == [(101, 39, 0)]
