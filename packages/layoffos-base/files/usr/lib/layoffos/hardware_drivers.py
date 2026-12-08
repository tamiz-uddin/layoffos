"""Hardware that needs a driver Layoff OS does not install for everyone.

Most hardware works with the drivers in the kernel and linux-firmware, and
udev loads them by itself. This module finds what is left:

  NVIDIA graphics   Turing (GeForce GTX 16, RTX 20) and newer get NVIDIA's
                    driver (nvidia-open). Older cards keep nouveau: their
                    NVIDIA driver is only in the AUR, so the user is told.
  Broadcom WiFi     a Broadcom wireless card that no kernel driver took gets
                    broadcom-wl-dkms.
  Virtual machines  VirtualBox, QEMU/KVM and VMware get their guest tools
                    (screen resizing, shared clipboard).

Used by `layoffos-drivers` and by the installer (shellprocess@drivers).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

PCI_DEVICES = Path("/sys/bus/pci/devices")
PCI_IDS = Path("/usr/share/hwdata/pci.ids")

NVIDIA = "10de"
BROADCOM = "14e4"
# NVIDIA's open kernel driver supports Turing and newer: chips named TU, GA
# (Ampere), GH (Hopper), AD (Ada) and GB (Blackwell).
NVIDIA_OPEN = re.compile(r"^(TU|GA|GH|AD|GB)\d{3}")
# Older chips and the AUR package NVIDIA's driver for them is in.
NVIDIA_LEGACY = (
    (re.compile(r"^(GM|GP|GV)\d{3}"), "nvidia-580xx-dkms"),
    (re.compile(r"^GK\d{3}"), "nvidia-470xx-dkms"),
)

# systemd-detect-virt name -> (packages, system services to enable). The
# QEMU tools start from udev rules when the VM has the device.
VIRT = {
    "oracle": (("virtualbox-guest-utils",), ("vboxservice.service",)),
    "kvm": (("spice-vdagent", "qemu-guest-agent"), ()),
    "qemu": (("spice-vdagent", "qemu-guest-agent"), ()),
    "vmware": (("open-vm-tools",), ("vmtoolsd.service", "vmware-vmblock-fuse.service")),
}


@dataclass
class PciDevice:
    slot: str
    vendor: str  # four hex digits, lower case
    device: str
    pci_class: str  # six hex digits
    driver: str | None


@dataclass
class Plan:
    packages: list[str] = field(default_factory=list)
    services: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    nvidia: bool = False

    def add(self, packages: tuple[str, ...] | list[str], reason: str, services: tuple[str, ...] = ()) -> None:
        for p in packages:
            if p not in self.packages:
                self.packages.append(p)
        for s in services:
            if s not in self.services:
                self.services.append(s)
        self.reasons.append(reason)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def pci_devices(sysfs: Path = PCI_DEVICES) -> list[PciDevice]:
    out = []
    try:
        entries = sorted(sysfs.iterdir())
    except OSError:
        return out
    for dev in entries:
        drv = dev / "driver"
        out.append(PciDevice(
            slot=dev.name,
            vendor=_read(dev / "vendor").removeprefix("0x").lower(),
            device=_read(dev / "device").removeprefix("0x").lower(),
            pci_class=_read(dev / "class").removeprefix("0x").lower(),
            driver=drv.resolve().name if drv.exists() else None,
        ))
    return out


def pci_name(vendor: str, device: str, ids: Path = PCI_IDS) -> str:
    """The device's name in pci.ids, such as "TU106 [GeForce RTX 2060]"."""
    in_vendor = False
    try:
        with ids.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip() or line.startswith("#"):
                    continue
                if not line.startswith("\t"):
                    if in_vendor:
                        return ""
                    in_vendor = line[:4].lower() == vendor
                    continue
                if in_vendor and not line.startswith("\t\t") and line[1:5].lower() == device:
                    return line[5:].strip()
    except OSError:
        pass
    return ""


def plan_for(devices: list[PciDevice], virt: str, ids: Path = PCI_IDS) -> Plan:
    plan = Plan()
    for d in devices:
        if d.vendor == NVIDIA and d.pci_class.startswith("03"):
            name = pci_name(d.vendor, d.device, ids) or f"device {d.device}"
            if NVIDIA_OPEN.match(name):
                plan.add(("nvidia-open",), f"NVIDIA {name}: NVIDIA's driver (nvidia-open)")
                plan.nvidia = True
                continue
            legacy = next((pkg for rx, pkg in NVIDIA_LEGACY if rx.match(name)), None)
            if legacy:
                plan.notes.append(
                    f"NVIDIA {name} uses the open-source nouveau driver. NVIDIA's driver for "
                    f"this card is {legacy}, in the AUR: yay -S {legacy}")
            else:
                plan.notes.append(f"NVIDIA {name} uses the open-source nouveau driver.")
        elif d.vendor == BROADCOM and d.pci_class.startswith("0280") and d.driver is None:
            name = pci_name(d.vendor, d.device, ids) or f"device {d.device}"
            plan.add(("broadcom-wl-dkms", "linux-headers"), f"Broadcom WiFi {name}: broadcom-wl")
    if virt in VIRT:
        pkgs, services = VIRT[virt]
        plan.add(pkgs, f"{virt} virtual machine: guest tools", services)
    return plan


def drop_kms_hook(mkinitcpio_conf: Path) -> bool:
    """Remove `kms` from HOOKS so nouveau stays out of the initramfs (NVIDIA's driver then loads)."""
    try:
        text = mkinitcpio_conf.read_text(encoding="utf-8")
    except OSError:
        return False
    new = re.sub(
        r"^(HOOKS=\(.*?)\s*\bkms\b(.*\))",
        r"\1\2",
        text,
        flags=re.MULTILINE,
    )
    if new == text:
        return False
    mkinitcpio_conf.write_text(new, encoding="utf-8")
    return True
