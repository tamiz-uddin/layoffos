#!/usr/bin/env bash
# Layoff OS: switch a machine installed from an older ISO to package updates.
#
# Older ISOs copied Layoff OS's files straight into the system and had no
# [layoffos] repository, so `pacman -Syu` never updated them. This script, run
# once as root:
#   1. adds the [layoffos] repository to /etc/pacman.conf
#   2. trusts its signing key, after you compare the fingerprint
#   3. installs layoffos-keyring and layoffos-base, taking over the copied files
#   4. removes the old copies that would shadow the packaged ones
#   5. offers to remove what the live ISO left behind (live user, password-less
#      sudo, autologin, archiso settings) and to make a fresh pacman keyring
#
# Usage: sudo bash enable-updates.sh [--key FILE] [--yes]
#   --key FILE  public key file (default: download layoffos.gpg from the repo)
#   --yes       answer yes to every question (fingerprint check included)
set -euo pipefail

REPO_URL="${LAYOFFOS_REPO_URL:-https://github.com/tamiz-uddin/layoffos/releases/download/repo}"
KEY_FILE=""
ASSUME_YES=0
while [ $# -gt 0 ]; do
  case "$1" in
    --key)
      [ $# -ge 2 ] || { echo "--key requires a file" >&2; exit 2; }
      KEY_FILE="$2"
      shift 2
      ;;
    --yes) ASSUME_YES=1; shift ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

[ "$(id -u)" -eq 0 ] || { echo "Run as root: sudo bash $0" >&2; exit 1; }
grep -qs '^ID=layoff' /usr/lib/os-release || { echo "This is not Layoff OS." >&2; exit 1; }

say()  { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
info() { printf '    %s\n' "$*"; }
ask()  {
  [ "$ASSUME_YES" = 1 ] && return 0
  local a; read -r -p "    $1 [y/N] " a; [[ $a =~ ^[Yy] ]]
}
unowned() { { [ -e "$1" ] || [ -L "$1" ]; } && ! pacman -Qqo "$1" &>/dev/null; }

work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT

# 1. Repository -----------------------------------------------------------
say "Adding the [layoffos] repository"
if grep -q '^\[layoffos\]' /etc/pacman.conf; then
  cp /etc/pacman.conf "/etc/pacman.conf.before-layoffos-$(date +%Y%m%d%H%M%S)"
  # Drop the old section (it may point at the ISO build's local repo).
  awk '/^\[layoffos\]/{skip=1; next} /^\[/{skip=0} !skip' /etc/pacman.conf > "$work/pacman.conf"
  cat "$work/pacman.conf" > /etc/pacman.conf
  info "Replaced the existing [layoffos] section (backup next to pacman.conf)."
fi
cat >> /etc/pacman.conf <<EOF

# Layoff OS packages, signed with the key in layoffos-keyring.
[layoffos]
SigLevel = Required
Server = $REPO_URL
EOF

# 2. Signing key ------------------------------------------------------------
say "Trusting the Layoff OS signing key"
if [ -z "$KEY_FILE" ]; then
  KEY_FILE="$work/layoffos.gpg"
  curl_proto='=https'
  [[ $REPO_URL == http://* ]] && curl_proto='=http,https'
  curl -fsSL --proto "$curl_proto" -o "$KEY_FILE" "$REPO_URL/layoffos.gpg"
fi
mapfile -t fprs < <(gpg --batch --with-colons --import-options show-only --import "$KEY_FILE" 2>/dev/null \
  | awk -F: '$1=="pub"{p=1} p&&$1=="fpr"{print $10; p=0}')
[ "${#fprs[@]}" -ge 1 ] || { echo "No public key in $KEY_FILE" >&2; exit 1; }
for f in "${fprs[@]}"; do info "Fingerprint: $f"; done
info "Compare this with the fingerprint published in the Layoff OS README."
ask "Is the fingerprint correct?" || { echo "Stopped; nothing trusted." >&2; exit 1; }
[ -f /etc/pacman.d/gnupg/pubring.gpg ] || [ -f /etc/pacman.d/gnupg/pubring.kbx ] || pacman-key --init
pacman-key --add "$KEY_FILE"
for f in "${fprs[@]}"; do pacman-key --lsign-key "$f"; done

# 3. Packages -----------------------------------------------------------------
say "Installing layoffos-keyring and layoffos-base"
pacman -Sy
# Files the package now owns but an older ISO copied in unowned: let pacman
# replace exactly those, nothing else.
pacman -Sw --noconfirm layoffos-base
pkgfile="$(pacman -Spd --print-format '%l' layoffos-base | sed 's#^file://##; s#.*/##' | tail -n 1)"
pkgpath="$(pacman-conf CacheDir | head -1)/$pkgfile"
overwrite=()
while IFS= read -r p; do
  p="/${p%/}"
  case "$p" in /.*) continue ;; esac
  if [ ! -d "$p" ] && unowned "$p"; then overwrite+=(--overwrite "$p"); fi
done < <(bsdtar -tf "$pkgpath")
info "Taking over $(( ${#overwrite[@]} / 2 )) files copied by the old ISO."
# -u as well: on Arch, installing from freshly synced databases without
# upgrading the rest of the system is an unsupported partial upgrade.
confirm=(); [ "$ASSUME_YES" = 1 ] && confirm=(--noconfirm)
pacman -Su --needed "${confirm[@]}" "${overwrite[@]}" layoffos-keyring layoffos-base

# 4. Old copies that shadow the packaged files ---------------------------------
say "Removing old copies of Layoff OS files"
# Same file now shipped elsewhere by layoffos-base: old path -> new path.
declare -A moved=(
  [/etc/pacman.d/hooks/layoffos-branding.hook]=/usr/share/libalpm/hooks/layoffos-branding.hook
  [/etc/systemd/user/layoffos-theme-sync.path]=/usr/lib/systemd/user/layoffos-theme-sync.path
  [/etc/systemd/user/layoffos-theme-sync.service]=/usr/lib/systemd/user/layoffos-theme-sync.service
  [/etc/sddm.conf.d/10-theme.conf]=/usr/lib/sddm/sddm.conf.d/layoffos.conf
  [/etc/NetworkManager/conf.d/wifi-backend.conf]=/usr/lib/NetworkManager/conf.d/layoffos-wifi-backend.conf
  [/etc/sysctl.d/99-layoffos-perf.conf]=/usr/lib/sysctl.d/99-layoffos-perf.conf
  [/etc/udev/rules.d/60-ioschedulers.rules]=/usr/lib/udev/rules.d/60-layoffos-ioschedulers.rules
  [/etc/systemd/zram-generator.conf]=/usr/lib/systemd/zram-generator.conf
)
for old in /usr/local/bin/layoffos-*; do
  [ -e "$old" ] || continue
  moved[$old]="/usr/bin/${old##*/}"
done
for old in "${!moved[@]}"; do
  new="${moved[$old]}"
  unowned "$old" || continue
  same=0
  if [[ $old == /usr/local/bin/* ]]; then
    same=1   # earlier in PATH than /usr/bin: an old copy would keep running
  elif [ "$old" = /etc/pacman.d/hooks/layoffos-branding.hook ] && grep -q /usr/lib/layoffos/apply-branding "$old"; then
    same=1   # older version of the packaged hook; /etc would override it
  elif [ "$old" = /etc/udev/rules.d/60-ioschedulers.rules ]; then
    same=1   # superseded by 60-layoffos-ioschedulers.rules
  elif cmp -s "$old" "$new" || cmp -s <(sed 's#/usr/local/bin/#/usr/bin/#g' "$old") "$new"; then
    same=1
  fi
  if [ "$same" = 1 ]; then
    rm -f "$old"
    info "removed $old (now $new)"
  else
    info "kept $old: it differs from $new (edited locally?), and takes precedence over it"
  fi
done
# Global enable links that pointed at the removed /etc copies.
rm -f /etc/systemd/user/default.target.wants/layoffos-theme-sync.path
systemctl --global enable layoffos-theme-sync.path layoffos-update-check.timer layoffos-power-watch.service

# 5. Live ISO leftovers --------------------------------------------------------
say "Checking for live-session leftovers"
leftovers=()
for f in /etc/sudoers.d/liveuser /etc/sddm.conf.d/99-autologin.conf /etc/polkit-1/rules.d/49-layoffos.rules \
         /etc/systemd/journald.conf.d/volatile-storage.conf /etc/systemd/logind.conf.d/do-not-suspend.conf \
         /etc/systemd/resolved.conf.d/archiso.conf /etc/ssh/sshd_config.d/10-archiso.conf \
         /etc/systemd/network/20-ethernet.network /etc/systemd/network/20-wlan.network /etc/systemd/network/20-wwan.network \
         /etc/systemd/system/systemd-networkd-wait-online.service.d /etc/systemd/system-generators/systemd-gpt-auto-generator \
         /etc/systemd/system/choose-mirror.service /etc/systemd/system/pacman-init.service \
         /etc/systemd/system/livecd-alsa-unmuter.service /etc/systemd/system/livecd-talk.service \
         /etc/systemd/system/etc-pacman.d-gnupg.mount /etc/mkinitcpio.conf.d/archiso.conf \
         /usr/local/bin/choose-mirror /usr/local/bin/livecd-sound /usr/local/share/livecd-sound \
         /root/.automated_script.sh /root/customize_airootfs.sh; do
  if [ -e "$f" ] || [ -L "$f" ]; then leftovers+=("$f"); fi
done
live_user=0; id liveuser &>/dev/null && live_user=1
rebuild_initramfs=0; [ -e /etc/mkinitcpio.conf.d/archiso.conf ] && rebuild_initramfs=1
if [ "${#leftovers[@]}" -eq 0 ] && [ "$live_user" = 0 ]; then
  info "None found."
else
  [ "$live_user" = 1 ] && info "user 'liveuser' (password known to anyone with the ISO)"
  for f in "${leftovers[@]}"; do info "$f"; done
  if ask "Remove these?"; then
    for u in choose-mirror.service pacman-init.service livecd-alsa-unmuter.service livecd-talk.service; do
      systemctl disable "$u" &>/dev/null || true
    done
    rm -rf "${leftovers[@]}"
    rm -f /etc/systemd/system/multi-user.target.wants/choose-mirror.service \
          /etc/systemd/system/multi-user.target.wants/pacman-init.service \
          /etc/systemd/system/sound.target.wants/livecd-alsa-unmuter.service
    if [ "$live_user" = 1 ]; then
      if [ "${SUDO_USER:-}" = "liveuser" ]; then
        info "Skipping removal of 'liveuser' because you are currently running this script as liveuser."
      else
        pkill -KILL -u liveuser 2>/dev/null || true
        userdel --force --remove liveuser 2>/dev/null || userdel --force liveuser
      fi
    fi
    systemctl daemon-reload 2>/dev/null || true
    info "Removed."
    if [ "$rebuild_initramfs" = 1 ]; then
      info "Rebuilding the initramfs without the live ISO settings"
      mkinitcpio -P || info "mkinitcpio failed: fix the error above, then run 'sudo mkinitcpio -P' before rebooting."
    fi
  fi
fi

say "Pacman keyring"
info "Systems installed from older ISOs share the keyring generated when the ISO"
info "was built. A fresh one is recommended. Keys you added yourself must be"
info "added again afterwards."
if ask "Make a fresh pacman keyring now?"; then
  rm -rf /etc/pacman.d/gnupg
  pacman-key --init
  pacman-key --populate
fi

say "Done. Layoff OS updates now arrive with 'sudo pacman -Syu' or the Software Update app."
