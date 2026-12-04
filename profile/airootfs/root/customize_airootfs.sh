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

# Customize KDE's MAIN built-in themes directly as Layoff OS Fluid Glass Light & Dark
# (eliminates any Breeze fallback on theme switch or dock reload)
rm -rf /usr/share/plasma/look-and-feel/org.kde.air \
       /usr/share/plasma/look-and-feel/org.kde.oxygen \
       /usr/share/plasma/look-and-feel/org.kde.oxygenlight \
       /usr/share/plasma/look-and-feel/org.kde.breezetwilight.desktop \
       /usr/share/plasma/desktoptheme/air \
       /usr/share/plasma/desktoptheme/oxygen

python3 - <<'PYEOF'
import json
import re
import shutil
from pathlib import Path

# 1. Replace built-in Global Themes (org.kde.breeze.desktop & org.kde.breezedark.desktop) directly
laf_root = Path("/usr/share/plasma/look-and-feel")
for target_id, src_id, mode, plasma_id, color_id in (
    ("org.kde.breeze.desktop", "org.kde.mac-tahoe-liquid-kde.light", "Light", "breeze-light", "MacTahoeLiquidKdeLight"),
    ("org.kde.breezedark.desktop", "org.kde.mac-tahoe-liquid-kde.dark", "Dark", "breeze-dark", "MacTahoeLiquidKdeDark"),
):
    src_dir = laf_root / src_id
    dst_dir = laf_root / target_id
    if not src_dir.is_dir():
        continue
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(src_dir, dst_dir)

    meta = dst_dir / "metadata.json"
    if meta.is_file():
        d = json.loads(meta.read_text(encoding="utf-8"))
        kp = d.setdefault("KPlugin", {})
        kp["Id"] = target_id
        kp["Name"] = f"Layoff OS Fluid Glass {mode}"
        kp["Description"] = f"Layoff OS Pure Fluid Glass {mode} — Built-in System Theme by Tamiz Uddin"
        kp["Authors"] = [{"Name": "Tamiz Uddin"}]
        kp["Website"] = "https://tamiz.pro"
        kp.pop("NoDisplay", None)
        meta.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    defaults_f = dst_dir / "contents" / "defaults"
    if defaults_f.is_file():
        dt = defaults_f.read_text(encoding="utf-8")
        dt = re.sub(r"^LookAndFeelPackage=.*$", f"LookAndFeelPackage={target_id}", dt, flags=re.M)
        dt = re.sub(r"^ColorScheme=.*$", f"ColorScheme={color_id}", dt, flags=re.M)
        defaults_f.write_text(dt, encoding="utf-8")

    # Hide duplicate external alias in Global Theme picker (kept on disk for mac-tahoe-theme-switch)
    src_meta = src_dir / "metadata.json"
    if src_meta.is_file():
        sd = json.loads(src_meta.read_text(encoding="utf-8"))
        sd.setdefault("KPlugin", {})["NoDisplay"] = True
        src_meta.write_text(json.dumps(sd, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# 2. Replace built-in Plasma Desktop Themes (default, breeze-light, breeze-dark) with Pure Fluid Glass
dt_root = Path("/usr/share/plasma/desktoptheme")
for target_name, src_name, display_name in (
    ("default", "MacTahoeLiquidKde-Dark", "Layoff OS Fluid Glass"),
    ("breeze-light", "MacTahoeLiquidKde-Light", "Layoff OS Fluid Glass Light"),
    ("breeze-dark", "MacTahoeLiquidKde-Dark", "Layoff OS Fluid Glass Dark"),
):
    src_dir = dt_root / src_name
    dst_dir = dt_root / target_name
    if not src_dir.is_dir():
        continue
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(src_dir, dst_dir)
    meta = dst_dir / "metadata.json"
    if meta.is_file():
        d = json.loads(meta.read_text(encoding="utf-8"))
        kp = d.setdefault("KPlugin", {})
        kp["Id"] = target_name
        kp["Name"] = display_name
        kp["Description"] = f"{display_name} — Built-in Plasma Fluid Glass Theme by Tamiz Uddin"
        kp["Authors"] = [{"Name": "Tamiz Uddin"}]
        kp["Website"] = "https://tamiz.pro"
        meta.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# 3. Replace BreezeLight/BreezeDark color schemes so KDE Quick Settings stays 100% Layoff OS Fluid Glass
cs_root = Path("/usr/share/color-schemes")
for target_cs, src_cs, mode in (
    ("BreezeLight.colors", "MacTahoeLiquidKdeLight.colors", "Light"),
    ("BreezeDark.colors", "MacTahoeLiquidKdeDark.colors", "Dark"),
):
    src_f = cs_root / src_cs
    dst_f = cs_root / target_cs
    if src_f.is_file():
        txt = src_f.read_text(encoding="utf-8")
        txt = re.sub(r"^Name=.*$", f"Name=Layoff OS Fluid Glass {mode} (System)", txt, flags=re.M)
        dst_f.write_text(txt, encoding="utf-8")
PYEOF

# Remove unwanted KDE bloat packages & clutter .desktop entries from App Launcher
pacman -Rdd --noconfirm plasma-welcome kup krdp drkonqi 2>/dev/null || true
rm -f /usr/share/applications/calamares.desktop \
      /usr/share/applications/org.kde.plasma-welcome.desktop \
      /usr/share/applications/assistant.desktop \
      /usr/share/applications/designer.desktop \
      /usr/share/applications/linguist.desktop \
      /usr/share/applications/qdbusviewer.desktop \
      /usr/share/applications/bssh.desktop \
      /usr/share/applications/bvnc.desktop \
      /usr/share/applications/avahi-discover.desktop \
      /usr/share/applications/lstopo.desktop \
      /usr/share/applications/qv4l2.desktop \
      /usr/share/applications/qvidcap.desktop \
      /etc/xdg/autostart/org.kde.discover.notifier.desktop \
      /etc/xdg/autostart/kup-daemon.desktop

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

# Plymouth graphical boot splash (rebuild initramfs so layoffos-apple is baked in)
if [ -f /usr/share/plymouth/themes/layoffos-apple/logo.png ] && [ -d /usr/share/plymouth/themes/spinner ]; then
    cp -f /usr/share/plymouth/themes/layoffos-apple/logo.png /usr/share/plymouth/themes/spinner/watermark.png
fi
plymouth-set-default-theme -R layoffos-apple 2>/dev/null || plymouth-set-default-theme layoffos-apple 2>/dev/null || true

# Fresh pacman keyring
pacman-key --init
pacman-key --populate archlinux
