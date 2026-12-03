#!/usr/bin/env bash
# Fetches the pinned macOS Golden Gate Liquid KDE release, prepares its
# Golden Gate edition source, applies the Layoff OS image-build patches and
# stages it at profile/airootfs/opt/golden-gate.
#
# Runs INSIDE the Arch Linux build container as root (see scripts/build-iso.sh).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
WORK=/work
# shellcheck source=pin.env
source "$HERE/pin.env"

STAGE="$WORK/build/golden-gate"
DEST="$WORK/profile/airootfs/opt/golden-gate"

log() { echo "[golden-gate] $*"; }

pacman -S --noconfirm --needed git python rsync >/dev/null

if ! id builduser &>/dev/null; then
    useradd -m -s /bin/bash builduser
fi

if [[ -f "$DEST/.layoffos-pin" ]] && [[ "$(cat "$DEST/.layoffos-pin")" == "$GG_COMMIT" ]]; then
    log "already staged ($GG_VERSION, ${GG_COMMIT:0:12}); re-applying patches"
    python3 "$HERE/patch-offline.py" "$DEST"
    exit 0
fi

rm -rf "$STAGE"
mkdir -p "$STAGE"
chown builduser: "$STAGE"

log "cloning wrapper ${GG_COMMIT:0:12}"
sudo -u builduser git -c advice.detachedHead=false clone -q --filter=blob:none "$GG_REPO" "$STAGE/wrapper"
sudo -u builduser git -C "$STAGE/wrapper" checkout -q "$GG_COMMIT"

log "preparing Golden Gate edition source (downloads and verifies the pinned Tahoe engine)"
prepared="$(cd "$STAGE/wrapper" && sudo -u builduser env HOME="$STAGE" MAC_TAHOE_NO_UPDATE_CHECK=true \
    python3 install --prepare | tail -n 1)"
if [[ ! -f "$prepared/src/scripts/installer_backend.py" ]]; then
    echo "[golden-gate] prepare did not produce a source tree: '$prepared'" >&2
    exit 1
fi

log "staging $prepared -> $DEST"
rm -rf "$DEST"
mkdir -p "$DEST"
# Drop development-only material (tests, VM tooling, agent skills, evidence captures).
rsync -a --delete \
    --exclude '.git' --exclude '/build/' --exclude '/tests/' --exclude '/test/' \
    --exclude '/vm/' --exclude '/skills/' --exclude '/.agents/' \
    --exclude '/docs/evidence/' --exclude '/release-screenshots/' \
    "$prepared/" "$DEST/"
python3 "$HERE/patch-offline.py" "$DEST"
echo "$GG_COMMIT" > "$DEST/.layoffos-pin"
log "staged $(du -sh "$DEST" | cut -f1)"
