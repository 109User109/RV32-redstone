#!/bin/sh
set -eu
dir=$(dirname "$0")
out=${1:-"$dir/../chips/PULSO"}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'if test -f "$tmp/pulso.elf"; then unlink "$tmp/pulso.elf"; fi; rm -f "$tmp/arte.inc"; rmdir "$tmp"' EXIT
python3 "$dir/../chips/PULSO/arte.py" > "$tmp/arte.inc"
clang -I "$tmp" --target=riscv32-unknown-elf -fuse-ld=lld -march=rv32i -mabi=ilp32 \
    -mno-relax -nostdlib -Wl,--no-relax -Wl,--build-id=none -Wl,--image-base=0 -Wl,-Ttext=0 \
    -Wl,-e,_start "$dir/pulso.S" -o "$tmp/pulso.elf"
llvm-size "$tmp/pulso.elf"
llvm-nm "$tmp/pulso.elf" | grep ' T '
llvm-objcopy -O binary "$tmp/pulso.elf" "$out/pulso.bin"
chmod 644 "$out/pulso.bin"
test "$(wc -c < "$out/pulso.bin")" -le 1024
