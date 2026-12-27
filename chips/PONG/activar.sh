#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export NODE_PATH="${XDG_CACHE_HOME:-$HOME/.cache}/rom256/cliente/node_modules"
if ! systemctl --user is-active --quiet rv32-pong.service; then
    systemd-run --user --collect --unit=rv32-pong --setenv="NODE_PATH=$NODE_PATH" \
        --working-directory="$PWD" "$(command -v node)" "$PWD/cliente.cjs"
fi
