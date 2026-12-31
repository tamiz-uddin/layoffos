#!/bin/sh
# Decide Lite mode before kwin_wayland starts on low-RAM / software-rendered systems.
# Sourced by startplasma-wayland: never call `set -e` or `exit` here.
if [ ! -s "${XDG_STATE_HOME:-$HOME/.local/state}/layoffos/performance" ]; then
    /usr/bin/layoffos-performance auto-pre >/dev/null 2>&1 || true
fi
