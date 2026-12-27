# Small C programs for RV32I

These demos use the [startup code](../inicio.S), [linker script](../mapa.ld) and memory limits of the game board. The tests execute the machine code in Unicorn. No Minecraft plot is required to run the tests.

| Program | ROM | What the test checks |
|---|---:|---|
| [Cube](cubo/cubo.c) | 932 bytes | Two rotations, perspective projection and the twelve edges of the cube |
| [DVD](dvd/dvd.c) | 400 bytes | 120 positions, including a hit in the top right corner |
| [Dino](dino/carrera.c) | 956 bytes | Four jumps over cacti in 240 updates |
| [Triceratops](triceratops/carrera.c) | 976 bytes | Three jumps over rocks in 240 updates |

From the repository root, use Bash, Python 3.10+, Clang with the RISC-V target, LLD, llvm-objcopy and llvm-nm. The test script also needs the Python package `unicorn`.

```sh
software/demos/compilar.sh
uv run --no-project --with unicorn==2.1.4 python software/demos/verificar.py
```

If Unicorn is already installed, use `python3 software/demos/verificar.py`. Both scripts accept the same optional output directory. They default to `software/demos/build` and leave the reference binaries untouched. Compiler versions can produce different machine code. The test reports whether each binary matches the published one and separately checks its behavior.

At the `listo` instruction, the test reads the 256 bytes at `0x20000`. The display stores eight pixels per byte, least significant bit first. Each row uses eight bytes. The test also checks alignment and address ranges for ROM, RAM and video memory.
