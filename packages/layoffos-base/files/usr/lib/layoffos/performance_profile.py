"""Layoff OS performance profile: "full" (all effects) or "lite" (low-end devices).

Lite switches off the compositor effects that cost the most on weak graphics
and little memory: the liquid glass shader, rounded corners and the bigger
window animations, and makes the remaining animations faster. Nothing is
uninstalled; "full" puts every value back.

What Lite does, and when a device gets it automatically, is set in
/etc/layoffos/performance.conf. A user's own ~/.config/layoffos/performance.conf
can change the [Lite] section for that user (the Performance window writes it).

The profile is stored per user in $XDG_STATE_HOME/layoffos/performance. On a
laptop, Lite can also switch on by itself while the battery is low ([Battery]);
that is temporary and marked by the file battery-lite next to it. Other Layoff
OS scripts call is_lite() and lite_keys() so they do not switch effects back on.
"""
from __future__ import annotations

import configparser
import json
import os
import re
import subprocess
from dataclasses import dataclass, fields
from pathlib import Path

from kconfig_io import atomic_write_ini, read_ini, write_kde_entries

SYSTEM_CONFIG = Path("/etc/layoffos/performance.conf")
SOFTWARE_RENDERERS = re.compile(r"llvmpipe|softpipe|swrast|software rasterizer", re.IGNORECASE)
# Graphics too slow for the full effects, matched as whole words against
# KWin's OpenGL vendor and renderer strings. Mesa puts the chip's codename
# there: "Mesa Intel(R) HD Graphics 4000 (IVB GT2)", "AMD CEDAR (DRM ...)",
# "AMD Radeon R3 Graphics (radeonsi, mullins, ...)". "nouveau" is the
# open-source NVIDIA driver, which runs many cards at a low clock.
DEFAULT_LOW_END_GPUS = (
    "ILK SNB IVB HSW BYT BSW APL GLK "
    "RS880 RV710 RV730 RV770 CEDAR REDWOOD JUNIPER CYPRESS PALM SUMO SUMO2 ARUBA "
    "CAICOS TURKS BARTS kabini mullins stoney nouveau"
)
# Graphics built into the processor, for the screen-size check. Intel's Arc
# cards are discrete, so they are excluded in code.
DEFAULT_INTEGRATED_GPUS = (
    "Intel carrizo stoney kabini mullins raven raven2 picasso renoir lucienne "
    "cezanne barcelo rembrandt mendocino vangogh phoenix raphael gfx1150 gfx1151 gfx1152"
)
_DISCRETE_INTEL = re.compile(r"\bArc\b|\(DG\d|\(BMG", re.IGNORECASE)


@dataclass
class PerfConfig:
    # [Auto]: first-login detection. Only the system file sets these.
    auto_enabled: bool = True
    min_ram_gb: float = 6.0
    min_cpu_threads: int = 3
    detect_software_rendering: bool = True
    low_end_gpus: str = DEFAULT_LOW_END_GPUS
    integrated_gpus: str = DEFAULT_INTEGRATED_GPUS
    # Integrated graphics drawing more than this many million pixels a second
    # (all screens, width x height x refresh) get Lite: 4K at 60 Hz is 498,
    # 2560x1440 at 144 Hz 531, 1920x1080 at 60 Hz 124. 0 turns the check off.
    integrated_max_mpx_per_sec: int = 400
    # [Lite]: True keeps that effect on in Lite.
    liquid_glass: bool = False
    rounded_corners: bool = False
    magic_lamp: bool = False
    control_center_dock_animations: bool = False
    # KDE AnimationDurationFactor in Lite: 1.0 unchanged, 0.5 twice as fast, 0 none.
    animation_duration: float = 0.5
    skip_desktop_widgets: bool = True
    # [Battery]: Lite while on battery at or below this charge (100 = always on battery).
    battery_enabled: bool = True
    battery_below_percent: int = 30


# (section, ini key, dataclass field) for every config file key.
_KEYS: tuple[tuple[str, str, str], ...] = (
    ("Auto", "Enabled", "auto_enabled"),
    ("Auto", "MinRamGB", "min_ram_gb"),
    ("Auto", "MinCpuThreads", "min_cpu_threads"),
    ("Auto", "DetectSoftwareRendering", "detect_software_rendering"),
    ("Auto", "LowEndGraphics", "low_end_gpus"),
    ("Auto", "IntegratedGraphics", "integrated_gpus"),
    ("Auto", "IntegratedMaxMegapixelsPerSecond", "integrated_max_mpx_per_sec"),
    ("Lite", "LiquidGlass", "liquid_glass"),
    ("Lite", "RoundedCorners", "rounded_corners"),
    ("Lite", "MagicLamp", "magic_lamp"),
    ("Lite", "ControlCenterAndDockAnimations", "control_center_dock_animations"),
    ("Lite", "AnimationDuration", "animation_duration"),
    ("Lite", "SkipDesktopWidgets", "skip_desktop_widgets"),
    ("Battery", "Enabled", "battery_enabled"),
    ("Battery", "BelowPercent", "battery_below_percent"),
)
# Sections a user's own file may set.
USER_SECTIONS: tuple[str, ...] = ("Lite", "Battery")

# Every KDE key Lite can manage: (file, group, key).
_EFFECT_KEYS: tuple[tuple[str, str, str, str], ...] = (
    # (file, group, key, PerfConfig field that keeps it on)
    ("kwinrc", "Plugins", "liquidglassEnabled", "liquid_glass"),
    ("kwinrc", "Plugins", "kwin4_effect_shapecornersEnabled", "rounded_corners"),
    ("kwinrc", "Plugins", "magiclampEnabled", "magic_lamp"),
    ("kwinrc", "Plugins", "mttkde_controlcenter_transitionEnabled", "control_center_dock_animations"),
    ("kwinrc", "Plugins", "mttkde_dock_flushEnabled", "control_center_dock_animations"),
)
_ANIMATION_KEY = ("kdeglobals", "KDE", "AnimationDurationFactor")
CANDIDATE_KEYS: tuple[tuple[str, str, str], ...] = tuple(k[:3] for k in _EFFECT_KEYS) + (_ANIMATION_KEY,)


def _parse_bool(raw: str, default: bool) -> bool:
    v = raw.strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return default


def _read_conf(path: Path) -> configparser.ConfigParser:
    cp = configparser.ConfigParser(interpolation=None, strict=False, inline_comment_prefixes=("#", ";"))
    cp.optionxform = str
    if path.is_file():
        try:
            cp.read(path, encoding="utf-8")
        except (configparser.Error, UnicodeDecodeError, OSError):
            pass
    return cp


def _apply_conf(conf: PerfConfig, cp: configparser.ConfigParser, sections: tuple[str, ...]) -> None:
    for section, key, field in _KEYS:
        if section not in sections or not cp.has_option(section, key):
            continue
        raw = cp.get(section, key)
        cur = getattr(conf, field)
        try:
            if isinstance(cur, str):
                val: object = " ".join(raw.replace(",", " ").split())
            elif isinstance(cur, bool):
                val = _parse_bool(raw, cur)
            elif isinstance(cur, int):
                val = max(1, int(raw))
            else:
                val = float(raw)
        except ValueError:
            continue
        if field == "animation_duration":
            val = max(0.0, min(1.0, float(val)))
        elif field == "min_ram_gb":
            val = max(0.0, float(val))
        elif field == "integrated_max_mpx_per_sec":
            val = max(0, int(raw)) if raw.strip().lstrip("-").isdigit() else cur
        elif field == "battery_below_percent":
            val = max(1, min(100, int(val)))
        setattr(conf, field, val)


def user_config_path(cfg: Path | None = None) -> Path:
    return (cfg or config_dir()) / "layoffos" / "performance.conf"


def load_config(*, system: Path | None = None, cfg: Path | None = None) -> PerfConfig:
    """System defaults, then the user's [Lite] and [Battery] choices on top."""
    conf = PerfConfig()
    _apply_conf(conf, _read_conf(system or SYSTEM_CONFIG), ("Auto",) + USER_SECTIONS)
    _apply_conf(conf, _read_conf(user_config_path(cfg)), USER_SECTIONS)
    return conf


def save_user_config(conf: PerfConfig, *, cfg: Path | None = None) -> None:
    """Write the user's [Lite] and [Battery] choices to ~/.config/layoffos/performance.conf."""
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    for section, key, field in _KEYS:
        if section not in USER_SECTIONS:
            continue
        if not cp.has_section(section):
            cp.add_section(section)
        val = getattr(conf, field)
        cp.set(section, key, ("true" if val else "false") if isinstance(val, bool) else f"{val:g}")
    atomic_write_ini(user_config_path(cfg), cp)


def reset_user_config(*, cfg: Path | None = None) -> None:
    try:
        user_config_path(cfg).unlink()
    except OSError:
        pass


def lite_settings(conf: PerfConfig) -> list[tuple[str, str, str, str]]:
    """The (file, group, key, value) Lite sets with this configuration."""
    out = [(f, g, k, "false") for f, g, k, field in _EFFECT_KEYS if not getattr(conf, field)]
    if conf.animation_duration < 1.0:
        out.append((*_ANIMATION_KEY, f"{conf.animation_duration:g}"))
    return out


def lite_keys(conf: PerfConfig | None = None) -> frozenset[tuple[str, str, str]]:
    """Keys Lite owns; sync-user-configs leaves them alone while Lite is active."""
    return frozenset((f, g, k) for f, g, k, _ in lite_settings(conf or load_config()))


def state_dir(base: Path | None = None) -> Path:
    root = base or Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local/state"))
    return root / "layoffos"


def config_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))


def current_profile(base: Path | None = None) -> str | None:
    """'lite', 'full', or None when not decided yet."""
    try:
        value = (state_dir(base) / "performance").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value if value in ("lite", "full") else None


def battery_lite_active(base: Path | None = None) -> bool:
    return (state_dir(base) / "battery-lite").exists()


def is_lite(base: Path | None = None) -> bool:
    """Lite is in effect: chosen by the user, or switched on for a low battery."""
    return current_profile(base) == "lite" or battery_lite_active(base)


def save_profile(profile: str, base: Path | None) -> None:
    d = state_dir(base)
    d.mkdir(parents=True, exist_ok=True)
    (d / "performance").write_text(profile + "\n", encoding="utf-8")


def _apply(entries_by_file: dict[str, list[tuple[str, str, str | None]]], cfg: Path) -> bool:
    changed = False
    for name, entries in entries_by_file.items():
        current = read_ini(cfg / name)
        todo = []
        for group, key, value in entries:
            have = current.get(group, key) if current.has_option(group, key) else None
            if have != value:
                todo.append((group, key, value))
        if todo:
            write_kde_entries(cfg / name, todo)
            changed = True
    return changed


def _load_prev(prev_file: Path) -> dict[str, str | None] | None:
    if not prev_file.is_file():
        return None
    try:
        data = json.loads(prev_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def apply_lite(
    *,
    conf: PerfConfig | None = None,
    base: Path | None = None,
    cfg: Path | None = None,
    remember: bool = True,
) -> bool:
    """Switch to Lite, or re-apply it after its configuration changed.

    The first switch saves every value Lite may replace. Keys the current
    configuration keeps on get their saved value back. remember=False is the
    temporary battery Lite: the user's chosen profile stays as it is.
    Returns True if a file changed.
    """
    conf = conf or load_config(cfg=cfg)
    cfg = cfg or config_dir()
    prev_file = state_dir(base) / "performance-prev.json"
    prev = _load_prev(prev_file)
    if prev is None:
        prev = {}
        for name, group, key in CANDIDATE_KEYS:
            cp = read_ini(cfg / name)
            prev[f"{name}::{group}::{key}"] = cp.get(group, key) if cp.has_option(group, key) else None
        prev_file.parent.mkdir(parents=True, exist_ok=True)
        prev_file.write_text(json.dumps(prev, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    wanted = {(f, g, k): v for f, g, k, v in lite_settings(conf)}
    by_file: dict[str, list[tuple[str, str, str | None]]] = {}
    for name, group, key in CANDIDATE_KEYS:
        if (name, group, key) in wanted:
            value = wanted[(name, group, key)]
        else:
            state_key = f"{name}::{group}::{key}"
            if state_key not in prev:
                continue
            value = prev[state_key]
        by_file.setdefault(name, []).append((group, key, value))
    changed = _apply(by_file, cfg)
    if remember:
        save_profile("lite", base)
    else:
        (state_dir(base) / "battery-lite").touch()
    return changed


def apply_full(
    *,
    base: Path | None = None,
    cfg: Path | None = None,
    skel: Path | None = None,
    remember: bool = True,
) -> bool:
    """Switch to Full: restore the values Lite replaced.

    Without saved values (state lost while in Lite) the Layoff OS defaults
    from /etc/skel are used. Already in Full, nothing is touched.
    remember=False ends a battery Lite without recording a choice.
    """
    cfg = cfg or config_dir()
    skel = skel or Path("/etc/skel/.config")
    prev_file = state_dir(base) / "performance-prev.json"
    prev = _load_prev(prev_file)
    if prev is None and not is_lite(base):
        if remember:
            save_profile("full", base)
        return False

    by_file: dict[str, list[tuple[str, str, str | None]]] = {}
    for name, group, key in CANDIDATE_KEYS:
        state_key = f"{name}::{group}::{key}"
        if prev is not None and state_key in prev:
            value = prev[state_key]
        else:
            skel_cp = read_ini(skel / name)
            value = skel_cp.get(group, key) if skel_cp.has_option(group, key) else None
        by_file.setdefault(name, []).append((group, key, value))
    changed = _apply(by_file, cfg)
    for f in (prev_file, state_dir(base) / "battery-lite"):
        try:
            f.unlink()
        except OSError:
            pass
    if remember:
        save_profile("full", base)
    return changed


def _run(cmd: list[str]) -> str | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=8, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout if out.returncode == 0 else None


def mem_total_kib(meminfo: Path = Path("/proc/meminfo")) -> int | None:
    try:
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return None


def detect_low_end(
    conf: PerfConfig | None = None,
    *,
    mem_kib: int | None = None,
    cpus: int | None = None,
    kwin_info: str | None = None,
) -> tuple[bool | None, str]:
    """Decide whether this device needs Lite.

    Returns (True, reason), (False, "") or (None, "") when it cannot tell yet
    (KWin not answering), so the caller asks again at the next login.
    """
    conf = conf or PerfConfig()
    mem_kib = mem_total_kib() if mem_kib is None else mem_kib
    cpus = (os.cpu_count() or 0) if cpus is None else cpus
    if mem_kib is not None and mem_kib < conf.min_ram_gb * 1024 * 1024:
        return True, f"it has {round(mem_kib / 1024 / 1024)} GB of memory"
    if 0 < cpus < conf.min_cpu_threads:
        return True, f"its processor has {cpus} threads"
    if kwin_info is None:
        kwin_info = _run(["qdbus6", "org.kde.KWin", "/KWin", "org.kde.KWin.supportInformation"])
    if kwin_info is None:
        return None, ""
    vendor, renderer = gl_strings(kwin_info)
    gl = f"{vendor} {renderer}"
    if conf.detect_software_rendering and SOFTWARE_RENDERERS.search(gl):
        return True, "it has no working graphics acceleration"
    word = _match_word(conf.low_end_gpus, gl)
    if word:
        return True, f"its graphics ({renderer or vendor}) are too slow for the full effects"
    if conf.integrated_max_mpx_per_sec and is_integrated(conf, gl):
        rate = screen_pixel_rate(kwin_info)
        if rate > conf.integrated_max_mpx_per_sec * 1_000_000:
            return True, "its built-in graphics drive a very large or very fast screen"
    return False, ""


SOFTWARE_DRM_DRIVERS = frozenset({
    "bochs-drm", "bochs", "simpledrm", "cirrus", "qxl",
    "vboxvideo", "hyperv_drm", "efifb", "vesafb", "udl", "gm12u320",
})


def detect_drm_software(drm_dir: Path = Path("/sys/class/drm")) -> bool:
    """Return True when DRM exposes only unaccelerated/software display drivers."""
    if not drm_dir.is_dir():
        return False
    try:
        entries = list(drm_dir.iterdir())
    except OSError:
        return False
    cards = [p for p in entries if re.fullmatch(r"card\d+", p.name)]
    if not cards:
        return False
    if not any(p.name.startswith("renderD") for p in entries):
        return True
    drivers: list[str] = []
    for card in cards:
        driver = ""
        uevent = card / "device" / "uevent"
        if uevent.is_file():
            try:
                for line in uevent.read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.startswith("DRIVER="):
                        driver = line.split("=", 1)[1].strip()
                        break
            except OSError:
                pass
        if not driver:
            drv_link = card / "device" / "driver"
            try:
                if drv_link.is_symlink() or drv_link.exists():
                    driver = drv_link.resolve().name
            except OSError:
                pass
        if driver:
            drivers.append(driver)
    return bool(drivers) and all(d in SOFTWARE_DRM_DRIVERS for d in drivers)


def detect_low_end_pre_session(
    conf: PerfConfig | None = None,
    *,
    mem_kib: int | None = None,
    cpus: int | None = None,
    drm_dir: Path = Path("/sys/class/drm"),
) -> tuple[bool, str]:
    """Fast pre-KWin check using only RAM, CPU threads, and /sys/class/drm.

    Returns (True, reason) when Lite must be enabled before kwin_wayland starts,
    or (False, "") to defer the OpenGL/iGPU screen-rate check to post-KWin auto.
    """
    conf = conf or PerfConfig()
    mem_kib = mem_total_kib() if mem_kib is None else mem_kib
    cpus = (os.cpu_count() or 0) if cpus is None else cpus
    if mem_kib is not None and mem_kib < conf.min_ram_gb * 1024 * 1024:
        return True, f"it has {round(mem_kib / 1024 / 1024)} GB of memory"
    if 0 < cpus < conf.min_cpu_threads:
        return True, f"its processor has {cpus} threads"
    if conf.detect_software_rendering and detect_drm_software(drm_dir):
        return True, "it has no working graphics acceleration"
    return False, ""


def gl_strings(kwin_info: str) -> tuple[str, str]:
    """The OpenGL vendor and renderer strings from KWin's support information."""
    vendor = renderer = ""
    for line in kwin_info.splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "OpenGL vendor string":
            vendor = value.strip()
        elif key.strip() == "OpenGL renderer string":
            renderer = value.strip()
    return vendor, renderer


def _match_word(words: str, text: str) -> str | None:
    for w in words.split():
        if re.search(rf"(?<![\w-]){re.escape(w)}(?![\w-])", text, re.IGNORECASE):
            return w
    return None


def is_integrated(conf: PerfConfig, gl: str) -> bool:
    if _DISCRETE_INTEL.search(gl):
        return False
    return _match_word(conf.integrated_gpus, gl) is not None


def screen_pixel_rate(kwin_info: str) -> float:
    """Pixels drawn per second over all enabled screens (device pixels)."""
    total = 0.0
    for block in re.split(r"^Screen \d+:", kwin_info, flags=re.MULTILINE)[1:]:
        block = block.split("\n\n", 1)[0]
        if re.search(r"^Enabled:\s*0\s*$", block, re.MULTILINE):
            continue
        geo = re.search(r"^Geometry:.*?(\d+)x(\d+)\s*$", block, re.MULTILINE)
        rate = re.search(r"^Refresh Rate:\s*(\d+)", block, re.MULTILINE)
        scale = re.search(r"^Scale:\s*([\d.]+)", block, re.MULTILINE)
        if not geo or not rate:
            continue
        s = float(scale.group(1)) if scale else 1.0
        # KWin gives the geometry in logical pixels and the refresh rate in mHz.
        total += int(geo.group(1)) * s * int(geo.group(2)) * s * int(rate.group(1)) / 1000
    return total


def config_as_dict(conf: PerfConfig) -> dict[str, object]:
    return {f.name: getattr(conf, f.name) for f in fields(conf)}


# --- Battery -----------------------------------------------------------------

def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def power_state(sysfs: Path = Path("/sys/class/power_supply")) -> tuple[bool | None, int | None]:
    """(on battery, battery charge in %), or (None, None) without a system battery.

    Batteries of devices such as mice (scope=Device) are ignored.
    """
    try:
        entries = sorted(sysfs.iterdir())
    except OSError:
        return None, None
    ac_online: bool | None = None
    charges: list[int] = []
    discharging = False
    for d in entries:
        if _read_text(d / "scope") == "Device":
            continue
        kind = _read_text(d / "type")
        if kind == "Battery":
            cap = _read_text(d / "capacity")
            if cap.isdigit():
                charges.append(int(cap))
            if _read_text(d / "status") == "Discharging":
                discharging = True
        elif kind in ("Mains", "USB"):
            if _read_text(d / "online") == "1":
                ac_online = True
            elif ac_online is None:
                ac_online = False
    if not charges:
        return None, None
    on_battery = (not ac_online) if ac_online is not None else discharging
    return on_battery, round(sum(charges) / len(charges))


def battery_wants_lite(conf: PerfConfig, on_battery: bool | None, percent: int | None) -> bool:
    return bool(conf.battery_enabled and on_battery and percent is not None
                and percent <= conf.battery_below_percent)


def dismiss_battery_lite(base: Path | None = None) -> None:
    """The user chose Full during a battery Lite: do not switch again until plugged in."""
    d = state_dir(base)
    d.mkdir(parents=True, exist_ok=True)
    (d / "battery-lite-dismissed").touch()


def update_battery_lite(
    on_battery: bool | None,
    percent: int | None,
    *,
    conf: PerfConfig | None = None,
    base: Path | None = None,
    cfg: Path | None = None,
) -> str | None:
    """Start or end the temporary battery Lite. Returns "lite", "full" or None (no change)."""
    conf = conf or load_config(cfg=cfg)
    dismissed = state_dir(base) / "battery-lite-dismissed"
    if on_battery is False and dismissed.exists():
        dismissed.unlink()
    want = battery_wants_lite(conf, on_battery, percent) and not dismissed.exists()

    if want and not is_lite(base):
        apply_lite(conf=conf, base=base, cfg=cfg, remember=False)
        return "lite"
    if not want and battery_lite_active(base):
        if current_profile(base) == "lite":
            # The user chose Lite meanwhile: keep it, just drop the battery mark.
            (state_dir(base) / "battery-lite").unlink()
            return None
        apply_full(base=base, cfg=cfg, remember=False)
        return "full"
    return None
