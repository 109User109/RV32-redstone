#!/bin/sh
set -eu
dir=$(dirname "$0")
out=${1:-"$dir/../chips/SNAKE"}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'if test -f "$tmp/snake.elf"; then unlink "$tmp/snake.elf"; fi; rmdir "$tmp"' EXIT
clang --target=riscv32-unknown-elf -fuse-ld=lld -march=rv32i -mabi=ilp32 \
    -mno-relax -nostdlib -Wl,--no-relax -Wl,--build-id=none -Wl,--image-base=0 -Wl,-Ttext=0 \
    -Wl,-e,_start "$dir/snake.S" -o "$tmp/snake.elf"
llvm-size "$tmp/snake.elf"
llvm-nm "$tmp/snake.elf" | grep ' T '
llvm-objcopy -O binary "$tmp/snake.elf" "$out/snake.bin"
chmod 644 "$out/snake.bin"
test "$(wc -c < "$out/snake.bin")" -le 1024
