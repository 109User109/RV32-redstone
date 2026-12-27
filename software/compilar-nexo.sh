#!/bin/sh
set -eu
dir=$(dirname "$0")
out=${1:-"$dir/../chips/NEXO"}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'if test -f "$tmp/nexo.elf"; then unlink "$tmp/nexo.elf"; fi; rmdir "$tmp"' EXIT
clang --target=riscv32-unknown-elf -fuse-ld=lld -march=rv32i -mabi=ilp32 \
    -mno-relax -nostdlib -Wl,--no-relax -Wl,--build-id=none -Wl,--image-base=0 -Wl,-Ttext=0 \
    -Wl,-e,_start "$dir/nexo.S" -o "$tmp/nexo.elf"
llvm-size "$tmp/nexo.elf"
llvm-nm "$tmp/nexo.elf" | grep ' T '
llvm-objcopy -O binary "$tmp/nexo.elf" "$out/nexo.bin"
chmod 644 "$out/nexo.bin"
test "$(wc -c < "$out/nexo.bin")" -le 1024
