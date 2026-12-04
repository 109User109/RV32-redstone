#!/bin/sh
set -eu
cd "$(dirname "$0")"
tool=${CROSS:-riscv64-unknown-elf-}
"${tool}gcc" -march=rv32i -mabi=ilp32 -Os -ffreestanding -fno-builtin -fno-pic -fno-pie -mno-relax -msmall-data-limit=0 -nostdlib -nostartfiles -Wl,--no-relax -Wl,--build-id=none -T mapa.ld inicio.S grafica.c -lgcc -o grafica.elf
"${tool}objcopy" -O binary grafica.elf grafica.bin
