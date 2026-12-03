# Layoff OS

A premium, macOS "Liquid Glass"-inspired Arch Linux distribution with a KDE Plasma 6
desktop, built as a bootable ISO via archiso.

## Layout

```
profile/            archiso profile (the ISO definition)
  profiledef.sh     ISO metadata / branding
  packages.x86_64   package list
  pacman.conf       repos (Arch core/extra + local layoffos repo)
  airootfs/         root filesystem overlay (theming, Calamares, services)
  grub/ syslinux/ efiboot/   bootloader configs
aur/                AUR PKGBUILD sources (Calamares + WhiteSur themes)
aur-repo/x86_64/    built packages + repo database (local pacman repo)
scripts/
  build-packages.sh builds AUR packages inside the Arch container
  build-iso.sh      builds the final ISO inside the Arch container
```

## Build

Requires Docker on an Arch-based host (or any Linux with Docker).

```sh
# 1. Start the build container
docker run -d --name layoffos-build -v "$PWD:/work" archlinux:latest tail -f /dev/null

# 2. Build the AUR/local packages (calamares takes a while)
docker exec layoffos-build bash /work/scripts/build-packages.sh

# 3. Build the ISO
bash scripts/build-iso.sh
# -> out/layoffos-*.iso
```

## Features

- KDE Plasma 6 (Wayland) with macOS 27 Golden Gate Liquid Glass layout: global menu top bar, Control Center, and centered floating dock
- macOS 27 Golden Gate Light & Dark themes (Plasma, Kvantum, GTK, Aurorae, icons, cursors, SF Pro fonts)
- Breeze SDDM login theme with Golden Gate wallpaper, autologin live user (`liveuser` / `layoff`)
- Calamares GUI installer with Layoff OS branding (by Tamiz Uddin · https://tamiz.pro); installs the live system via unpackfs
- Bootable on BIOS (syslinux) and UEFI (systemd-boot + GRUB on installed systems)
