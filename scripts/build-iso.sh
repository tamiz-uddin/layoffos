#!/usr/bin/env bash
# Builds the Layoff OS ISO. Runs on the host; the actual build happens
# inside the persistent Arch Linux container (layoffos-build).
#
# When the repo signing key has been exported (packages/layoffos-keyring/
# layoffos.gpg), the ISO also gets layoffos-keyring, and with it the
# [layoffos] update repository; the build container trusts that key so it
# can install the signed local packages.
set -euo pipefail
cd "$(dirname "$0")/.."
CONTAINER="${LAYOFFOS_CONTAINER:-layoffos-build}"
mkdir -p work out
docker exec "$CONTAINER" bash -c '
    set -euo pipefail
    trap "rm -rf /tmp/profile" EXIT
    pacman -Syu --noconfirm archiso
    rm -rf /work/work /work/out /tmp/profile
    mkdir -p /work/work /work/out
    cp -r /work/profile /tmp/profile
    keydir=/work/packages/layoffos-keyring
    if [ -s "$keydir/layoffos.gpg" ]; then
        pacman-key --init >/dev/null 2>&1 || true
        pacman-key --add "$keydir/layoffos.gpg"
        while IFS=: read -r fpr _; do
            [ -n "$fpr" ] && pacman-key --lsign-key "$fpr"
        done < "$keydir/layoffos-trusted"
        grep -qx layoffos-keyring /tmp/profile/packages.x86_64 || echo layoffos-keyring >> /tmp/profile/packages.x86_64
        echo "Including layoffos-keyring and the [layoffos] repository"
    else
        echo "No signing key exported: ISO built without the [layoffos] update repository"
    fi
    mkarchiso -v -w /work/work -o /work/out /tmp/profile
'
echo "ISO built:"
ls -lh out/*.iso
