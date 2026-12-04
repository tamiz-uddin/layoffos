# Layoff OS

A premium, "Golden Gate Liquid Glass"-styled Arch Linux distribution with a KDE Plasma 6 desktop, built as a bootable ISO via `archiso`.

## Layout

```
.github/workflows/
  build-iso.yml       Manual GitHub Actions cloud ISO build & release workflow
  publish-repo.yml    builds, signs and publishes the [layoffos] package repository (run by hand)
profile/              archiso profile (the ISO definition)
  profiledef.sh       ISO metadata / branding
  packages.x86_64     package list
  pacman.conf         repos (Arch core/extra + local layoffos repo)
  airootfs/           live-ISO-only overlay (Calamares, live user, archiso services)
  grub/ syslinux/ efiboot/   bootloader configs
packages/
  layoffos-base/      Layoff OS's own package: apps, branding, boot splash, /etc/skel defaults
    files/            the package's files, laid out as on the target filesystem
  layoffos-keyring/   public key(s) that sign the [layoffos] repository
aur/                  AUR PKGBUILD sources (Calamares, Golden Gate Liquid KDE, Inter fonts)
aur-repo/x86_64/      built packages + repo database (local pacman repo)
scripts/
  build-packages.sh   builds AUR packages inside the Arch container
  build-iso.sh        builds the final ISO inside the Arch container
  publish-repo.sh     uploads the signed repository to the "repo" GitHub Release (CI)
  enable-updates.sh   one-time switch to package updates for machines from older ISOs
  export-signing-key.sh  writes the public signing key into packages/layoffos-keyring/
  setup-signing-key.sh   one-time: creates the signing key, sets the GitHub secrets
  setup-sourceforge-key.sh  one-time: CI key for uploading ISOs to SourceForge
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

### Step 3: Build Local Packages
Builds `ttf-inter`, `macos-golden-gate-kde`, `calamares`, `yay-bin` and `layoffos-base` into `aur-repo/x86_64/` and generates the local `layoffos` pacman database. Already-built packages in `aur-repo/x86_64/` are skipped automatically.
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

Where a change goes:
- Apps, branding, boot splash, default user settings (`/etc/skel`), system tuning: `packages/layoffos-base/files/`. These reach installed systems through package updates.
- Anything only the live ISO needs (Calamares, live user, archiso services): `profile/airootfs/`. Installed systems never see later changes made here.

`layoffos-base` needs no version bump: its version is `<date of last commit>.r<commit count>` (plus `.dev<timestamp>` for uncommitted changes), so `build-packages.sh` rebuilds it whenever there is a new commit.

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
     iso=$(basename layoffos-*.iso.sha256 .sha256)
     cat "$iso".part* > "$iso"
     sha256sum -c "$iso.sha256"
     ```

### ISO on SourceForge (one file)

GitHub Releases cannot hold the ISO as one file, so "Build Layoff OS ISO" also uploads the whole ISO and its `.sha256` to https://sourceforge.net/projects/layoffos/files/ (folder `build-<run number>`), unless the `publish_sourceforge` input is unticked. One-time setup:

```sh
bash scripts/setup-sourceforge-key.sh <sourceforge-username>
```

It creates an SSH key used only by CI, stores it as the `SF_SSH_KEY` secret (not printed, then deleted locally), sets the `SF_USER` variable and writes the public key to `~/.cache/layoffos/sourceforge-ci-key.pub`: add that line under SourceForge > Account Settings > SSH Settings. The workflow pins SourceForge's SSH host keys (checked against SourceForge's published fingerprints).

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

Everything Layoff OS-specific on an installed system comes from the `layoffos-base` package:
- Branding that overrides other packages' files (`os-release`, Breeze → Fluid Glass themes, launcher clean-up) is applied by `/usr/lib/layoffos/apply-branding`, run from `/usr/share/libalpm/hooks/layoffos-branding.hook` after `layoffos-base` or any package that owns those files is installed or upgraded.
- The boot splash is set up by `/usr/lib/layoffos/apply-splash` (Plymouth theme, `plymouth` in `/etc/mkinitcpio.conf`, initramfs rebuild), run from `layoffos-splash.hook` whenever the theme files change.
- `/etc/skel` changes only apply to users created after the update.

## Updates (`[layoffos]` repository)

Installed systems get Layoff OS changes the same way as Arch updates: `sudo pacman -Syu` or the Software Update app.

```
Run workflow ─► publish-repo.yml: build + sign ─► GitHub Release "repo" (the [layoffos] repository)
                                                        │
 installed system: layoffos-update-check.timer (hourly) ─► notification ─► Software Update ─► pacman -Syu
```

- `packages/layoffos-base` and `packages/layoffos-keyring` get a new version on every commit that changes them, so there is no version to bump.
- `.github/workflows/publish-repo.yml` runs only when started by hand: Actions > "Publish Layoff OS package repository" > Run workflow, or `gh workflow run publish-repo.yml`. Pushing alone releases nothing. It builds with `scripts/build-packages.sh`, signs every package and the database, and uploads them to the `repo` release with `scripts/publish-repo.sh`. The previous version of each package stays available for rollback (`sudo pacman -U <url>`).
- ISOs built after the signing key is exported include `layoffos-keyring` and this in `/etc/pacman.conf`:
  ```ini
  [layoffos]
  SigLevel = Required
  Server = https://github.com/tamiz-uddin/layoffos/releases/download/repo
  ```
- The update check (`/usr/lib/layoffos/update-check`) works on a private copy of the sync databases (`checkupdates`), so it never leaves the system partly upgraded. It shows each set of updates once and never installs anything by itself.

### One-time setup: the signing key

Use a dedicated key for this, without a passphrase (CI signs unattended). On your own machine, with `gh` logged in:

```sh
bash scripts/setup-signing-key.sh
```

It creates the key in your GnuPG keyring, writes the public key into `packages/layoffos-keyring/`, sets the `LAYOFFOS_GPG_PRIVATE_KEY` and `LAYOFFOS_GPG_KEY_ID` secrets (the secret key goes from `gpg` straight into `gh secret set`, never to a file or the screen) and puts the fingerprint below. Then commit `packages/layoffos-keyring` and `README.md` and push, then run the publish workflow. Keep an offline backup of the secret key and its revocation certificate (`~/.gnupg/openpgp-revocs.d/`).

Publish the fingerprint here so people can check it when they run `enable-updates.sh`:

**Signing key fingerprint:** `EEE5 8B9F 9956 C82A DF80 401C 0CF2 798D 5FEE 4EB6`

Before the key expires, extend it (`gpg --quick-set-expire "$FPR" 3y`), re-run `export-signing-key.sh`, update the secret and commit: the new `layoffos-keyring` reaches installed systems as a normal update.

### Machines installed from an older ISO

ISOs built before `layoffos-base` existed copied Layoff OS's files straight into the system, so `pacman` cannot update them. Run this once on each of those machines (after the first publish):

```sh
curl -fsSLO https://github.com/tamiz-uddin/layoffos/releases/download/repo/enable-updates.sh
sudo bash enable-updates.sh
```

It adds the repository, asks you to confirm the key fingerprint, installs `layoffos-keyring` and `layoffos-base` (taking over only the files the old ISO copied in), and removes the old copies in `/usr/local/bin` and `/etc` that would shadow the packaged ones. It then lists any live-session leftovers (the `liveuser` account, password-less sudo, autologin, archiso settings) and offers to remove them, and offers to make a fresh pacman keyring, since older installs share the keyring generated when the ISO was built.

## Boot splash

`layoffos-splash` (Plymouth `script` theme) shows the Golden Gate at dawn: the sun rises behind the bridge with boot progress (and sets on shutdown/reboot), stars fade, the logo drops in and hops, a pink-slip paper aeroplane loops across the sky, and joke status lines are typed out on the water. It also handles LUKS password prompts, questions and fsck messages.

- Script: `packages/layoffos-base/files/usr/share/plymouth/themes/layoffos-splash/layoffos-splash.script`
- Artwork is generated, not hand-drawn: edit and rerun `python3 scripts/splash/make-assets.py` (needs Pillow).
- Preview without rebooting, in an **unprivileged** container (a `--privileged` one can reach the host's `/dev/dri` and `/dev/fb0`): install `plymouth gtk3 xorg-server-xvfb`, start `Xvfb :9`, then run `plymouthd --no-daemon --kernel-command-line="splash plymouth.graphical" --tty=$(tty)` under `script` with `DISPLAY=:9`, and `plymouth --show-splash`. Add `--mode=shutdown` to see the sunset.

Apple's SF fonts are not shipped. `60-layoffos-font-aliases.conf` (in `/usr/share/fontconfig/conf.avail`, enabled in `/etc/fonts/conf.d`) maps SF Pro / SF Mono requests from the upstream theme to Inter and JetBrains Mono. It needs `ttf-inter-static`: with only the variable build, fontconfig resolves "Inter" and the SF names to other fonts.
