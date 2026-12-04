#!/usr/bin/env bash
# One-time setup for uploading ISOs to SourceForge from GitHub Actions.
# Run it yourself, from the repository root (needs ssh-keygen and a logged-in gh):
#
#   bash scripts/setup-sourceforge-key.sh <sourceforge-username>
#
# It creates a dedicated SSH key used only by CI, stores the private half as
# the SF_SSH_KEY GitHub Actions secret (piped straight from the file into gh,
# never printed), sets the SF_USER Actions variable, then deletes the private
# key from this machine. The public half is written to
# ~/.cache/layoffos/sourceforge-ci-key.pub: add it as an extra line under
# SourceForge > Account Settings > SSH Settings, keeping your existing keys.
set -euo pipefail
cd "$(dirname "$0")/.."
user="${1:?usage: $0 <sourceforge-username>}"
for tool in ssh-keygen gh; do
  command -v "$tool" >/dev/null || { echo "Needs $tool." >&2; exit 1; }
done
gh auth status >/dev/null 2>&1 || { echo "Log in first: gh auth login" >&2; exit 1; }
repo="$(gh repo view --json nameWithOwner -q .nameWithOwner)"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
ssh-keygen -q -t ed25519 -N '' -C "layoffos-ci@github-actions" -f "$tmp/key"

# Keep the public half first: without it the secret is of no use.
pubdir="${XDG_CACHE_HOME:-$HOME/.cache}/layoffos"
mkdir -p "$pubdir"
cp "$tmp/key.pub" "$pubdir/sourceforge-ci-key.pub"

echo "Setting SF_SSH_KEY secret and SF_USER variable on $repo..."
gh secret set SF_SSH_KEY --repo "$repo" < "$tmp/key"
gh variable set SF_USER --repo "$repo" --body "$user"

echo
echo "Done. The private key is only in the GitHub secret now."
echo "Add this public key on SourceForge (SSH Settings, one key per line),"
echo "also saved in $pubdir/sourceforge-ci-key.pub:"
cat "$pubdir/sourceforge-ci-key.pub"
