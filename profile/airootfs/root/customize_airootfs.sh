#!/usr/bin/env bash
# Layoff OS — airootfs customization, runs chrooted inside the live rootfs at ISO build time.
set -euo pipefail

# Locales
sed -i 's/#\(en_US.UTF-8\)/\1/' /etc/locale.gen
locale-gen

# Time
ln -sf /usr/share/zoneinfo/UTC /etc/localtime
hwclock --systohc

# Branding: overwrite the os-release symlink with a real file
rm -f /etc/os-release
cat > /etc/os-release <<'EOF'
NAME="Layoff OS"
PRETTY_NAME="Layoff OS"
ID=layoff
BUILD_ID=rolling
ANSI_COLOR="38;2;56;189;248"
HOME_URL="https://tamiz.pro/"
SUPPORT_URL="https://tamiz.pro/"
BUG_REPORT_URL="https://tamiz.pro/"
VENDOR_NAME="Tamiz Uddin"
VENDOR_URL="https://tamiz.pro/"
LOGO=layoffos
EOF

# KDE "About this System" vendor identity
mkdir -p /etc/xdg
cat > /etc/xdg/kcm-about-distrorc <<'EOF2'
[General]
Name=Layoff OS
Website=https://tamiz.pro
Variant=Golden Gate Edition by Tamiz Uddin
LogoPath=/usr/share/pixmaps/layoffos.png
EOF2

# Live user (autologged into Plasma via SDDM)
if ! id liveuser &>/dev/null; then
    useradd -m -G wheel,audio,video,storage,network,lp,optical -s /bin/bash liveuser
fi
echo 'liveuser:layoff' | chpasswd
passwd -l root
chmod 440 /etc/sudoers.d/liveuser

# Make the env and setup scripts executable for all future users
chmod +x /etc/skel/.config/plasma-workspace/env/qt-style.sh 2>/dev/null || true
chmod +x /usr/local/bin/layoffos-golden-gate-setup 2>/dev/null || true

# Services for the live session (and, via unpackfs, the installed system)
systemctl set-default graphical.target
systemctl enable sddm.service
systemctl enable NetworkManager.service
systemctl enable bluetooth.service
systemctl enable systemd-timesyncd.service

# Fresh pacman keyring
pacman-key --init
pacman-key --populate archlinux
