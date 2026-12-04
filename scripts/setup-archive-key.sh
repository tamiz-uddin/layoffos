#!/usr/bin/env bash
# One-time setup for uploading ISOs to Internet Archive (archive.org) from GitHub Actions.
# Run it yourself, from the repository root (needs a logged-in gh):
#
#   bash scripts/setup-archive-key.sh [item-prefix]
#
# Get your S3 Access Key and Secret Key from https://archive.org/account/s3.php.
# Keys are piped straight into GitHub Actions secrets (IA_ACCESS_KEY_ID and
# IA_SECRET_ACCESS_KEY) and never printed or written to disk. IA_ITEM_PREFIX
# defaults to "layoffos" (producing items like layoffos-build-4).
set -euo pipefail
cd "$(dirname "$0")/.."

prefix="${1:-layoffos}"
if [[ ! "$prefix" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
  echo "Item prefix must be lowercase alphanumeric/hyphens (e.g. layoffos)." >&2
  exit 1
fi

command -v gh >/dev/null || { echo "Needs gh." >&2; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "Log in first: gh auth login" >&2; exit 1; }
repo="$(gh repo view --json nameWithOwner -q .nameWithOwner)"

echo "Get your Internet Archive S3 keys from: https://archive.org/account/s3.php"
read -r -p "IA Access Key: " access_key
read -rs -p "IA Secret Key: " secret_key
echo

if [ -z "$access_key" ] || [ -z "$secret_key" ]; then
  echo "Both IA Access Key and Secret Key are required." >&2
  exit 1
fi

echo "Setting IA_ACCESS_KEY_ID, IA_SECRET_ACCESS_KEY secrets and IA_ITEM_PREFIX=$prefix on $repo..."
printf '%s' "$access_key" | gh secret set IA_ACCESS_KEY_ID --repo "$repo"
printf '%s' "$secret_key" | gh secret set IA_SECRET_ACCESS_KEY --repo "$repo"
gh variable set IA_ITEM_PREFIX --repo "$repo" --body "$prefix"

echo
echo "Done. You can now run the 'Build Layoff OS ISO' workflow with publish_archive enabled."
