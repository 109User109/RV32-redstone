#!/usr/bin/env bash
# Reconstruye las ROM en un directorio aparte. No modifica el mundo ni las ROM de referencia.
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
sw=$(cd "$base/.." && pwd)
out=${1:-"$base/build"}
mkdir -p "$out"
out=$(cd "$out" && pwd)
for demo in cubo dvd dino triceratops; do
    case "$demo" in
        cubo|dvd) prog=$demo ;;
        *) prog=carrera ;;
    esac
    src="$base/$demo"
    mkdir -p "$out/$demo"
    (
        cd "$out/$demo"
        if [[ -f "$src/logo.txt" ]]; then cp "$src/logo.txt" .; fi
        if [[ -f "$src/preparar.py" ]]; then python3 "$src/preparar.py"; fi
        clang --target=riscv32-unknown-elf -fuse-ld=lld -march=rv32i -mabi=ilp32 -Os \
            -ffreestanding -fno-builtin -mno-relax -msmall-data-limit=0 -nostdlib \
            -Wl,--no-relax -Wl,--build-id=none -Wl,--defsym=__inicio=1 \
            -I . -T "$sw/mapa.ld" "$sw/inicio.S" "$src/$prog.c" -o "$prog.elf"
        llvm-objcopy -O binary "$prog.elf" "$prog.bin"
        chmod 644 "$prog.bin"
        size=$(wc -c < "$prog.bin")
        test "$size" -le 1024
        echo "$demo: $size bytes"
    )
done
