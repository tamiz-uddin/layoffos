#!/usr/bin/env bash
# Layoff OS — airootfs customization, runs chrooted inside the live rootfs at ISO build time.
set -euo pipefail

# Locales
sed -i 's/#\(en_US.UTF-8\)/\1/' /etc/locale.gen
locale-gen

# Time
ln -sf /usr/share/zoneinfo/UTC /etc/localtime

# KDE "About this System" vendor identity
mkdir -p /etc/xdg
cat > /etc/xdg/kcm-about-distrorc <<'EOF2'
[General]
Name=Layoff OS
Website=https://tamiz.pro
Variant=Golden Gate Edition by Tamiz Uddin
LogoPath=/usr/share/pixmaps/layoffos.png
EOF2

# Ensure skel env script is executable BEFORE useradd copies /etc/skel to liveuser
chmod 755 /etc/skel/.config/plasma-workspace/env/qt-style.sh 2>/dev/null || true

# Live user (autologged into Plasma via SDDM)
if ! id liveuser &>/dev/null; then
    useradd -m -G wheel,audio,video,storage,network,lp,optical -s /bin/bash liveuser
fi
chmod 755 /home/liveuser/.config/plasma-workspace/env/qt-style.sh 2>/dev/null || true
echo 'liveuser:layoff' | chpasswd
passwd -l root
chmod 440 /etc/sudoers.d/liveuser

# Make setup and Layoff OS utility scripts executable
chmod +x /usr/local/bin/layoffos-golden-gate-setup 2>/dev/null || true
chmod +x /usr/local/bin/layoffos-about /usr/local/bin/layoffos-updater /usr/local/bin/layoffos-dev-setup /usr/local/bin/layoffos-mode /usr/local/bin/layoffos-modes /usr/local/bin/layoffos-ask /usr/local/bin/layoffos-dropshelf /usr/local/bin/layoffos-ghost /usr/local/bin/layoffos-glass /usr/local/bin/layoffos-restore-panels /usr/local/bin/layoffos-theme-sync 2>/dev/null || true

# Enable user-level Kvantum/GTK theme sync watcher
systemctl --global enable layoffos-theme-sync.path 2>/dev/null || true

# Branding (os-release, Fluid Glass replacements for Breeze themes, launcher
# clutter). Also re-run by /etc/pacman.d/hooks/layoffos-branding.hook after
# upgrades of the packages that own those files.
chmod 755 /usr/lib/layoffos/apply-branding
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
systemctl enable earlyoom.service
systemctl enable power-profiles-daemon.service
systemctl enable fstrim.timer
systemctl enable paccache.timer

# Plymouth graphical boot splash
if [ -f /usr/share/plymouth/themes/layoffos-splash/logo.png ] && [ -d /usr/share/plymouth/themes/spinner ]; then
    cp -f /usr/share/plymouth/themes/layoffos-splash/logo.png /usr/share/plymouth/themes/spinner/watermark.png
fi
# Installed systems use /etc/mkinitcpio.conf (the archiso drop-in is removed by
# Calamares), so the plymouth hook must be there too.
if ! grep -qE '^HOOKS=.*\bplymouth\b' /etc/mkinitcpio.conf; then
    sed -i -E 's/^HOOKS=\(base (udev|systemd) /HOOKS=(base \1 plymouth /' /etc/mkinitcpio.conf
fi
plymouth-set-default-theme -R layoffos-splash 2>/dev/null || plymouth-set-default-theme layoffos-splash 2>/dev/null || true

# Fresh pacman keyring
pacman-key --init
pacman-key --populate archlinux
