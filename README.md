<p align="center">
  <img src="docs/images/banner.jpg" alt="Layoff OS: Golden Gate Liquid Glass dark banner with the sunglasses mascot" width="900">
</p>

<h1 align="center">Layoff OS</h1>

<p align="center">
  <strong>Arch Linux with a Golden Gate Liquid Glass desktop.</strong><br>
  KDE Plasma 6 on Wayland, dark only, opt-in animated living wallpaper, playful personality controls, a graphical installer, and updates through pacman.
</p>

<p align="center">
  <a href="https://tamiz-uddin.github.io/layoffos/"><strong>Website</strong></a>
  &nbsp;·&nbsp;
  <a href="https://tamiz-uddin.github.io/layoffos/install.html"><strong>Install Guide</strong></a>
  &nbsp;·&nbsp;
  <a href="https://huggingface.co/datasets/tamizrabbi/layoffos"><strong>Download (Hugging Face)</strong></a>
  &nbsp;·&nbsp;
  <a href="#install">Install</a>
  &nbsp;·&nbsp;
  <a href="#updates">Updates</a>
  &nbsp;·&nbsp;
  <a href="#build-from-source">Build from source</a>
  &nbsp;·&nbsp;
  <a href="https://github.com/tamiz-uddin/layoffos/releases">Releases</a>
</p>

<p align="center">
  By Tamiz Uddin · <a href="https://tamiz.pro">tamiz.pro</a>
</p>

---

## Highlights

| | |
|---|---|
| **Golden Gate Dark** | One consistent dark look across Plasma, Kvantum, GTK 3/4, Aurorae window decorations, icons and cursors. Layoff OS ships only Golden Gate Dark; light and extra themes are removed. |
| **Liquid Glass** | Translucent panels, menus and windows. `layoffos-glass` sets transparency from Clear to Frosted to Tinted, has a Reduce Transparency mode, and offers window corner presets. |
| **macOS-style layout** | Global menu top bar, Control Center, the `LivePill` capsule (media, Focus Modes, Ghost Mode, Lite Mode, meeting-free counter and pending updates), and a centred Dock that always stays visible; maximised windows stop above it. |
| **Own apps** | `layoffos-hub` (Layoff Lounge), `layoffos-about`, `layoffos-ask` (command palette & app launcher), `layoffos-modes`, `layoffos-ghost`, `layoffos-performance`, `layoffos-updater`, `layoffos-dev-setup` and `layoffos-dropshelf` (persistent staging shelf). |
| **Smooth by default** | Automatic Lite mode on low-end GPUs or low battery, fullscreen glass pause, zram swap, `systemd-oomd`, and BFQ I/O scheduling on spinning disks. |
| **Self-healing panels** | `layoffos-restore-panels` puts the top bar and the Dock back if they go missing or drift from the Layoff OS layout. |
| **Easy install** | Boots into a live desktop; the Calamares installer offers Minimal, Standard and Developer profiles plus optional LUKS encryption and automatic driver setup. |
| **Signed updates** | Layoff OS changes arrive with `pacman -Syu` from a signed `[layoffos]` repository. Software Update tells you when they are ready. |
| **Boot splash** | The Golden Gate at dawn: the sun rises with boot progress and sets on shutdown. |

<p align="center">
  <img src="docs/images/desktop.jpg" alt="Layoff OS desktop: Golden Gate Dark with the menu bar, widgets and the Dock" width="820"><br><br>
  <img src="docs/images/boot-splash.jpg" alt="Layoff OS boot splash: the Golden Gate Bridge at dawn with the mascot" width="720">
</p>

---

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Meta+Shift+Space` | Ask Layoff OS — command palette, apps, math, mode toggles & excuses |
| `Meta+Shift+L` | Layoff Lounge (`layoffos-hub`) — day counter, excuses, OOO replies, controls & humour level |
| `Meta+Shift+Y` | DropShelf — floating drag-and-drop staging shelf |
| `Meta+Shift+G` | Ghost Mode — zero-trace privacy session toggle |
| `Meta+Shift+S` | Rectangular screenshot (also `Meta+Shift+4`) |
| `Meta+Shift+3` | Full-screen screenshot (also `Print`) |
| `Meta+V` | Clipboard history at mouse pointer |
| `Meta+Q` | Close active window |
| `Meta+Up` / `F3` | Overview (all windows & desktops) |
| `Meta+Ctrl+Arrows` | Quick-tile window left / right / top / bottom |
| `Meta+Shift+D` | Toggle Do Not Disturb |
| `Meta+Space` | KRunner quick search |

---

## Download

| Where | What you get |
|---|---|
| [Hugging Face](https://huggingface.co/datasets/tamizrabbi/layoffos) (recommended) | Fast global CDN download of the whole ISO as one file (`build-<number>`), with its `.sha256`. |
| [Internet Archive](https://archive.org/search?query=layoffos) | The whole ISO as one file (`layoffos-build-<number>`), its `.sha256`, and an automatic `.torrent`. |
| [SourceForge](https://sourceforge.net/projects/layoffos/files/) | Mirror of the whole ISO as one file, in a folder per build (`build-<number>`), with its `.sha256`. |
| [GitHub Releases](https://github.com/tamiz-uddin/layoffos/releases) | The same ISO split into parts (`.part00`, `.part01`), because GitHub limits each file to 2 GiB. |

See the [full Installation & Partitioning Guide](https://tamiz-uddin.github.io/layoffos/install.html) for multi-source `aria2c` downloads, BIOS/UEFI tips, dual-booting and LUKS encryption.

**Check the download.** Keep the `.iso` and the `.sha256` in the same folder:

```sh
sha256sum -c layoffos-*.iso.sha256
```

**Joining the GitHub parts** before checking:

```sh
iso=$(basename layoffos-*.iso.sha256 .sha256)
cat "$iso".part* > "$iso"
sha256sum -c "$iso.sha256"
```

---

## Install

**1. Write the ISO to a USB drive.** On Linux, replace `/dev/sdX` with your USB drive. Everything on it is erased:

```sh
sudo dd bs=4M if=layoffos-*.iso of=/dev/sdX status=progress oflag=sync
```

**2. Boot from the USB drive.** UEFI and legacy BIOS are both supported. The live desktop logs in by itself (live user `liveuser`, password `layoff`; this account exists only in the live session).

**3. Run the installer.** Open **Install Layoff OS** from the Dock and follow Calamares. It copies the live system, creates your user, installs GRUB and removes everything that only the live session needed. The **Software** page offers three profiles:

| Profile | What you get |
|---|---|
| Minimal | Leaves out Kate, Discover, System Monitor, Vaults, the firewall, printer and Thunderbolt settings and btop: about 100 MB less and fewer background services. For older computers. |
| Standard | Everything in the live system (the default). |
| Developer | Standard plus `base-devel` (compilers for building AUR packages). Needs internet during installation; without it you are told after the first login how to add it. |

**Try it in a virtual machine first** (QEMU with UEFI):

```sh
qemu-system-x86_64 -enable-kvm -m 4096 -smp 4 -bios /usr/share/edk2/x64/OVMF.4m.fd -cdrom layoffos-*.iso
```

Layoff OS has been tested in QEMU with 4 to 6 GB of RAM and a 30 GB disk.

---

## Updates

An installed Layoff OS updates like any Arch system:

```sh
sudo pacman -Syu
```

or open **Software Update** (also available from LivePill, Ask Layoff OS, and Layoff Lounge). A check runs every hour and shows a notification when updates are waiting. It never installs anything by itself.

```
Maintainer runs "Publish" ─► packages built and signed ─► GitHub Release "repo" ([layoffos] repository)
                                                                   │
 Your machine: hourly check ─► notification ─► Software Update ─► pacman -Syu
```

Packages are signed, and pacman refuses unsigned or altered ones. The signing key:

**Signing key fingerprint:** `EEE5 8B9F 9956 C82A DF80 401C 0CF2 798D 5FEE 4EB6`

### Machines installed from an older ISO

ISOs built before `layoffos-base` existed copied Layoff OS's files straight into the system, so pacman cannot update them. Run this once on each such machine:

```sh
curl -fsSLO https://github.com/tamiz-uddin/layoffos/releases/download/repo/enable-updates.sh
sudo bash enable-updates.sh
```

It adds the repository, asks you to confirm the key fingerprint above, installs `layoffos-keyring` and `layoffos-base` (taking over only the files the old ISO copied in) and removes old copies in `/usr/local/bin` and `/etc` that would shadow the packaged ones. It then lists live-session leftovers (the `liveuser` account, password-less sudo, autologin, archiso settings) and offers to remove them. It also offers a fresh pacman keyring, since older installs share the keyring generated when the ISO was built.

Changes to default user settings (`/etc/skel`) only reach users created after the update.

---

## What is inside

### The installed system

Calamares copies the live image, then turns it into a normal Arch install:

| Step (`etc/calamares/modules/`) | What it does |
|---|---|
| `shellprocess-remove-live-user.conf` | Deletes `liveuser` before the `users` step, so the new user gets UID 1000, and removes the archiso mkinitcpio drop-in |
| `luksbootkeyfile.conf`, `initcpiocfg.conf` | On an encrypted disk: adds a key file, so the passphrase is asked once (by GRUB), and the `sd-encrypt` boot hook |
| `packagechooser-profile.conf`, `contextualprocess.conf` | The Software page and its effect: `/usr/lib/layoffos/install-profile` removes Minimal apps or adds Developer tools (before `services-systemd` and `prepare-boot`) |
| `services-systemd.conf` | Enables NetworkManager, firewalld and desktop services; disables the live ISO's systemd-networkd stack and archiso units |
| `shellprocess-drivers.conf` | Runs `/usr/lib/layoffos/hardware_drivers.py` (`layoffos-drivers --installer`) to install NVIDIA (`nvidia-open`) or VM guest tools when online, before initramfs generation |
| `shellprocess-prepare-boot.conf` | Restores `/boot/vmlinuz-*` (stripped by `mkarchiso`), restores `fsck` hook if missing, and runs `mkinitcpio -P` before GRUB is configured |
| `shellprocess.conf` | Removes live-only config (volatile journal, no-suspend, archiso SSH/resolved/network files, autologin, NOPASSWD sudo, polkit rule, live installer pin), generates a per-install pacman keyring, uninstalls Calamares |

Everything specific to Layoff OS on an installed system comes from the `layoffos-base` package:

- Branding that overrides other packages' files (`os-release`, Breeze to Fluid Glass themes, launcher clean-up) is applied by `/usr/lib/layoffos/apply-branding`. It runs from `/usr/share/libalpm/hooks/layoffos-branding.hook` after `layoffos-base`, or any package that owns those files, is installed or upgraded.
- The boot splash is set up by `/usr/lib/layoffos/apply-splash` (Plymouth theme, `plymouth` in `/etc/mkinitcpio.conf`, initramfs rebuild). It runs from `layoffos-splash.hook` whenever the theme files or `plymouth` change.
- The update check (`/usr/lib/layoffos/update-check`) works on a private copy of the sync databases (`checkupdates`), so it never leaves the system partly upgraded. It shows each set of updates once.

The live ISO boots with syslinux on BIOS and systemd-boot on UEFI; installed systems use GRUB.

### Performance and low-end devices

Each user is in **Full** (all Golden Gate effects) or **Lite** (liquid glass, rounded corners and large animations off, faster animations). Switch in **Layoff OS Performance**, **Layoff Lounge**, or with `layoffos-performance lite|full`.

- **Automatic:** on the first login, Lite is chosen, and the user told why, on a device with less than 6 GB of RAM, fewer than 3 CPU threads, no graphics acceleration, older graphics (matched by the chip codename in the OpenGL renderer, such as IVB for Intel HD Graphics 4000, older AMD Radeon chips, or NVIDIA on nouveau), or integrated graphics drawing more than 400 million pixels a second (4K at 60 Hz, 1440p at 144 Hz). `layoffos-performance --detect` shows what it sees.
- **Battery saver:** on a laptop, Lite switches on while running on battery at 30% or less, and off again when plugged in (`layoffos-power-watch.service`).
- **Fullscreen:** the KWin script `layoffos-fullscreen-focus` unloads the glass and rounded-corner effects while a fullscreen app is active, and loads them again afterwards.
- **Dock in fullscreen apps:** KWin keeps an auto-hiding dock hidden while a fullscreen window is active. The KWin script `layoffos-fullscreen-dock` brings it back: rest the pointer on the bottom edge for half a second and keep pushing down. While the dock is shown, keys go to the desktop until you click the app again; when the dock hides, the app gets the focus back. Turn it off in Layoff OS Performance, for example for games that scroll at the screen edge.
- **Settings:** `/etc/layoffos/performance.conf` sets the thresholds and what Lite turns off; users override `[Lite]` and `[Battery]` in `~/.config/layoffos/performance.conf` (the Performance window writes it).

System settings are in `/etc/layoffos/layoffos.conf`: how often to check for updates, zram size and algorithm, when systemd-oomd closes an app that exhausts memory, journal size, and `[Personality] Humour`. Saving the file applies it (`layoffos-config.path`); values that differ from the defaults become drop-ins under `/etc/systemd/`. `layoffos-config show` prints the values in effect, and `layoffos-config set-humour full|light|off` updates the personality level directly.

Memory: zram (compressed swap in RAM) and systemd-oomd, which closes the app using the most memory when the desktop stalls, and Plasma shows a notification. Spinning hard disks use the BFQ I/O scheduler (`60-layoffos-ioschedulers.rules`).

### Drivers

Intel and AMD graphics, WiFi, Bluetooth, sound, printers (CUPS) and most other hardware use drivers in the kernel, `linux-firmware` and Mesa, loaded by udev with nothing to set up. During installation, `layoffos-drivers` (`shellprocess@drivers`) installs what remains, when there is an internet connection:

| Hardware | What is installed |
|---|---|
| NVIDIA Turing (GTX 16, RTX 20) and newer | `nvidia-open`; `kms` is removed from the mkinitcpio hooks so nouveau does not load first |
| Older NVIDIA | Nothing: nouveau, with `vulkan-nouveau`. The user is told the AUR package for NVIDIA's driver (`nvidia-580xx-dkms` or `nvidia-470xx-dkms`) |
| Broadcom WiFi with no kernel driver | `broadcom-wl-dkms`, `linux-headers` (or AUR instructions if unavailable in configured repos) |
| VirtualBox, QEMU/KVM, VMware | The guest tools |

Without internet, the first login says to run `sudo layoffos-drivers install`. `layoffos-drivers` alone lists what the computer needs.

### Fonts

Apple's SF fonts are not shipped. `60-layoffos-font-aliases.conf` (in `/usr/share/fontconfig/conf.avail`, enabled in `/etc/fonts/conf.d`) maps SF Pro and SF Mono requests from the upstream theme to Inter and JetBrains Mono. The terminal uses plain JetBrains Mono with icons from Symbols Nerd Font Mono (about 10 MB, instead of 232 MB for the patched Nerd Font family). It needs `ttf-inter-static`: with only the variable build, fontconfig resolves "Inter" and the SF names to other fonts.

### Boot splash

`layoffos-splash` is a Plymouth `script` theme. The sun rises behind the bridge with boot progress (and sets on shutdown and reboot), stars fade, the logo drops in and hops, a pink-slip paper aeroplane loops across the sky, and joke status lines are typed out on the water. It also handles LUKS password prompts, questions and fsck messages.

- Script: `packages/layoffos-base/files/usr/share/plymouth/themes/layoffos-splash/layoffos-splash.script`
- Artwork is generated, not hand-drawn: edit and rerun `python3 scripts/splash/make-assets.py` (needs Pillow).
- Preview without rebooting, in an **unprivileged** container (a `--privileged` one can reach the host's `/dev/dri` and `/dev/fb0`): install `plymouth gtk3 xorg-server-xvfb`, start `Xvfb :9`, then run `plymouthd --no-daemon --kernel-command-line="splash plymouth.graphical" --tty=$(tty)` under `script` with `DISPLAY=:9`, and `plymouth --show-splash`. Add `--mode=shutdown` to see the sunset.
- The script's `HUMOUR = "full";` line is set by `apply-splash` from `/etc/layoffos/layoffos.conf`. About one boot in forty opens with a rare line in gold.

### Lock, login, splash and logout screens

The jokes for these screens live in one place, `org.layoffos.glass/Jokes.js` (under `/usr/lib/qt6/qml`), so the tone is the same everywhere. The animated desktop wallpaper shimmer and stars are opt-in in Desktop Wallpaper settings; the paper aeroplane stays on unless `Humour` is reduced or Lite mode is active.

| Screen | What it adds |
|---|---|
| Lock screen | One-liners that follow the time and day (9 AM, Friday, late night), "Days without a meeting", a funnier wrong-password message with a shaking card, confetti after five clicks on the badge, and a paper plane that crosses the sky now and then while the screen is idle |
| Login (SDDM) | A greeting with the user's first name and the days since installation, and a different office status on the badge at each visit |
| Plasma splash | `splash/Splash.qml` in the global theme: one line per startup stage, a six-step progress bar, the logo hopping, a paper plane |
| Logout | One line above Plasma's buttons |
| Notifications, terminal | Battery-saver notifications get a line; new fish terminals print one from `/usr/share/layoffos/quotes.txt` (`layoffos-quote` — also supports `--excuse`, `--ooo` and `--status`) |

Plasma 6 loads the lock and logout screens from its shell package only, so a global theme cannot change them. `apply-branding` patches Plasma's own `LockScreenUi.qml` and `Logout.qml` after every Plasma update (`layoffos-branding.hook`): it adds the decorative layer and wraps two messages, and leaves Plasma's unlocking code alone. If an update changes the places it patches, it keeps Plasma's own screen and prints a warning.

`[Personality] Humour` in `/etc/layoffos/layoffos.conf` is `full`, `light` (a few kind lines, standard error messages, no easter eggs) or `off` (standard wording everywhere). `layoffos-config apply` publishes it as `/var/lib/layoffos/humour-light` or `humour-off` for the QML screens, and rebuilds the boot image for the splash. Animations also stop while the Lite profile is on. The day count uses the date of `/var/lib/layoffos/installed`, set by the installer.

---

## Build from source

### Prerequisites

- A Linux host with **Git** and **Docker** installed and running (`sudo systemctl enable --now docker`).
- About 15 GB of free disk space (for `work/`, `aur-repo/` and the output `.iso`).

### Step 1: Clone the repository

```sh
git clone https://github.com/tamiz-uddin/layoffos.git
cd layoffos
```

### Step 2: Start the privileged build container

`mkarchiso` mounts `/proc`, `/sys` and `/dev` inside a chroot, so the container **must** be started with `--privileged` and named `layoffos-build`.

- **Standard** (uses all host CPU and RAM):
  ```sh
  docker run -d --privileged --name layoffos-build -v "$PWD:/work" archlinux:latest tail -f /dev/null
  ```
- **Resource-limited** (recommended on laptops, to keep the desktop responsive):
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
  ISO compression is CPU-bound: on a 12-thread CPU, `--cpus="8.0"` or `"9.0"` with `--memory="8g"` builds faster and still leaves the desktop usable.

### Step 3: Build the packages

Builds `ttf-inter`, `macos-golden-gate-kde`, `calamares`, `yay-bin`, `layoffos-keyring` (when `layoffos.gpg` is present) and `layoffos-base` into `aur-repo/x86_64/` and generates the local `layoffos` pacman database. Packages already in `aur-repo/x86_64/` are skipped.

```sh
docker exec layoffos-build bash /work/scripts/build-packages.sh
```

### Step 4: Build the ISO

```sh
bash scripts/build-iso.sh
# Output: out/layoffos-YYYY.MM.DD-x86_64.iso
```

### Step 5: Test or write the ISO

Use the QEMU and `dd` commands from [Install](#install), with `out/layoffos-*.iso`.

### Making changes

Where a change goes:

- Apps, branding, boot splash, default user settings (`/etc/skel`), system tuning: `packages/layoffos-base/files/`. These reach installed systems through updates.
- Anything only the live ISO needs (Calamares, live user, archiso services): `profile/airootfs/`. Installed systems never see later changes made here.

`layoffos-base` needs no version bump: its version is `<date of last commit>.r<commit count>` (plus `.dev<timestamp>` for uncommitted changes), so `build-packages.sh` rebuilds it after every commit.

1. Pull the latest changes if you work on more than one machine:
   ```sh
   git pull
   ```
2. If you edited a `PKGBUILD` (for example `aur/macos-golden-gate-kde/PKGBUILD`), delete its old `.pkg.tar.zst*` **inside** the container (`aur-repo/` is owned by root), then rebuild:
   ```sh
   docker start layoffos-build
   docker exec layoffos-build bash -c 'rm -f /work/aur-repo/x86_64/macos-golden-gate-kde-*.pkg.tar.zst*'
   docker exec layoffos-build bash /work/scripts/build-packages.sh
   ```
3. Rebuild the ISO:
   ```sh
   bash scripts/build-iso.sh
   ```
4. Commit and push the source and config changes (`out/`, `work/` and `aur-repo/` are gitignored):
   ```sh
   git add -A && git commit -m "Describe your change" && git push origin main
   ```

---

## Releasing (maintainers)

There are five workflows in `.github/workflows/`: `ci.yml` runs automatically on pushes to `main` and pull requests; the release and deployment workflows run when dispatched (`build-iso.yml` dispatches `mirror-iso.yml` after publishing a release).

### Build an ISO in the cloud

Actions > **Build Layoff OS ISO** > Run workflow, or `gh workflow run build-iso.yml`. Inputs:

| Input | Default | Effect |
|---|---|---|
| `rebuild_golden_gate` | off | Force-rebuild the Golden Gate theme package before building the ISO |
| `upload_artifact` | off | Also upload the ISO as a 7-day GitHub Actions artifact (`layoffos-iso`) |
| `publish_release` | on | Publish a GitHub Release `build-<run number>` with the ISO in parts |
| `publish_huggingface` | on | Upload the whole ISO and its `.sha256` to Hugging Face Datasets |
| `publish_sourceforge` | on | Upload the whole ISO and its `.sha256` to SourceForge, folder `build-<run number>` |
| `publish_archive` | on | Upload the whole ISO and its `.sha256` to Internet Archive (`layoffos-build-<run number>`) |

- `aur-repo/` is cached with `actions/cache@v4`, so `calamares` only compiles on a cache miss (or when its `PKGBUILD` / `kpmcore-26.12.patch` changes).
- Downloaded Arch packages are cached between builds (`pacman-cache/`, trimmed to the newest version of each package).
- After publishing the GitHub Release, `build-iso.yml` dispatches `mirror-iso.yml` to upload the ISO in parallel to Hugging Face, SourceForge and Internet Archive and update the release notes.

### Mirror an existing ISO release

Actions > **Sync ISO to Mirrors (Hugging Face, SourceForge & Internet Archive)** > Run workflow, or `gh workflow run mirror-iso.yml -f tag=build-<N>`. Leave `tag` empty to mirror the latest `build-*` release.

### Publish the website

Actions > **Publish Layoff OS website** > Run workflow, or `gh workflow run pages.yml`. It publishes `site/*.html` with the screenshots from `docs/images/` (and `.nojekyll`) to https://tamiz-uddin.github.io/layoffos/. The pages read the newest `build-<number>` release from the GitHub API and update the Hugging Face, Internet Archive, SourceForge and `aria2c` links automatically.

### Publish updates

Actions > **Publish Layoff OS package repository** > Run workflow, or `gh workflow run publish-repo.yml`. It builds with `scripts/build-packages.sh`, signs every package and the database, and uploads them to the `repo` release with `scripts/publish-repo.sh`. The previous version of each package stays available for rollback (`sudo pacman -U <url>`).

ISOs built after the signing key was exported include `layoffos-keyring` and this in `/etc/pacman.conf`:

```ini
[layoffos]
SigLevel = Required
Server = https://github.com/tamiz-uddin/layoffos/releases/download/repo
```

### One-time setup: the signing key

Use a dedicated key without a passphrase (CI signs unattended). On your own machine, with `gh` logged in:

```sh
bash scripts/setup-signing-key.sh
```

It creates the key in your GnuPG keyring, writes the public key into `packages/layoffos-keyring/`, sets the `LAYOFFOS_GPG_PRIVATE_KEY` and `LAYOFFOS_GPG_KEY_ID` secrets (the secret key goes from `gpg` straight into `gh secret set`, never to a file or the screen) and writes the fingerprint into this README. Then commit `packages/layoffos-keyring` and `README.md`, push, and run the publish workflow. Keep an offline backup of the secret key and its revocation certificate (`~/.gnupg/openpgp-revocs.d/`).

Before the key expires, extend it (`gpg --quick-set-expire "$FPR" 3y`), rerun `export-signing-key.sh`, update the secret and commit: the new `layoffos-keyring` reaches installed systems as a normal update.

### One-time setup: Hugging Face upload

Set the `HF_TOKEN` GitHub Actions secret (a Hugging Face write token) and optionally the `HF_DATASET_REPO` repository variable (defaults to `tamizrabbi/layoffos`).

### One-time setup: Internet Archive upload

```sh
bash scripts/setup-archive-key.sh
```

It prompts for your Internet Archive S3 Access Key and Secret Key (from https://archive.org/account/s3.php), stores them directly in the `IA_ACCESS_KEY_ID` and `IA_SECRET_ACCESS_KEY` GitHub Actions secrets, and sets `IA_ITEM_PREFIX` (default `layoffos`, producing items like `layoffos-build-4`).

### One-time setup: SourceForge upload

```sh
bash scripts/setup-sourceforge-key.sh <sourceforge-username>
```

It creates an SSH key used only by CI, stores it as the `SF_SSH_KEY` secret (not printed, then deleted locally), sets the `SF_USER` variable and writes the public key to `~/.cache/layoffos/sourceforge-ci-key.pub`. Add that line under SourceForge > Account Settings > SSH Settings. The workflow pins SourceForge's SSH host keys, checked against SourceForge's published fingerprints.

---

## Project layout

```
.github/workflows/
  ci.yml                shellcheck, Python compile, Calamares YAML & unit tests (on push/PR)
  build-iso.yml         ISO build, GitHub Release and mirror dispatch (run by hand)
  mirror-iso.yml        mirrors a release ISO to Hugging Face, SourceForge & Internet Archive
  publish-repo.yml      builds, signs and publishes the [layoffos] package repository (run by hand)
  pages.yml             publishes the website in site/ to GitHub Pages (run by hand)
profile/                archiso profile (the ISO definition)
  profiledef.sh         ISO metadata and branding
  packages.x86_64       package list
  pacman.conf           repositories (Arch core/extra and the local layoffos repo)
  airootfs/             live-ISO-only overlay (Calamares, live user, archiso services)
  grub/ syslinux/ efiboot/   bootloader configs
packages/
  layoffos-base/        Layoff OS's own package: apps, branding, boot splash, /etc/skel defaults
    files/              the package's files, laid out as on the target filesystem
  layoffos-keyring/     public key(s) that sign the [layoffos] repository
aur/                    AUR PKGBUILD sources (Calamares, Golden Gate Liquid KDE, Inter fonts, yay-bin)
aur-repo/x86_64/        built packages and repo database (local pacman repo)
docs/images/            screenshots used in this README and on the website
site/                   the website (index.html and install.html; images are added by pages.yml)
scripts/
  build-packages.sh     builds the packages inside the Arch container
  build-iso.sh          builds the final ISO inside the Arch container
  publish-repo.sh       uploads the signed repository to the "repo" GitHub Release (CI)
  release-notes.sh      updates GitHub Release notes with mirror links
  enable-updates.sh     one-time switch to package updates for machines from older ISOs
  export-signing-key.sh       writes the public signing key into packages/layoffos-keyring/
  setup-signing-key.sh        one-time: creates the signing key, sets the GitHub secrets
  setup-archive-key.sh        one-time: sets Internet Archive S3 secrets for ISO upload
  setup-sourceforge-key.sh    one-time: CI key for uploading ISOs to SourceForge
  splash/make-assets.py       generates Plymouth boot splash artwork
tests/                  unit tests for layoffos-base apps, branding, Calamares, site and theme sync
```

---

<p align="center">
  Layoff OS is built on Arch Linux and KDE Plasma, and is not affiliated with either.<br>
  Made by Tamiz Uddin · <a href="https://tamiz.pro">tamiz.pro</a>
</p>
