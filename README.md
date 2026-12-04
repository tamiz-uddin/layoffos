# Layoff OS

A premium, "Golden Gate Liquid Glass"-styled Arch Linux distribution with a KDE Plasma 6 desktop, built as a bootable ISO via `archiso`.

## Layout

```
.github/workflows/
  build-iso.yml       Manual GitHub Actions cloud ISO build & release workflow
profile/              archiso profile (the ISO definition)
  profiledef.sh       ISO metadata / branding
  packages.x86_64     package list
  pacman.conf         repos (Arch core/extra + local layoffos repo)
  airootfs/           root filesystem overlay (theming, Calamares, Layoff OS apps, services)
  grub/ syslinux/ efiboot/   bootloader configs
aur/                  AUR PKGBUILD sources (Calamares, Golden Gate Liquid KDE, Inter fonts)
aur-repo/x86_64/      built packages + repo database (local pacman repo)
scripts/
  build-packages.sh   builds AUR packages inside the Arch container
  build-iso.sh        builds the final ISO inside the Arch container
```

---

## A-to-Z Local Build Guide

### Prerequisites
- Linux host with **Git** and **Docker** installed and running (`sudo systemctl enable --now docker`).
- ~15 GB free disk space (for `work/`, `aur-repo/`, and the output `.iso`).

### Step 1: Clone the Repository
```sh
git clone https://github.com/tamiz-uddin/layoffos.git
cd layoffos
```

### Step 2: Start the Privileged Build Container
`mkarchiso` mounts `/proc`, `/sys`, and `/dev` inside a chroot, so the container **must** be started with `--privileged` and named `layoffos-build`.

- **Standard (uses all host CPU & RAM):**
  ```sh
  docker run -d --privileged --name layoffos-build -v "$PWD:/work" archlinux:latest tail -f /dev/null
  ```

- **Resource-Limited (recommended for laptops to keep UI responsive):**
  ```sh
  docker rm -f layoffos-build 2>/dev/null || true
  docker run -d --privileged \
    --cpus="6.0" \
    --memory="8g" \
    --memory-swap="10g" \
    --name layoffos-build \
    -v "$PWD:/work" \
    archlinux:latest tail -f /dev/null
  ```
  *(Tip: ISO compression is CPU-bound—`--cpus="8.0"` or `"9.0"` with `--memory="8g"` builds faster on 12-thread CPUs while keeping desktop apps smooth.)*

### Step 3: Build Local AUR Packages
Builds `ttf-inter`, `macos-golden-gate-kde`, and `calamares` into `aur-repo/x86_64/` and generates the local `layoffos` pacman database. Already-built packages in `aur-repo/x86_64/` are skipped automatically.
```sh
docker exec layoffos-build bash /work/scripts/build-packages.sh
```

### Step 4: Build the Bootable ISO
```sh
bash scripts/build-iso.sh
# Output: out/layoffos-YYYY.MM.DD-x86_64.iso
```

### Step 5: Test or Flash the ISO
- **Test in QEMU (UEFI):**
  ```sh
  qemu-system-x86_64 -enable-kvm -m 4096 -smp 4 -bios /usr/share/edk2/x64/OVMF.4m.fd -cdrom out/layoffos-*.iso
  ```
- **Flash to USB** (replace `/dev/sdX` with your USB drive):
  ```sh
  sudo dd bs=4M if=out/layoffos-*.iso of=/dev/sdX status=progress oflag=sync
  ```

---

## Rebuilding After Modifying a `PKGBUILD` or Config

1. Pull latest changes if working across machines:
   ```sh
   git pull
   ```
2. If you edited a `PKGBUILD` (e.g., `aur/macos-golden-gate-kde/PKGBUILD`), delete its old `.pkg.tar.zst` **inside** the container (since `aur-repo/` is root-owned) before rebuilding:
   ```sh
   docker start layoffos-build
   docker exec layoffos-build bash -c 'rm -f /work/aur-repo/x86_64/macos-golden-gate-kde-*.pkg.tar.zst'
   docker exec layoffos-build bash /work/scripts/build-packages.sh
   ```
3. Rebuild the ISO:
   ```sh
   bash scripts/build-iso.sh
   ```
4. Commit and push your source/config changes (`out/`, `work/`, and `aur-repo/` are gitignored):
   ```sh
   git add -A && git commit -m "Describe your change" && git push origin main
   ```

---

## Cloud Build via GitHub Actions (Manual)

You can also build the ISO in the cloud without using local CPU/bandwidth:
1. Open **Actions → Build Layoff OS ISO → Run workflow** on GitHub.
2. Choose whether to `rebuild_golden_gate` and `publish_release` (both enabled by default).
3. `aur-repo/` is cached with `actions/cache@v4`, so `calamares` only compiles on cache misses.
4. Download the finished ISO from **Workflow Artifacts** (`layoffos-iso`) or **GitHub Releases** (`build-<run_number>`).
   - If the ISO exceeds GitHub Releases' 2 GiB file limit, it is automatically split into `.part00`, `.part01`, etc. Reassemble with:
     ```sh
     cat layoffos-*.iso.part* > layoffos.iso
     sha256sum -c layoffos-*.iso.sha256
     ```

---

## Features

- KDE Plasma 6 (Wayland) with **Golden Gate Liquid Glass** layout: global menu top bar, Control Center, `LivePill` media/status capsule, and centered floating dock
- **Liquid Glass Appearance (`layoffos-glass`)**: live Clear → Frosted → Tinted opacity slider, Reduce Transparency solid mode, and window corner radius presets
- **Self-Healing Panel Guard (`layoffos-restore-panels`)**: protects top bar and bottom dock across theme switches
- **Upgraded Golden Gate Glass System Apps**: `layoffos-about`, `layoffos-ask` (command overlay), `layoffos-modes`, `layoffos-updater`, `layoffos-dev-setup`, and `layoffos-dropshelf`
- Golden Gate Light & Dark themes (Plasma, Kvantum, GTK 3/4, Aurorae v2, icons, cursors, Inter & JetBrains Mono fonts)
- Breeze SDDM login theme with Golden Gate wallpaper, autologin live user (`liveuser` / `layoff`)
- Calamares GUI installer with Layoff OS branding (by Tamiz Uddin · https://tamiz.pro); installs the live system via `unpackfs`
- Bootable on BIOS (syslinux) and UEFI (systemd-boot + GRUB on installed systems)

## Installed system

Calamares copies the live image, then turns it into a normal Arch install:

| Step (`etc/calamares/modules/`) | What it does |
|---|---|
| `shellprocess-remove-live-user.conf` | Deletes `liveuser` before the `users` step, so the new user gets UID 1000 |
| `shellprocess-prepare-boot.conf` | Restores `/boot/vmlinuz-*` (stripped by `mkarchiso`), drops the archiso mkinitcpio drop-in, runs `mkinitcpio -P` before GRUB is configured |
| `services-systemd.conf` | Enables NetworkManager and desktop services; disables the live ISO's systemd-networkd stack and archiso units |
| `shellprocess.conf` | Removes live-only config (volatile journal, no-suspend, archiso SSH/resolved/network files, autologin, NOPASSWD sudo, polkit rule), generates a per-install pacman keyring, uninstalls Calamares |

Branding that overrides package-owned files (`os-release`, Breeze → Fluid Glass themes, launcher clean-up) lives in `/usr/lib/layoffos/apply-branding` and is re-applied after relevant upgrades by `/etc/pacman.d/hooks/layoffos-branding.hook`.

## Boot splash

`layoffos-splash` (Plymouth `script` theme) shows the Golden Gate at dawn: the sun rises behind the bridge with boot progress (and sets on shutdown/reboot), stars fade, the logo drops in and hops, a pink-slip paper aeroplane loops across the sky, and joke status lines are typed out on the water. It also handles LUKS password prompts, questions and fsck messages.

- Script: `profile/airootfs/usr/share/plymouth/themes/layoffos-splash/layoffos-splash.script`
- Artwork is generated, not hand-drawn: edit and rerun `python3 scripts/splash/make-assets.py` (needs Pillow).
- Preview without rebooting, in an **unprivileged** container (a `--privileged` one can reach the host's `/dev/dri` and `/dev/fb0`): install `plymouth gtk3 xorg-server-xvfb`, start `Xvfb :9`, then run `plymouthd --no-daemon --kernel-command-line="splash plymouth.graphical" --tty=$(tty)` under `script` with `DISPLAY=:9`, and `plymouth --show-splash`. Add `--mode=shutdown` to see the sunset.

Apple's SF fonts are not shipped. `/etc/fonts/conf.d/60-layoffos-font-aliases.conf` maps SF Pro / SF Mono requests from the upstream theme to Inter and JetBrains Mono.
