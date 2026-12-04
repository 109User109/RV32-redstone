#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if ! systemctl --user is-active --quiet rom256-mchprs.service; then
    systemd-run --user --collect --unit=rom256-mchprs --working-directory="$PWD" --property=Restart=on-failure "$PWD/mchprs"
fi
