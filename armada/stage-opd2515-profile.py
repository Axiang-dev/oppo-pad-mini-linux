#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extend the pinned Armada device table in an offline rootfs, never at boot."""

import argparse
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

# armada-os/armada dfed5d6. Review consumers and defaults on a base update.
ENV_SHA256 = "71794e9fda1455932e9026d8443eaf8fbf84c45eb3bd7f63560564495de5422e"
DEFAULTS_SHA256 = "3e195ac299bfcb19ae6d09b13a456709052fdc9a981aa93c940494ca18e95f63"
HANDHELD_SHA256 = "9186fa528b6873a9563a8b94d51bd1df2e059f7bf044fca127025afbd4c919d9"
INTERNAL_CONTROLLERS = {b"rsinput", b"retroid", b"mangmi_pocket_max"}
# Exact identity-only profile from d7fc96c, for offline base cache reuse.
IDENTITY_SHA256 = "00769d39c7beba2fa457a7d0bfadf3cb884b07db7381743eb9715204a731e596"
FALLBACK = b"    *) profile= ;;\nesac\n"
ENTRY = b'    "OPPO Pad Mini OPD2515") profile=oppo-pad-mini ;;\n'
PROFILE = Path(__file__).parent / "device-config/oppo-pad-mini.conf"


def checked_file(root: Path, relative: str, *, optional=False) -> Path:
    path = root / relative
    if path.is_symlink() or path.resolve() != path or not path.parent.is_dir():
        raise ValueError(f"unexpected path in rootfs: {relative}")
    if not (optional and not path.exists()) and not path.is_file():
        raise ValueError(f"expected a regular file: {relative}")
    return path


def install(path: Path, content: bytes, mode: int) -> None:
    if path.exists() and path.read_bytes() == content and path.stat().st_mode & 0o7777 == mode:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(content)
            tmp.flush()
            os.fchmod(tmp.fileno(), mode)
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def stage(root: Path) -> None:
    root = root.resolve(strict=True)
    if root.samefile("/") or b"ID=armada" not in checked_file(root, "usr/lib/os-release").read_bytes().splitlines():
        raise ValueError("expected an offline Armada rootfs")

    env = checked_file(root, "usr/libexec/armada/device-env")
    defaults = checked_file(root, "usr/lib/armada/devices/defaults.conf")
    target = checked_file(root, "usr/lib/armada/devices/oppo-pad-mini.conf", optional=True)
    # A cached base may already contain our one case entry. No other drift is safe.
    original = env.read_bytes().replace(ENTRY + FALLBACK, FALLBACK, 1)
    if (hashlib.sha256(original).hexdigest() != ENV_SHA256 or original.count(FALLBACK) != 1
            or hashlib.sha256(defaults.read_bytes()).hexdigest() != DEFAULTS_SHA256):
        raise ValueError("Armada device detection changed; review the pinned base before staging")
    profile = PROFILE.read_bytes()
    if target.exists():
        existing = target.read_bytes()
        if existing != profile and hashlib.sha256(existing).hexdigest() != IDENTITY_SHA256:
            raise ValueError("conflicting OPD2515 profile; inspect the rootfs or rebuild the cached base")

    # Override only the handheld list. Keep the vendor file and InputPlumber intact.
    vendor = checked_file(root, "usr/lib/modules-load.d/armada-handheld.conf").read_bytes()
    if hashlib.sha256(vendor).hexdigest() != HANDHELD_SHA256:
        raise ValueError("Armada handheld modules changed; review the pinned list")
    modules = [line.strip() for line in vendor.splitlines()]
    keep = [name for name in modules if name and not name.startswith((b"#", b";"))
            and name not in INTERNAL_CONTROLLERS]
    content = b"\n".join(keep) + b"\n"
    override = checked_file(root, "etc/modules-load.d/armada-handheld.conf", optional=True)
    if override.exists() and override.read_bytes() != content:
        raise ValueError("conflicting handheld module override in the offline rootfs")

    install(override, content, 0o644)
    # Publish the case entry last. Stock devices and their profiles stay intact.
    install(target, profile, 0o644)
    install(env, original.replace(FALLBACK, ENTRY + FALLBACK), 0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rootfs", type=Path)
    try:
        stage(parser.parse_args().rootfs)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
