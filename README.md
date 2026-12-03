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
aur/                AUR PKGBUILD sources (Calamares, macOS 27 Golden Gate KDE, Inter fonts)
aur-repo/x86_64/    built packages + repo database (local pacman repo)
scripts/
  build-packages.sh builds AUR packages inside the Arch container
  build-iso.sh      builds the final ISO inside the Arch container
```

## Build

Requires Git and Docker on any Linux host.

```sh
# 1. Clone the repository
git clone https://github.com/tamiz-uddin/layoffos.git
cd layoffos

# 2. Start the build container (must be named layoffos-build)
docker run -d --name layoffos-build -v "$PWD:/work" archlinux:latest tail -f /dev/null

# 3. Build the AUR/local packages (calamares takes a while)
docker exec layoffos-build bash /work/scripts/build-packages.sh

# 4. Build the ISO
bash scripts/build-iso.sh
# -> out/layoffos-*.iso
```

## Development Workflow (Continuing on Another Machine)

1. Pull the latest changes before working:
   ```sh
   git pull
   ```
2. If you modify a `PKGBUILD` (e.g. `aur/macos-golden-gate-kde/PKGBUILD`), delete its old `.pkg.tar.zst` in `aur-repo/x86_64/` before re-running `scripts/build-packages.sh`, since the script skips packages that already exist there.
3. Rebuild the ISO with `bash scripts/build-iso.sh` and push your source/config changes:
   ```sh
   git add -A && git commit -m "Describe your change" && git push
   ```
4. Built `.iso` images (`out/`) are excluded from Git; publish them via GitHub Releases (`gh release create`).

## Features

- KDE Plasma 6 (Wayland) with macOS 27 Golden Gate Liquid Glass layout: global menu top bar, Control Center, and centered floating dock
- macOS 27 Golden Gate Light & Dark themes (Plasma, Kvantum, GTK, Aurorae, icons, cursors, SF Pro fonts)
- Breeze SDDM login theme with Golden Gate wallpaper, autologin live user (`liveuser` / `layoff`)
- Calamares GUI installer with Layoff OS branding (by Tamiz Uddin · https://tamiz.pro); installs the live system via unpackfs
- Bootable on BIOS (syslinux) and UEFI (systemd-boot + GRUB on installed systems)
