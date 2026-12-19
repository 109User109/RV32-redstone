#!/bin/sh
# Genera las dos ROM para el perfil inicio sin tocar los binarios de juegos.
set -eu
dir=$(dirname "$0")
out=${1:-"$dir/../chips/GRAFICA"}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for name in grafica grafica_filas; do
    opt=-Os
    if [ "$name" = grafica_filas ]; then opt=-O3; fi
    clang --target=riscv32-unknown-elf -fuse-ld=lld -march=rv32i -mabi=ilp32 "$opt" \
        -ffreestanding -fno-builtin -mno-relax -msmall-data-limit=0 -nostdlib \
        -Wl,--no-relax -Wl,--build-id=none -Wl,--defsym=__inicio=1 \
        -T "$dir/mapa.ld" "$dir/inicio.S" "$dir/$name.c" -o "$tmp/$name.elf"
    llvm-size "$tmp/$name.elf"
    llvm-objcopy -O binary "$tmp/$name.elf" "$out/$name.bin"
    chmod 644 "$out/$name.bin"
done
