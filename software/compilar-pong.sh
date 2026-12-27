#!/bin/sh
set -eu
dir=$(dirname "$0")
out=${1:-"$dir/../chips/PONG"}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'if test -f "$tmp/pong.elf"; then unlink "$tmp/pong.elf"; fi; rmdir "$tmp"' EXIT
clang --target=riscv32-unknown-elf -fuse-ld=lld -march=rv32i -mabi=ilp32 \
    -mno-relax -nostdlib -Wl,--no-relax -Wl,--build-id=none -Wl,--image-base=0 -Wl,-Ttext=0 \
    -Wl,-e,_start "$dir/pong.S" -o "$tmp/pong.elf"
llvm-size "$tmp/pong.elf"
llvm-nm "$tmp/pong.elf" | grep ' T '
llvm-objcopy -O binary "$tmp/pong.elf" "$out/pong.bin"
chmod 644 "$out/pong.bin"
test "$(wc -c < "$out/pong.bin")" -le 1024
