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


# Signatures written by the pinned single-panel desktop-bootstrap-lib.
# These record completed setup, not the user's current KScreen preferences.
DESKTOP_MARKERS = {
    "desktop-rotation.done": "normal",
    "desktop-scale.done": "1.5",
    "desktop-dual-screen.done": "|||normal|1.5",
}
BOOTSTRAP_SHA256 = "988e2d474ba892f9a897012dde97c6faf2ffa0956b48b3def61f129744f1e415"

# The hook relies on this launcher's configuration order and FIFO timeout.
# Only this exact earlier OPD2515 default is eligible for cache migration.
GAMESCOPE_197_SHA256 = "162a6cc50f05387b14a94fb0fb77fadb1af083e8c087f35d71566f43cb573e4d"
GAMESCOPE_INPUTS = {
    "usr/share/gamescope-session-plus/gamescope-session-plus": "6854e3d21fd410fb65d884adae7157bb2a21844a0149b83f8012efa07300010e",
    "usr/share/gamescope-session-plus/sessions.d/steam": "fc74b27718e6e3405a80eea26c85ccd1cde4b89fd932af968ba347346b7192df",
}


def gamescope_changes(root):
    # A device-only tree has no Gamescope session. Never put a session file
    # in the boot add-on, which is unpacked before we can inspect local /etc.
    if not (root / "usr/share/gamescope-session-plus").exists():
        return []
    session = root / "etc/gamescope-session-plus/sessions.d/steam"
    for directory in (session.parent.parent, session.parent):
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError("unexpected Gamescope configuration directory")
    if session.is_symlink() or session.resolve() != session or (session.exists() and not session.is_file()):
        raise ValueError("unexpected Gamescope session path")
    defaults = (PROFILE.parent / "opd2515-gamescope-session").read_bytes()
    if session.exists():
        previous = session.read_bytes()
        if previous != defaults and hashlib.sha256(previous).hexdigest() != GAMESCOPE_197_SHA256:
            return []  # Preserve local sessions, including edits to the old default.

    for name, digest in GAMESCOPE_INPUTS.items():
        if hashlib.sha256(checked_file(root, name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"review changed Gamescope session input: {name}")
    helper = checked_file(root, "usr/libexec/armada/opd2515-gamescope", optional=True)
    wrapper = (PROFILE.parent / helper.name).read_bytes()
    if helper.exists() and helper.read_bytes() != wrapper:
        raise ValueError("conflicting OPD2515 Gamescope helper")
    return [(helper, wrapper, 0o755), (session, defaults, 0o644)]


# Make ordinary RPM cache rebuilds keep the same lookup while the pinned
# boot helper supplies its one verified SONAME. No library lives in /etc.
MESA_CONF = b"/run/opd2515-armada/mesa-cache\n"


def mesa_changes(root):
    # A minimal test fixture or a non-desktop root may have no loader config.
    conf = root / "etc/ld.so.conf"
    if not conf.is_symlink() and not conf.exists():
        return []
    settings = checked_file(root, "etc/ld.so.conf").read_bytes().splitlines()
    if b"include ld.so.conf.d/*.conf" not in settings:
        raise ValueError("review the changed Armada dynamic loader configuration")
    path = checked_file(root, "etc/ld.so.conf.d/00-opd2515-mesa.conf", optional=True)
    if path.exists() and path.read_bytes() != MESA_CONF:
        raise ValueError("conflicting OPD2515 Mesa loader configuration")
    return [(path, MESA_CONF, 0o644)]


def desktop_changes(root):
    directory = root / "var/home/armada/.config/armada"
    if directory.resolve() != directory:
        raise ValueError("unexpected desktop configuration path")
    changes = []
    for name, tail in DESKTOP_MARKERS.items():
        path = directory / name
        if path.is_symlink():
            raise ValueError(f"unexpected desktop marker link: {name}")
        if not path.exists():
            continue
        info = path.stat()
        if not path.is_file() or info.st_nlink != 1 or info.st_size > 256:
            raise ValueError(f"unexpected desktop marker: {name}")
        old = f"v1|unknown|DSI-1|{tail}\n".encode()
        new = old.replace(b"|unknown|", b"|oppo-pad-mini|")
        content = path.read_bytes()
        if content == new:
            continue
        if content != old:
            raise ValueError(f"unrecognized desktop marker: {name}")
        changes.append((path, new, info.st_mode & 0o777, (info.st_uid, info.st_gid)))
    if changes:
        lib = checked_file(root, "usr/lib/armada/desktop-bootstrap-lib")
        if hashlib.sha256(lib.read_bytes()).hexdigest() != BOOTSTRAP_SHA256:
            raise ValueError("desktop setup changed, review existing markers")
    return changes


def install(path: Path, content: bytes, mode: int, owner=None) -> None:
    if path.exists() and path.read_bytes() == content and path.stat().st_mode & 0o7777 == mode:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(content)
            tmp.flush()
            if owner is not None:
                os.fchown(tmp.fileno(), *owner)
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

    # Check all inputs before writing any device settings.
    desktop = desktop_changes(root) + mesa_changes(root)
    gamescope = gamescope_changes(root)
    for path, data, mode in gamescope:
        for directory in (path.parent.parent, path.parent):
            if not directory.exists():
                directory.mkdir()
                directory.chmod(0o755)  # Both image builders use umask 077.
        install(path, data, mode)
    for change in desktop:
        install(*change)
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
