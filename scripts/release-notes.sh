#!/usr/bin/env bash
# Writes the GitHub Release notes for an ISO build with the mirror links
# known so far. Run by mirror-iso.yml twice: once when Hugging Face and
# SourceForge are done (the website switches to a build as soon as its notes
# carry a Hugging Face link), and again when Internet Archive is done, which
# is often the slowest.
#
# Environment: GH_TOKEN, GH_REPO, TAG, BUILD_NUM, ISO_NAME, and when known
# HF_URL, HF_REPO_URL, IA_URL, IA_DETAILS, SF_OK ("success" if uploaded).
# A link not given is kept from the current notes, so a later run never
# drops what an earlier run wrote.
set -euo pipefail

existing_body=$(gh release view "$TAG" --json body --jq '.body')
HF_URL=${HF_URL:-}
HF_REPO_URL=${HF_REPO_URL:-}
IA_URL=${IA_URL:-}
IA_DETAILS=${IA_DETAILS:-}
SF_OK=${SF_OK:-}

nl=$'\n'
notes="Automated cloud build of **Layoff OS (Golden Gate Edition)**.${nl}"
notes+="- ISO: \`$ISO_NAME\`${nl}"
if [ -z "$HF_URL" ]; then
  HF_URL=$(printf '%s\n' "$existing_body" | grep -oE 'https://huggingface\.co/datasets/[^[:space:])]+' | grep '/resolve/' | head -n 1 || true)
  HF_REPO_URL=$(printf '%s\n' "$existing_body" | grep -oE 'https://huggingface\.co/datasets/[^/[:space:])]+/[^/[:space:])]+' | head -n 1 || true)
fi
if [ -n "$HF_URL" ]; then
  notes+="- Hugging Face (fast direct ISO): $HF_URL${nl}"
  [ -n "$HF_REPO_URL" ] && notes+="- Hugging Face repository: $HF_REPO_URL${nl}"
fi
if [ -z "$IA_URL" ]; then
  IA_URL=$(printf '%s\n' "$existing_body" | grep -oE 'https://archive\.org/download/[^[:space:])]+\.iso' | head -n 1 || true)
  IA_DETAILS=$(printf '%s\n' "$existing_body" | grep -oE 'https://archive\.org/details/[^[:space:])]+' | head -n 1 || true)
fi
if [ -n "$IA_URL" ]; then
  notes+="- Internet Archive (direct ISO): $IA_URL${nl}"
  [ -n "$IA_DETAILS" ] && notes+="- Internet Archive item page (includes \`.torrent\`): $IA_DETAILS${nl}"
fi
if [ "$SF_OK" = "success" ] || printf '%s\n' "$existing_body" | grep -q 'sourceforge\.net/projects/layoffos/files/build-'; then
  notes+="- SourceForge mirror: https://sourceforge.net/projects/layoffos/files/build-${BUILD_NUM}/${ISO_NAME}/download${nl}"
fi
notes+="- If split into \`.part00\`, \`.part01\`, reassemble with:${nl}  \`cat ${ISO_NAME}.part* > ${ISO_NAME}\`${nl}"
notes+="- Check the download: \`sha256sum -c ${ISO_NAME}.sha256\`${nl}"
notes+="- Installed systems get updates from the \`[layoffos]\` pacman repository (the \`repo\` release); no reinstall needed."
printf '%s\n' "$notes" | gh release edit "$TAG" --notes-file -
