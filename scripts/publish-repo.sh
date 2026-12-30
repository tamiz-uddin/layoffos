#!/usr/bin/env bash
# Publishes aur-repo/x86_64 as the [layoffos] pacman repository: the assets of
# the GitHub Release tagged "repo", served at
#   https://github.com/<owner>/<repo>/releases/download/repo/<file>
# Runs on the CI host after build-packages.sh. Needs gh with GH_TOKEN set.
#
# Keeps the previous version of each package (for `pacman -U <url>` rollback)
# and deletes older ones. Refuses to publish unsigned packages.
set -euo pipefail
cd "$(dirname "$0")/.."
# gh finds the repository from the git checkout; the uploads run from a
# staging folder outside it, so name the repository once for every call.
GH_REPO="${GH_REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
export GH_REPO

TAG=repo
REPO_NAME=layoffos
SRC=aur-repo/x86_64
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

log() { echo "[publish-repo] $*"; }

[ -f "$SRC/$REPO_NAME.db.tar.gz.sig" ] || { log "Repo database is not signed; refusing to publish."; exit 1; }
[ -f "$SRC/$REPO_NAME.files.tar.gz.sig" ] || { log "Repo files database is not signed; refusing to publish."; exit 1; }

# Packages listed in the database, with their signatures.
mapfile -t pkgs < <(tar -xOzf "$SRC/$REPO_NAME.db.tar.gz" --wildcards '*/desc' \
  | awk '/^%FILENAME%$/{getline; print}')
for f in "${pkgs[@]}"; do
  [ -f "$SRC/$f.sig" ] || { log "$f is not signed; refusing to publish."; exit 1; }
  cp "$SRC/$f" "$SRC/$f.sig" "$STAGE/"
done

# pacman fetches <repo>.db / <repo>.files (+ .sig); release assets cannot be
# symlinks, so upload real copies under both names.
for kind in db files; do
  cp -L "$SRC/$REPO_NAME.$kind.tar.gz"     "$STAGE/$REPO_NAME.$kind.tar.gz"
  cp -L "$SRC/$REPO_NAME.$kind.tar.gz"     "$STAGE/$REPO_NAME.$kind"
  cp -L "$SRC/$REPO_NAME.$kind.tar.gz.sig" "$STAGE/$REPO_NAME.$kind.tar.gz.sig"
  cp -L "$SRC/$REPO_NAME.$kind.tar.gz.sig" "$STAGE/$REPO_NAME.$kind.sig"
done
# Public key and migration script for machines installed before the repo existed.
cp packages/layoffos-keyring/layoffos.gpg "$STAGE/layoffos.gpg"
cp scripts/enable-updates.sh "$STAGE/enable-updates.sh"

if ! gh release view "$TAG" >/dev/null 2>&1; then
  log "Creating release '$TAG'"
  gh release create "$TAG" --title "Layoff OS package repository" --latest=false \
    --notes "pacman repository for Layoff OS. Not a release: assets change on every package update. Server = https://github.com/${GH_REPO}/releases/download/$TAG"
fi

# Upload packages first and the database last, so a client never sees a
# database that lists a package that is not there yet.
mapfile -t pkg_files < <(cd "$STAGE" && ls -1 ./*.pkg.tar.zst ./*.pkg.tar.zst.sig | sed 's#^\./##')
log "Uploading ${#pkg_files[@]} package files"
(cd "$STAGE" && gh release upload "$TAG" "${pkg_files[@]}" --clobber)
log "Uploading database, key and scripts"
(cd "$STAGE" && gh release upload "$TAG" "$REPO_NAME".db* "$REPO_NAME".files* layoffos.gpg enable-updates.sh --clobber)

# Prune: keep current files, plus the newest older version of each package.
mapfile -t assets < <(gh release view "$TAG" --json assets --jq '.assets[].name')
declare -A current=()
for f in "$STAGE"/*; do current["$(basename "$f")"]=1; done
declare -A kept=()
for k in "${!current[@]}"; do kept["$k"]=1; done
declare -A kept_prev=()
# Package file names: <name>-<pkgver>-<pkgrel>-<arch>.pkg.tar.zst
mapfile -t old < <(printf '%s\n' "${assets[@]}" | grep -E '\.pkg\.tar\.zst$' | while read -r a; do
  [ -n "${current[$a]:-}" ] || echo "$a"
done | sort -V -r)
for a in "${old[@]}"; do
  name="$(sed -E 's/-[^-]+-[^-]+-[^-]+\.pkg\.tar\.zst$//' <<<"$a")"
  if [ -z "${kept_prev[$name]:-}" ]; then
    kept_prev[$name]=1
    kept["$a"]=1
    kept["$a.sig"]=1
    log "Keeping previous $a"
    continue
  fi
  log "Deleting old $a"
  gh release delete-asset "$TAG" "$a" --yes
  gh release delete-asset "$TAG" "$a.sig" --yes 2>/dev/null || true
done
for a in "${assets[@]}"; do
  if [[ $a == *.pkg.tar.zst.sig ]] && [ -z "${kept[$a]:-}" ]; then
    log "Deleting orphaned signature $a"
    gh release delete-asset "$TAG" "$a" --yes 2>/dev/null || true
  fi
done
log "Done."
