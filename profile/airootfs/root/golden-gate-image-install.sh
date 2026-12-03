#!/usr/bin/env bash
# Layoff OS — installs macOS Golden Gate Liquid KDE into the live image.
# Called from customize_airootfs.sh (chrooted, at ISO build time).
#
#  1. Runs the pinned Golden Gate installer headlessly for `liveuser`
#     (compiled plasmoids + KWin effects, themes, icons, fonts, sounds,
#     Plymouth splash). Session-only work (apply + dock/menu-bar layout)
#     is deferred to first login: /usr/local/bin/layoffos-golden-gate-session.
#  2. Keeps only the Golden Gate wallpaper (light + dark variants).
#  3. Seeds /etc/skel from the result so every user created later
#     (Calamares installs) gets the same desktop.
set -euo pipefail

GG=/opt/golden-gate
LIVE_HOME=/home/liveuser
LOG=/var/log/layoffos-golden-gate-install.log

log() { echo "[golden-gate] $*"; }

if [[ ! -f "$GG/src/scripts/installer_backend.py" ]]; then
    echo "[golden-gate] $GG is missing; run scripts/golden-gate/fetch.sh before building" >&2
    exit 1
fi

# ── Plymouth: add the initramfs hook for the live ISO and installed systems ──
if ! grep -qE '^HOOKS=.*\bplymouth\b' /etc/mkinitcpio.conf.d/archiso.conf; then
    sed -i -E 's/^HOOKS=\(base udev /HOOKS=(base udev plymouth /; s/ modconf / modconf kms /' \
        /etc/mkinitcpio.conf.d/archiso.conf
fi
if ! grep -qE '^HOOKS=.*\bplymouth\b' /etc/mkinitcpio.conf; then
    sed -i -E 's/^HOOKS=\(base (udev|systemd) /HOOKS=(base \1 plymouth /' /etc/mkinitcpio.conf
fi

# ── Headless install as liveuser ──
chown -R liveuser:liveuser "$GG"
log "running installer (log: $LOG)"
(
    cd "$GG"
    sudo -u liveuser dbus-run-session -- env \
        HOME="$LIVE_HOME" \
        LAYOFFOS_IMAGE_BUILD=1 \
        GOLDEN_GATE_TAHOE_SOURCE="$GG" \
        MAC_TAHOE_NO_UPDATE_CHECK=true \
        MTTKDE_NO_CONFIRM=1 \
        MTTKDE_SKIP_PLASMA_CHECK=1 \
        MTTKDE_NO_GRUB_MODIFY=1 \
        sudo -E ./src/scripts/installer_backend.py install --auto --no-apply-theme
) >"$LOG" 2>&1 || {
    tail -n 60 "$LOG" >&2
    echo "[golden-gate] installer failed" >&2
    exit 1
}
grep -E '\[(Error|Warning)\]' "$LOG" || true

# ── Only the Golden Gate wallpaper (light + dark) ──
wp="$LIVE_HOME/.local/share/wallpapers"
find "$wp" -mindepth 1 -maxdepth 1 ! -name MacGoldenGate -exec rm -rf {} +
install -d /usr/share/wallpapers
cp -a "$wp/MacGoldenGate" /usr/share/wallpapers/MacGoldenGate
chown -R root:root /usr/share/wallpapers/MacGoldenGate

# ── Scheduled light/dark switching (cron) ──
mkdir -p "$LIVE_HOME/.local/state/layoffos"
crontab -u liveuser -l 2>/dev/null >"$LIVE_HOME/.local/state/layoffos/crontab.in" || true

# ── Seed /etc/skel for users created after installation ──
log "seeding /etc/skel"
for d in .config .local .themes; do
    [[ -d "$LIVE_HOME/$d" ]] || continue
    rsync -a --exclude 'state/mac-tahoe-liquid-kde/runs/' "$LIVE_HOME/$d/" "/etc/skel/$d/"
done
chown -R root:root /etc/skel
# Absolute home paths become a placeholder; the first-login script rewrites them.
grep -rlIF "$LIVE_HOME" /etc/skel | while IFS= read -r f; do
    sed -i "s|$LIVE_HOME|@HOME@|g" "$f"
done

# ── Shared engine: root-owned, writable by admins (wheel) for Settings ──
chown -R root:wheel "$GG"
chmod -R g+rwX "$GG"
find "$GG" -type d -exec chmod g+s {} +
chown -R liveuser:liveuser "$LIVE_HOME"
log "done"
