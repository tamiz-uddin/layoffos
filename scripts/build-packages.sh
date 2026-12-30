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
  chmod 440 /etc/sudoers.d/builduser
fi
# vinceliuice install scripts call `logname`, which fails in containers (no utmp).
cat > /usr/local/bin/logname <<'EOF'
#!/bin/sh
echo "${LOGNAME:-$(id -un)}"
EOF
chmod +x /usr/local/bin/logname
chown -R builduser:builduser "$AUR_DIR"
mkdir -p "$REPO_DIR"

shopt -s nullglob

tmp_paths=()
cleanup() {
  local p
  for p in "${tmp_paths[@]}"; do
    rm -rf "$p"
  done
}
trap cleanup EXIT

# KWin feature release in the Arch repos as a pkgrel suffix: 6.5.x -> 0605.
# macos-golden-gate-kde compiles KWin effects that only work with the KWin
# feature release they were built against (its PKGBUILD pins it), so its
# pkgrel carries this suffix: when Arch moves to a new KWin feature release,
# the next run rebuilds it, and pacman sees the rebuild as an upgrade
# (10.0605 < 10.0606 < 11).
kwin_abi_rel() {
  local v maj min
  v="$(pacman -Si kwin | awk -F': *' '/^Version/{print $2; exit}')"
  v="${v#*:}"
  v="${v%-*}"
  IFS=. read -r maj min _ <<<"$v"
  if [[ ! $maj =~ ^[0-9]+$ ]] || [[ ! $min =~ ^[0-9]+$ ]]; then
    echo "Could not determine KWin ABI version from '$v'" >&2
    return 1
  fi
  printf '%02d%02d' "$maj" "$min"
}

# 3. Build each AUR package (rebuilds automatically whenever pkgver/pkgrel changes)
for pkg in ttf-inter macos-golden-gate-kde calamares yay-bin; do
  cd "$AUR_DIR/$pkg"
  buildscript=PKGBUILD
  rel_suffix=""
  if [ "$pkg" = macos-golden-gate-kde ]; then
    abi="$(kwin_abi_rel)"
    rel_suffix=".${abi}"
    # Build from a copy with the suffixed pkgrel; the tracked PKGBUILD stays as is.
    buildscript=PKGBUILD.kwin-abi
    sed "s/^pkgrel=\(.*\)$/pkgrel=\1${rel_suffix}/" PKGBUILD > "$buildscript"
    chown builduser:builduser "$buildscript"
    tmp_paths+=("$AUR_DIR/$pkg/$buildscript")
  fi

  mapfile -t expected_paths < <(sudo -u builduser makepkg -p "$buildscript" --packagelist)
  expected_files=()
  expected_names=()
  all_present=1
  for ep in "${expected_paths[@]}"; do
    base="${ep##*/}"
    [[ $base == *-debug-* ]] && continue
    expected_files+=("$base")
    expected_names+=("$(sed -E 's/-[^-]+-[^-]+-[^-]+\.pkg\.tar\.zst$//' <<<"$base")")
    if [ ! -f "$REPO_DIR/$base" ]; then
      all_present=0
    fi
  done
  ver="$(bash -c 'source "./$1" && echo "${pkgver}-${pkgrel}"' _ "$buildscript")"
  if [ "${#expected_files[@]}" -gt 0 ] && [ "$all_present" = 1 ]; then
    log "SKIP: $pkg ($ver) already built (${expected_names[*]})"
    [ "$buildscript" = PKGBUILD ] || rm -f "$buildscript"
    continue
  fi

  log "BUILD: $pkg ($ver)"
  pkgdest="$(mktemp -d)"
  tmp_paths+=("$pkgdest")
  chown builduser:builduser "$pkgdest"
  # script(1) provides a pty: the theme install scripts call `logname`,
  # which fails without a login terminal in a container.
  sudo -u builduser env PKGDEST="$pkgdest" script -qec "makepkg -p $buildscript -s --noconfirm --nocheck --skippgpcheck" /dev/null
  [ "$buildscript" = PKGBUILD ] || rm -f "$buildscript"

  built_pkgs=("$pkgdest"/*.pkg.tar.zst)
  if [ "${#built_pkgs[@]}" -eq 0 ]; then
    echo "makepkg produced no packages for $pkg" >&2
    exit 1
  fi
  # Remove older versions of each emitted sub-package only after build succeeds.
  for bf in "${built_pkgs[@]}"; do
    bbase="${bf##*/}"
    bname="$(sed -E 's/-[^-]+-[^-]+-[^-]+\.pkg\.tar\.zst$//' <<<"$bbase")"
    for oldf in "$REPO_DIR"/*.pkg.tar.zst*; do
      obase="${oldf##*/}"
      ostem="${obase%.sig}"
      oname="$(sed -E 's/-[^-]+-[^-]+-[^-]+\.pkg\.tar\.zst$//' <<<"$ostem")"
      if [ "$oname" = "$bname" ]; then
        rm -f "$oldf"
      fi
    done
    mv "$bf" "$REPO_DIR/"
  done
  rm -rf "$pkgdest"
  chown -R builduser:builduser "$AUR_DIR/$pkg"
done

# 4. Layoff OS's own packages (packages/*). pkgver comes from git, so each
#    commit that changes a package is a newer version of it:
#    <date of its last commit>.r<number of commits touching it>, plus
#    .dev<timestamp> when its directory has uncommitted changes.
PKG_SRC_DIR="/work/packages"
git_() { git -c safe.directory=/work -C /work "$@"; }
for pkg in layoffos-keyring layoffos-base; do
  src="$PKG_SRC_DIR/$pkg"
  if [ "$pkg" = layoffos-keyring ] && [ ! -s "$src/layoffos.gpg" ]; then
    log "SKIP: layoffos-keyring (no signing key exported yet: scripts/export-signing-key.sh)"
    continue
  fi
  last="$(git_ log -1 --format=%ct -- "packages/$pkg")"
  ver="$(date -u -d "@${last:-$(date +%s)}" +%Y.%m.%d).r$(git_ rev-list --count HEAD -- "packages/$pkg")"
  if [ -n "$(git_ status --porcelain -- "packages/$pkg")" ]; then
    ver="${ver}.dev$(date -u +%Y%m%d%H%M)"
  fi
  existing=("$REPO_DIR/${pkg}-${ver}-"*.pkg.tar.zst)
  if [ "${#existing[@]}" -gt 0 ]; then
    log "SKIP: $pkg ($ver) already built"
    continue
  fi
  log "BUILD: $pkg ($ver)"
  build="$(mktemp -d)"
  tmp_paths+=("$build")
  cp -r "$src/." "$build/"
  sed -i "s/^pkgver=.*/pkgver=${ver}/" "$build/PKGBUILD"
  chown -R builduser:builduser "$build"
  # Nothing is compiled, so runtime depends need not be installed (-d).
  (cd "$build" && sudo -u builduser makepkg -d --noconfirm)
  rm -f "$REPO_DIR/${pkg}"-[0-9]*.pkg.tar.zst*
  mv "$build"/*.pkg.tar.zst "$REPO_DIR/"
  rm -rf "$build"
done

# 5. Sign packages (when a key is given) and create the repo database.
#    LAYOFFOS_SIGN_KEY: fingerprint of a secret key already imported into
#    this container's GnuPG (CI imports it from a GitHub Actions secret).
#    Debug packages are left out of the repo: nothing installs them.
cd "$REPO_DIR"
pkgs=()
for f in ./*.pkg.tar.zst; do
  [[ $f == *-debug-* ]] || pkgs+=("$f")
done
sign_args=()
if [ -n "${LAYOFFOS_SIGN_KEY:-}" ]; then
  log "Signing packages with ${LAYOFFOS_SIGN_KEY}"
  key_upper="${LAYOFFOS_SIGN_KEY^^}"
  for f in "${pkgs[@]}"; do
    valid=0
    if [ -f "$f.sig" ]; then
      if gpg --batch --status-fd 1 --verify "$f.sig" "$f" 2>/dev/null \
          | awk -v k="$key_upper" '$1=="[GNUPG:]" && $2=="VALIDSIG" && (toupper($3)==k || toupper($12)==k){found=1} END{exit !found}'; then
        valid=1
      fi
    fi
    if [ "$valid" -eq 0 ]; then
      rm -f "$f.sig"
      gpg --batch --yes --detach-sign --no-armor --local-user "$LAYOFFOS_SIGN_KEY" "$f"
    fi
  done
  sign_args=(--sign --key "$LAYOFFOS_SIGN_KEY")
fi

log "Creating repo database"
rm -f ${REPO_NAME}.db* ${REPO_NAME}.files*
repo-add "${sign_args[@]}" ${REPO_NAME}.db.tar.gz "${pkgs[@]}"
ln -sf ${REPO_NAME}.db.tar.gz ${REPO_NAME}.db 2>/dev/null || true

log "DONE. Repo contents:"
ls -1 "$REPO_DIR"
