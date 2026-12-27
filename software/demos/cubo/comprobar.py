assert frames[:46] == frames[45:] and len(set(frames)) == 45


# Recalcular los ocho vértices y comparar cada bit del framebuffer.
def project(v, z):
    return (1 if v >= 0 else -1) * ((32 * abs(v) + z // 2) // z)


def turn(a, b, k):
    a += b >> k
    b -= (a >> (k - 1)) - (a >> (3 * k - 1))
    a += b >> k
    return a, b


axes = [[7 * 65536 * int(i == j) for i in range(3)] for j in range(3)]
for frame in frames[:45]:
    for v in axes:
        x, z = turn(v[0], v[2], 4)
        y = v[1] - (z >> 5)
        z += (y >> 4) - (y >> 14)
        y -= z >> 5
        v[:] = x, y, z
    points = []
    for i in range(8):
        x, y, z = [
            sum((1 if i >> j & 1 else -1) * axes[j][k] for j in range(3))
            for k in range(3)
        ]
        z += 32 * 65536
        points.append((32 + project(x, z), 16 + project(y, z)))
    expected = 0
    for i, (x, y) in enumerate(points):
        assert 0 <= x < 64 and 0 <= y < 32
        for bit in (1, 2, 4):
            if not i & bit:
                continue
            x1, y1 = points[i ^ bit]
            dx, dy = x1 - x, y1 - y
            m = max(abs(dx), abs(dy))

            def delta(d, t):
                return (
                    (1 if d >= 0 else -1) * ((2 * t * abs(d) + m) // (2 * m))
                    if m
                    else 0
                )

            for t in range(m + 1):
                expected |= 1 << (64 * (y + delta(dy, t)) + x + delta(dx, t))
    assert frame == expected.to_bytes(256, "little")
