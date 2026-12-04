#!/usr/bin/env bash
# Builds AUR packages into a local repository for the Layoff OS ISO.
# Runs INSIDE the Arch Linux build container as root.
set -euo pipefail

# The vinceliuice install scripts call `setterm` (cursor animation); makepkg
# runs without a usable TERM in a container, which kills them under set -e.
export TERM=xterm

REPO_DIR="/work/aur-repo/x86_64"
AUR_DIR="/work/aur"
REPO_NAME="layoffos"

log() { echo "[$(date +%H:%M:%S)] $*"; }

# 1. Toolchain (+ tools the vinceliuice install scripts probe for at runtime)
log "Installing build toolchain"
pacman -Syu --noconfirm base-devel git sassc glib2 libxml2 gtk-update-icon-cache cmake extra-cmake-modules pkgconf zstd python >/dev/null

# 2. Non-root build user (makepkg refuses to run as root)
if ! id builduser &>/dev/null; then
  useradd -m -G wheel -s /bin/bash builduser
  echo 'builduser ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/builduser
fi
# vinceliuice install scripts call `logname`, which fails in containers (no utmp).
cat > /usr/local/bin/logname <<'EOF'
#!/bin/sh
echo "${LOGNAME:-$(id -un)}"
EOF
chmod +x /usr/local/bin/logname
chown -R builduser:builduser "$AUR_DIR"
mkdir -p "$REPO_DIR"

# 3. Build each AUR package (rebuilds automatically whenever pkgver/pkgrel changes)
for pkg in ttf-inter macos-golden-gate-kde calamares yay-bin; do
  cd "$AUR_DIR/$pkg"
  ver="$(bash -c 'source PKGBUILD && echo "${pkgver}-${pkgrel}"')"
  if ls "$REPO_DIR"/${pkg}*-"${ver}"-*.pkg.tar.zst &>/dev/null; then
    log "SKIP: $pkg ($ver) already built"
    continue
  fi
  log "BUILD: $pkg ($ver)"
  rm -f "$REPO_DIR"/${pkg}-*.pkg.tar.zst "$REPO_DIR"/${pkg}-debug-*.pkg.tar.zst
  # script(1) provides a pty: the theme install scripts call `logname`,
  # which fails without a login terminal in a container.
  sudo -u builduser script -qec "makepkg -s --noconfirm --nocheck --skippgpcheck" /dev/null
  mv ./*.pkg.tar.zst "$REPO_DIR/"
  chown -R builduser:builduser "$AUR_DIR/$pkg"
done

# 4. Create the local repo database
log "Creating local repo database"
cd "$REPO_DIR"
rm -f ${REPO_NAME}.db.tar.gz ${REPO_NAME}.db ${REPO_NAME}.files*
repo-add ${REPO_NAME}.db.tar.gz *.pkg.tar.zst
ln -sf ${REPO_NAME}.db.tar.gz ${REPO_NAME}.db 2>/dev/null || true

log "DONE. Repo contents:"
ls -1 "$REPO_DIR"
