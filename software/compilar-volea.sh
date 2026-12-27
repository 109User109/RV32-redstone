#!/bin/sh
set -eu
dir=$(dirname "$0")
out=${1:-"$dir/../chips/VOLEA"}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'if test -f "$tmp/volea.elf"; then unlink "$tmp/volea.elf"; fi; rmdir "$tmp"' EXIT
clang --target=riscv32-unknown-elf -fuse-ld=lld -march=rv32i -mabi=ilp32 \
    -mno-relax -nostdlib -Wl,--no-relax -Wl,--build-id=none -Wl,--image-base=0 -Wl,-Ttext=0 \
    -Wl,-e,_start "$dir/volea.S" -o "$tmp/volea.elf"
llvm-size "$tmp/volea.elf"
llvm-nm "$tmp/volea.elf" | grep ' T '
llvm-objcopy -O binary "$tmp/volea.elf" "$out/volea.bin"
chmod 644 "$out/volea.bin"
test "$(wc -c < "$out/volea.bin")" -le 1024
