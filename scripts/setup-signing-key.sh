#!/usr/bin/env bash
# One-time setup of the [layoffos] repository signing key. Run it yourself,
# from the repository root, on your own machine (needs gpg and a logged-in gh):
#
#   bash scripts/setup-signing-key.sh
#
# It:
#   1. creates a dedicated ed25519 signing key in your GnuPG keyring, without a
#      passphrase (CI signs unattended), unless one named
#      "Layoff OS package signing" already exists;
#   2. writes the PUBLIC key into packages/layoffos-keyring/ (export-signing-key.sh);
#   3. sets the GitHub Actions secrets LAYOFFOS_GPG_PRIVATE_KEY and
#      LAYOFFOS_GPG_KEY_ID. The secret key is piped straight from gpg into
#      gh: it is never printed or written to a file;
#   4. writes the fingerprint into README.md.
# It does not commit or push: review and commit the result yourself.
set -euo pipefail
cd "$(dirname "$0")/.."

UID_NAME="Layoff OS package signing"
for tool in gpg gh git; do
  command -v "$tool" >/dev/null || { echo "Needs $tool." >&2; exit 1; }
done
gh auth status >/dev/null 2>&1 || { echo "Log in first: gh auth login" >&2; exit 1; }
repo="$(gh repo view --json nameWithOwner -q .nameWithOwner)"

find_fpr() {
  gpg --with-colons --list-secret-keys "$UID_NAME" 2>/dev/null |
    awk -F: '$1=="fpr"{print $10; exit}'
}

fpr="$(find_fpr || true)"
if [ -n "$fpr" ]; then
  echo "Using the existing key \"$UID_NAME\": $fpr"
else
  echo "Creating the signing key \"$UID_NAME\" (ed25519, expires in 3 years)..."
  gpg --batch --passphrase '' --quick-gen-key "$UID_NAME" ed25519 sign 3y
  fpr="$(find_fpr)"
fi
[[ $fpr =~ ^[0-9A-F]{40}$ ]] || { echo "Could not read the key fingerprint." >&2; exit 1; }

bash scripts/export-signing-key.sh "$fpr"

echo "Setting the GitHub Actions secrets on $repo..."
gpg --batch --armor --export-secret-keys "$fpr" | gh secret set LAYOFFOS_GPG_PRIVATE_KEY --repo "$repo"
gh secret set LAYOFFOS_GPG_KEY_ID --repo "$repo" --body "$fpr"

pretty="$(sed -E 's/(.{4})/\1 /g; s/ $//' <<<"$fpr")"
sed -i "s|^\*\*Signing key fingerprint:\*\* .*|**Signing key fingerprint:** \`$pretty\`|" README.md

cat <<EOF

Done. Fingerprint: $pretty

Back up, offline (not in the repository):
  gpg --armor --export-secret-keys $fpr > layoffos-signing-key.asc
  and the revocation certificate in ~/.gnupg/openpgp-revocs.d/$fpr.rev

Then commit, push and start the "Publish Layoff OS package repository"
workflow:
  git add packages/layoffos-keyring README.md
  git commit -m "Add repository signing key"
  git push
  gh workflow run publish-repo.yml
EOF
