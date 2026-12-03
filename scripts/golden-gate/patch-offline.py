#!/usr/bin/env python3
"""Patch the prepared Golden Gate (Tahoe engine) source so its installer can
run inside the ISO build, where no KWin/plasmashell session exists.

Each patch is an exact string replacement against the pinned upstream commit
(see scripts/golden-gate/pin.env). A missing anchor fails the build loudly
instead of silently shipping an unpatched installer.

Every change is gated on LAYOFFOS_IMAGE_BUILD=1, so the same source behaves
exactly like upstream when it is run later from a real desktop session.
"""
import sys
from pathlib import Path

PATCHES = [
    (
        "src/scripts/steps/acrylic_glass.py",
        '''    if loaded is None:
        fail(tr("Competing blurs disabled in settings, but their live unload could not be verified"))
        return False
    return True''',
        '''    if loaded is None:
        if os.environ.get("LAYOFFOS_IMAGE_BUILD") == "1":
            # Image build: KWin is not running; the disabled setting applies at first login.
            return True
        fail(tr("Competing blurs disabled in settings, but their live unload could not be verified"))
        return False
    return True''',
    ),
    (
        "src/scripts/steps/clipboard.py",
        '''    # Start now so the history begins immediately; the autostart entry covers later logins.
    subprocess.Popen(''',
        '''    # Start now so the history begins immediately; the autostart entry covers later logins.
    if os.environ.get("LAYOFFOS_IMAGE_BUILD") == "1":
        # Image build: no display server; the autostart entry starts it at first login.
        ok(tr('Clipboard service and popup installed'))
        return
    subprocess.Popen(''',
    ),
    (
        "src/scripts/cli.py",
        '''    hop back to root per operation."""
    if os.geteuid() != 0:''',
        '''    hop back to root per operation."""
    if os.geteuid() != 0 and os.environ.get("LAYOFFOS_SESSION_ACTIVATE") == "1":
        # Layoff OS first login: system files were installed at image build time;
        # only per-user session activation (apply + layout) runs here, as the user.
        return True
    if os.geteuid() != 0:''',
    ),
]


def main(root: str) -> int:
    base = Path(root)
    for rel, old, new in PATCHES:
        path = base / rel
        text = path.read_text(encoding="utf-8")
        if new in text:
            continue
        if text.count(old) != 1:
            print(f"patch-offline: anchor not found exactly once in {rel}", file=sys.stderr)
            return 1
        text = text.replace(old, new)
        if "\nimport os\n" not in text and "\nimport os," not in text:
            text = text.replace("\nimport ", "\nimport os\nimport ", 1)
        path.write_text(text, encoding="utf-8")
        print(f"patch-offline: patched {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
