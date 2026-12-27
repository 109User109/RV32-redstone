# A 32-bit RISC-V computer built with Minecraft redstone

[Guía en español](LEEME.md) · [Hardware and memory map](placa/CONTRATO.md) · [Project status](ESTADO-PROYECTO.md)

This repository contains the redstone circuits, schematics, MCHPRS plots, software and tests for a programmable RV32I computer. OpenAI Codex designed the circuits and wrote the generators and programs under the project owner's direction.

The Snake build uses 2,209,248 blocks. Its 940-byte program reads the controller, checks for collisions and updates the screen. The other games use the same processor with different ROM contents.

## Try a game

Use Minecraft Java Edition 1.20.4 with the included [MCHPRS 0.5.2 server](chips/ROM256/servidor). The executable targets x86-64 Linux. The launcher uses Bash and systemd user services. Run these commands from the repository root in a working copy, since MCHPRS writes to its world when you play.

```sh
chips/ROM256/servidor/iniciar.sh
```

Connect to `127.0.0.1:25565`. Teleport to one of the plots below and face south (+Z). If you cannot see the whole screen, try a view distance of 16 chunks.

| Plot | Program and controls | Teleport | First move after RUN |
|---|---|---|---|
| 25 | [Snake](chips/SNAKE/ESTADO.md) | `/tp 13056 79 9.5` | Use the direction levers. A restarts. |
| 26 | [Nexo](chips/NEXO/ESTADO.md) | `/tp 13563 79 9.5` | A starts a game. B starts the demo. |
| 28 | [Pulso](chips/PULSO/ESTADO.md) | `/tp 14587 79 9.5` | A starts a game. Up rotates, Down drops. |
| 29 | [Pong](chips/PONG/ESTADO.md) | `/tp 15098 79 9.5` | A plays against the CPU, B selects two players, Start runs a demo. |

1. Inside the plot, enter `/rp compile --io-only` with RUN off. If Redpiler already shows **Running** and **io only**, skip compilation.
2. Wait for both indicators before entering `/rtps 50000`. This requests 50,000 redstone ticks per second. Actual throughput depends on the host.
3. Switch on RUN. Each change of a control lever counts as one input. Wait for the program to read it before flipping the same lever again.
4. To pause, switch off RUN. To shut down the bundled service, use `systemctl --user stop rom256-mchprs.service`.

The saved plots are MCHPRS files. Individual modules and game boards are also available as Sponge schematics in [chips](chips). [Volea](chips/VOLEA) is an alternate paddle game for the same board as Pong. The [C graphing program](chips/GRAFICA/ESTADO.md) is available separately from the Snake plot.

## Hardware

| Component | Installed in the game builds |
|---|---|
| CPU | RV32I, 32 registers, 32-bit bus, little-endian |
| Instruction timing | Fetch, execute and commit, 864 redstone ticks each |
| Program ROM | 1 KiB, 256 words |
| Data RAM | 256 bytes |
| Video memory | 256 bytes at `0x20000` |
| Screen | 64 × 32 monochrome pixels, each made of 2 × 2 lamps |
| Controller | Eight lever inputs at `0x30000` |
| Dimensions | 455 × 362 × 504 blocks, X × Y × Z |

The [16 KiB ROM](chips/ROM/ESTADO.md) and [8 KiB RAM](chips/RAM/ESTADO.md) are separate expansion builds. The programs above use the smaller memory configuration. One straight step in Snake takes 75,168 redstone ticks, about 1.5 seconds at a sustained 50,000 ticks per second.

## Build and test

Use Python 3.10 or later for the logic tests. The assembly and C programs use Clang with the RISC-V target, LLD and LLVM tools. Each game's guide links to its ROM source and MCHPRS test procedure. Rebuilding the MCHPRS test engine requires Git, Rust and Cargo.

```sh
python3 pruebas/logica.py
out=$(mktemp -d)
software/compilar-snake.sh "$out"
cmp "$out/snake.bin" chips/SNAKE/snake.bin
```

The [additional C programs](software/demos/README.md) include a rotating wireframe cube, a DVD logo and two dinosaur demos. They were tested with Unicorn under the same RV32I memory limits. Their source code, binaries and checks are included.
