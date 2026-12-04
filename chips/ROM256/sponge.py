"""Colocación reproducible para prototipos. Norte = -Z. Todo el cableado se deduce de la red."""

from pathlib import Path
import gzip, struct

DIR = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}


def nbt_string(s):
    b = s.encode()
    return struct.pack(">H", len(b)) + b


def tag(i, k, v):
    return bytes([i]) + nbt_string(k) + v


class Mundo:
    def __init__(self):
        self.blocks = {}

    def put(self, x, y, z, b):
        k = x, y, z
        old = self.blocks.get(k)
        if old not in (None, b):
            raise ValueError((k, old, b))
        self.blocks[k] = b

    def on(self, x, y, z, b):
        self.put(x, y - 1, z, "stone")
        self.put(x, y, z, b)

    def wire(self, x, y, z):
        self.on(x, y, z, "wire")

    def rep(self, x, y, z, to, delay=1):
        self.on(
            x,
            y,
            z,
            f"repeater[delay={delay},facing={OPP[to]},locked=false,powered=false]",
        )

    def save(self, path):
        w, h, l = (max(k[i] for k in self.blocks) + 1 for i in range(3))
        palette = {"minecraft:air": 0}
        data = bytearray(w * h * l)
        for (x, y, z), block in self.blocks.items():
            if block == "wire":
                side = {}
                for direction, (dx, dz) in DIR.items():
                    xx, zz = x + dx, z + dz
                    other = self.blocks.get((xx, y, zz), "")
                    connected = (
                        other == "wire" or "torch" in other or other.startswith("lever")
                    )
                    if other.startswith("repeater"):
                        connected = (
                            "facing=" + direction in other
                            or "facing=" + OPP[direction] in other
                        )
                    value = "side" if connected else "none"
                    if (
                        other in ("stone", "glass")
                        and self.blocks.get((xx, y + 1, zz)) == "wire"
                    ):
                        value = "up"
                    if (
                        other in ("", "glass")
                        and self.blocks.get((xx, y - 1, zz)) == "wire"
                    ):
                        value = "side"
                    side[direction] = value
                for a, b in [("north", "south"), ("east", "west")]:
                    perpendicular = (
                        ("east", "west") if a == "north" else ("north", "south")
                    )
                    if all(side[t] == "none" for t in perpendicular) and (
                        side[a] != "none" or side[b] != "none"
                    ):
                        if side[a] == "none":
                            side[a] = "side"
                        if side[b] == "none":
                            side[b] = "side"
                side["power"] = "0"
                block = (
                    "redstone_wire["
                    + ",".join(k + "=" + side[k] for k in sorted(side))
                    + "]"
                )
            name = "minecraft:" + block
            index = palette.setdefault(name, len(palette))
            if index >= 128:
                raise ValueError("ampliar a VarInt multibyte")
            data[x + w * z + w * l * y] = index
        i32 = lambda n: struct.pack(">i", n)
        payload = tag(3, "Version", i32(2)) + tag(3, "DataVersion", i32(3700))
        for key, val in [("Width", w), ("Height", h), ("Length", l)]:
            payload += tag(2, key, struct.pack(">h", val))
        payload += tag(11, "Offset", i32(3) + bytes(12)) + tag(
            3, "PaletteMax", i32(len(palette))
        )
        payload += tag(
            10,
            "Palette",
            b"".join(tag(3, n, i32(i)) for n, i in palette.items()) + b"\0",
        )
        payload += tag(7, "BlockData", i32(len(data)) + data)
        payload += b"".join(
            tag(9, n, b"\x0a" + i32(0)) for n in ("BlockEntities", "Entities")
        )
        Path(path).write_bytes(
            gzip.compress(tag(10, "Schematic", payload + b"\0"), mtime=0)
        )
        return [w, h, l]
