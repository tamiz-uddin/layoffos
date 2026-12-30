#!/usr/bin/env bash
# Writes the PUBLIC part of the [layoffos] repo signing key into
# packages/layoffos-keyring/ (layoffos.gpg + layoffos-trusted), for committing.
# Usage: scripts/export-signing-key.sh <key fingerprint>
# The private key is never read or written here: it lives only in your own
# GnuPG keyring and in the LAYOFFOS_GPG_PRIVATE_KEY GitHub Actions secret.
set -euo pipefail
fpr="${1:?usage: $0 <key fingerprint>}"
fpr="${fpr// /}"
[[ $fpr =~ ^[0-9A-Fa-f]{40}$ ]] || { echo "Give the full 40-character fingerprint." >&2; exit 1; }
out="$(cd "$(dirname "$0")/.." && pwd)/packages/layoffos-keyring"
tmp="$(mktemp "$out/.layoffos.gpg.XXXXXX")"
trap 'rm -f "$tmp"' EXIT
gpg --export "$fpr" > "$tmp"
[ -s "$tmp" ] || { echo "No public key $fpr in your keyring." >&2; exit 1; }
chmod 644 "$tmp"
mv "$tmp" "$out/layoffos.gpg"
echo "${fpr^^}:4:" > "$out/layoffos-trusted"
echo "Wrote $out/layoffos.gpg and layoffos-trusted for ${fpr^^}."
