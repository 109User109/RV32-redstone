#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
src="${XDG_CACHE_HOME:-$HOME/.cache}/rom256/mchprs-0.5.2"
if [[ ! -d "$src/.git" ]]; then
    mkdir -p "$(dirname "$src")"
    git clone --depth 1 --branch v0.5.2 https://github.com/MCHPR/MCHPRS.git "$src"
fi
test "$(git -C "$src" rev-parse HEAD)" = 3b166ec6de939add573ac0d409005ddd7bba41b2
mkdir -p "$src/crates/rilc/examples"
cp motor.rs "$src/crates/rilc/examples/rom256.rs"
for crate in redstone save_data; do
    if ! grep -q "^mchprs_${crate} = " "$src/crates/rilc/Cargo.toml"; then
        printf 'mchprs_%s = { path = "../%s" }\n' "$crate" "$crate" >> "$src/crates/rilc/Cargo.toml"
    fi
done
cargo build --release --manifest-path "$src/Cargo.toml" -p rilc --example rom256
printf '%s\n' "$src/target/release/examples/rom256"
