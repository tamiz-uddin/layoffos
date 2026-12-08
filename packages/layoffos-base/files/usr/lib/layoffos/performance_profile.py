"""Layoff OS performance profile: "full" (all effects) or "lite" (low-end devices).

Lite switches off the compositor effects that cost the most on weak graphics
and little memory: the liquid glass shader, rounded corners and the bigger
window animations, and makes the remaining animations faster. Nothing is
uninstalled; "full" puts every value back.

What Lite does, and when a device gets it automatically, is set in
/etc/layoffos/performance.conf. A user's own ~/.config/layoffos/performance.conf
can change the [Lite] section for that user (the Performance window writes it).

The profile is stored per user in $XDG_STATE_HOME/layoffos/performance. Other
Layoff OS scripts call is_lite() and lite_keys() so they do not switch the
effects back on.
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


@dataclass
class PerfConfig:
    # [Auto]: first-login detection. Only the system file sets these.
    auto_enabled: bool = True
    min_ram_gb: float = 6.0
    min_cpu_threads: int = 3
    detect_software_rendering: bool = True
    # [Lite]: True keeps that effect on in Lite.
    liquid_glass: bool = False
    rounded_corners: bool = False
    magic_lamp: bool = False
    control_center_dock_animations: bool = False
    # KDE AnimationDurationFactor in Lite: 1.0 unchanged, 0.5 twice as fast, 0 none.
    animation_duration: float = 0.5
    skip_desktop_widgets: bool = True


# (section, ini key, dataclass field) for every config file key.
_KEYS: tuple[tuple[str, str, str], ...] = (
    ("Auto", "Enabled", "auto_enabled"),
    ("Auto", "MinRamGB", "min_ram_gb"),
    ("Auto", "MinCpuThreads", "min_cpu_threads"),
    ("Auto", "DetectSoftwareRendering", "detect_software_rendering"),
    ("Lite", "LiquidGlass", "liquid_glass"),
    ("Lite", "RoundedCorners", "rounded_corners"),
    ("Lite", "MagicLamp", "magic_lamp"),
    ("Lite", "ControlCenterAndDockAnimations", "control_center_dock_animations"),
    ("Lite", "AnimationDuration", "animation_duration"),
    ("Lite", "SkipDesktopWidgets", "skip_desktop_widgets"),
)

# Every KDE key Lite can manage: (file, group, key).
_EFFECT_KEYS: tuple[tuple[str, str, str, str], ...] = (
    # (file, group, key, PerfConfig field that keeps it on)
    ("kwinrc", "Plugins", "liquidglassEnabled", "liquid_glass"),
    ("kwinrc", "Plugins", "shapecornersEnabled", "rounded_corners"),
    ("kwinrc", "Plugins", "kwin4_effect_magiclampEnabled", "magic_lamp"),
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
            if isinstance(cur, bool):
                val: object = _parse_bool(raw, cur)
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
        setattr(conf, field, val)


def user_config_path(cfg: Path | None = None) -> Path:
    return (cfg or config_dir()) / "layoffos" / "performance.conf"


def load_config(*, system: Path | None = None, cfg: Path | None = None) -> PerfConfig:
    """System defaults, then the user's [Lite] choices on top."""
    conf = PerfConfig()
    _apply_conf(conf, _read_conf(system or SYSTEM_CONFIG), ("Auto", "Lite"))
    _apply_conf(conf, _read_conf(user_config_path(cfg)), ("Lite",))
    return conf


def save_user_lite(conf: PerfConfig, *, cfg: Path | None = None) -> None:
    """Write the user's [Lite] choices to ~/.config/layoffos/performance.conf."""
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    cp.add_section("Lite")
    for section, key, field in _KEYS:
        if section != "Lite":
            continue
        val = getattr(conf, field)
        cp.set("Lite", key, ("true" if val else "false") if isinstance(val, bool) else f"{val:g}")
    atomic_write_ini(user_config_path(cfg), cp)


def reset_user_lite(*, cfg: Path | None = None) -> None:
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


def is_lite(base: Path | None = None) -> bool:
    return current_profile(base) == "lite"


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


def apply_lite(*, conf: PerfConfig | None = None, base: Path | None = None, cfg: Path | None = None) -> bool:
    """Switch to Lite, or re-apply it after its configuration changed.

    The first switch saves every value Lite may replace. Keys the current
    configuration keeps on get their saved value back. Returns True if a file changed.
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
    save_profile("lite", base)
    return changed


def apply_full(*, base: Path | None = None, cfg: Path | None = None, skel: Path | None = None) -> bool:
    """Switch to Full: restore the values Lite replaced.

    Without saved values (state lost while in Lite) the Layoff OS defaults
    from /etc/skel are used. Already in Full, nothing is touched.
    """
    cfg = cfg or config_dir()
    skel = skel or Path("/etc/skel/.config")
    prev_file = state_dir(base) / "performance-prev.json"
    prev = _load_prev(prev_file)
    if prev is None and not is_lite(base):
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
    try:
        prev_file.unlink()
    except OSError:
        pass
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
    if not conf.detect_software_rendering:
        return False, ""
    if kwin_info is None:
        kwin_info = _run(["qdbus6", "org.kde.KWin", "/KWin", "org.kde.KWin.supportInformation"])
    if kwin_info is None:
        return None, ""
    for line in kwin_info.splitlines():
        if "renderer" in line.lower() and SOFTWARE_RENDERERS.search(line):
            return True, "it has no working graphics acceleration"
    return False, ""


def config_as_dict(conf: PerfConfig) -> dict[str, object]:
    return {f.name: getattr(conf, f.name) for f in fields(conf)}
