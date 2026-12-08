"""Safe writes to config files that a running KDE session also reads and writes.

KDE saves its config files atomically and under a lock. Rewriting them with
configparser in place (truncate, then write) lets KWin or plasmashell read a
half-written file, or lose a change it saved at the same moment. Every Layoff
OS script that changes a KDE config file goes through write_kde_entries().
"""
from __future__ import annotations

import configparser
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

# Value None deletes the key.
Entry = tuple[str, str, "str | None"]


def read_ini(path: Path) -> configparser.ConfigParser:
    """Read an INI/KConfig file for comparison. Never raises on odd content."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    if path.is_file():
        try:
            cp.read(path, encoding="utf-8")
        except (configparser.Error, UnicodeDecodeError, OSError):
            pass
    return cp


def atomic_write_ini(path: Path, cp: configparser.ConfigParser) -> None:
    """Write cp to path through a temporary file and a rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            cp.write(fh, space_around_delimiters=False)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _kwriteconfig(path: Path, section: str, key: str, value: str | None) -> bool:
    cmd = ["kwriteconfig6", "--file", str(path)]
    # configparser's "A][B" section is KConfig's nested group A > B.
    for group in section.split("]["):
        cmd += ["--group", group]
    cmd += ["--key", key]
    cmd += ["--delete"] if value is None else [value]
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              check=False, timeout=8).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def write_kde_entries(path: Path, entries: list[Entry]) -> None:
    """Set (or delete, value None) keys in a KDE config file.

    Uses kwriteconfig6, which saves the way KDE itself does. Without it (tests,
    or a broken install) falls back to an atomic configparser rewrite.
    """
    if not entries:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("kwriteconfig6"):
        failed = [e for e in entries if not _kwriteconfig(path, *e)]
        # kwriteconfig6 --delete has been seen to exit 0 and leave a kdeglobals
        # key in place (not reproducible on demand). Check every deletion and
        # finish the ones that did not happen with the fallback below.
        deletes = [e for e in entries if e[2] is None and e not in failed]
        if deletes:
            after = read_ini(path)
            failed += [e for e in deletes if after.has_option(e[0], e[1])]
        if not failed:
            return
        entries = failed
    cp = read_ini(path)
    for section, key, value in entries:
        if value is None:
            if cp.has_section(section):
                cp.remove_option(section, key)
            continue
        if not cp.has_section(section):
            cp.add_section(section)
        cp.set(section, key, value)
    atomic_write_ini(path, cp)


def kwin_reconfigure() -> None:
    """Ask KWin to reload its config, or defer it to the caller.

    When LAYOFFOS_DEFER_KWIN_RECONFIGURE names a file, only that file is
    created: the login setup collects every request and reloads KWin once.
    """
    flag = os.environ.get("LAYOFFOS_DEFER_KWIN_RECONFIGURE")
    if flag:
        try:
            Path(flag).touch()
            return
        except OSError:
            pass
    if not shutil.which("qdbus6"):
        return
    try:
        subprocess.run(["qdbus6", "org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        pass
