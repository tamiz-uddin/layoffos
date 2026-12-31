#!/usr/bin/env bash
# Layoff OS — airootfs customization, runs chrooted inside the live rootfs at ISO build time.
set -euo pipefail

# Locales
sed -i 's/#\(en_US.UTF-8\)/\1/' /etc/locale.gen
locale-gen

# Time
ln -sf /usr/share/zoneinfo/UTC /etc/localtime

# Apps, branding, splash, /etc/skel and the KDE About identity come from the
# layoffos-base package (packages/layoffos-base), so installed systems get
# them updated with pacman. Only live-session setup belongs here.

# Live user (autologged into Plasma via SDDM)
if ! id liveuser &>/dev/null; then
    useradd -m -G wheel,audio,video,storage,network,lp,optical -s /bin/bash liveuser
fi
chmod 755 /home/liveuser/.config/plasma-workspace/env/qt-style.sh 2>/dev/null || true
echo 'liveuser:layoff' | chpasswd
passwd -l root
chmod 440 /etc/sudoers.d/liveuser

# Branding normally runs from layoffos-branding.hook during package install;
# run it again in case the hook ran before every target package was present.
/usr/bin/python3 /usr/lib/layoffos/apply-branding

# Tune /etc/pacman.conf inside the live/installed image
if [ -f /etc/pacman.conf ]; then
    sed -i 's/^#Color/Color\nILoveCandy/' /etc/pacman.conf
    sed -i 's/^#VerbosePkgLists/VerbosePkgLists/' /etc/pacman.conf
    sed -i 's/^#\?ParallelDownloads = .*/ParallelDownloads = 10/' /etc/pacman.conf
fi

# Services for the live session (and, via unpackfs, the installed system)
systemctl set-default graphical.target
systemctl enable sddm.service
systemctl enable NetworkManager.service
systemctl enable iwd.service
systemctl enable bluetooth.service
systemctl enable systemd-timesyncd.service
systemctl enable systemd-oomd.service
systemctl enable power-profiles-daemon.service
systemctl enable thermald.service
systemctl disable NetworkManager-wait-online.service || true
systemctl enable fstrim.timer
systemctl enable paccache.timer

# Rebuild fontconfig cache unconditionally: pacman extracts font packages with
# preserved tarball mtimes, so fontconfig's own `fc-cache -s` ALPM hook can
# skip /usr/share/fonts/TTF (Inter, JetBrains Mono) during pacstrap.
fc-cache -fs
fc-match "Inter" | grep -qi "Inter"
fc-match "SF Pro Display" | grep -qi "Inter"
fc-match "SF Mono" | grep -qi "JetBrains"

# Plymouth boot splash: theme + plymouth hook in /etc/mkinitcpio.conf (used
# by installed systems). apply-splash skips the initramfs rebuild while the
# archiso drop-in exists, so rebuild here with the live configuration.
/usr/lib/layoffos/apply-splash
mkinitcpio -P

# [layoffos] repository: updates to Layoff OS's own packages (apps, branding,
# splash, theme, installer) reach installed systems with `pacman -Syu`.
# Only added when the signing keyring is in the image; without it every
# `pacman -Sy` would fail on the repo's signatures.
if pacman -Q layoffos-keyring &>/dev/null && ! grep -q '^\[layoffos\]' /etc/pacman.conf; then
    cat >> /etc/pacman.conf <<'EOF2'

# Layoff OS packages, signed with the key in layoffos-keyring.
[layoffos]
SigLevel = Required
Server = https://github.com/tamiz-uddin/layoffos/releases/download/repo
EOF2
fi

# Fresh pacman keyring (every installed keyring: archlinux, layoffos)
pacman-key --init
pacman-key --populate
gpgconf --homedir /etc/pacman.d/gnupg --kill all || true
