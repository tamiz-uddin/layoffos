#!/usr/bin/env bash
# Builds the Layoff OS ISO. Runs on the host; the actual build happens
# inside the persistent Arch Linux container (layoffos-build).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work out
docker exec layoffos-build bash -c "
    set -e
    pacman -Syu --noconfirm archiso
    cd /work
    rm -rf /work/work /work/out
    mkdir -p /work/work /work/out
    mkarchiso -v -w /work/work -o /work/out /work/profile
"
echo "ISO built:"
ls -lh out/*.iso
