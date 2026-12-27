from pathlib import Path

rows = Path("logo.txt").read_text().splitlines()
assert len(rows) == 11 and all(len(r) == 25 and set(r) <= {".", "#"} for r in rows)
Path("logo.h").write_text(
    "static const unsigned logo[] = {\n"
    + "".join(
        f"    0x{int(r[::-1].replace('.', '0').replace('#', '1'), 2):08x}u,\n"
        for r in rows
    )
    + "};\n"
)
