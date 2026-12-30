#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Prepare a private offline update for an existing OPD2515 lab installation."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import runpy
import shutil
import tarfile
import tempfile

REPO = Path(__file__).resolve().parents[1]
INSPECT = runpy.run_path(str(REPO / "scripts/inspect-armada-update.py"))
LAB = INSPECT["LAB"]
ENTRY = LAB["ENTRY"]
# Only add an edge after the matching local kernel and modules pass the build.
UPDATES = {
    200: (198, "7.4.0-rc1-opd2515-maint16", "de612d3ae6c8e2ac37bb2e73162e6d9ea6a460ada03dc66aa26a0ceaabda8b8b"),
    199: (198, "7.4.0-rc1-opd2515-maint15", "d56efee401db45616073804d24f95c29dc401047105474e2f97d72706f2864ca"),
    198: (197, "7.4.0-rc1-opd2515-maint14", "2bd2b082148b7da5392ac0622de945f81e919cf3f5d00f111e48529d45261bce"),
    196: (195, "7.4.0-rc1-opd2515-maint12", "68854e923e5f92f8506c545f51cf37b01c1e8947d41f2829c8b8ed51e6bc6c2d"),
    197: (195, "7.4.0-rc1-opd2515-maint13", "44a33c9c1a6a5ac0e2ba2425c730063329c9008dc4b3288d2442786056fd7e8c"),
}
# #195 desktop files. Abort on a locally customized target.
BLUETOOTH = "etc/opd2515/bluetooth-address-setup"
GAMESCOPE = "usr/libexec/armada/opd2515-gamescope"
SESSION = "etc/gamescope-session-plus/sessions.d/steam"
MESA_CONF = "etc/ld.so.conf.d/00-opd2515-mesa.conf"
DESKTOP = {
    BLUETOOTH: [
        "cc85d7c6f10dc3f9a048826c4f5c237aa4ddcff65ef6cceb297c3669a62734a8",
    ],
    "usr/libexec/armada/opd2515-power.py": [
        "fde6df6efabe0d8d735f4afc9943a2bf3ab6eb937ce6fa9a3c21b3dfd3b42381",
    ],
    "etc/opd2515/turnip-proton.py": [
        "15c2d207b3dd1d53feb337b0000595ec5ba95356f13e5871061f965a5eadd111",
        "47990c1b1b0ccb0d507d699c527e284512e27d18c77c0a215d1fca6bc190c2f2",
    ],
    "etc/systemd/system/opd2515-turnip.path": [
        "ad1056b2fd248dc04a49e9c3d21d6fae1898ab2dc5dfc7b48494b28792d505ca",
    ],
}


def menu(version):
    return (f"title Armada OPD2515 lab {version}\n"
            f"efi /EFI/Armada/NativeTest{version}.efi\n").encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def modules(archive, root, release):
    prefix = PurePosixPath("lib/modules", release)
    seen = set()
    with tarfile.open(archive, "r:xz") as package:
        for member in package:
            path = PurePosixPath(member.name)
            if (path in seen or ".." in path.parts or not path.is_relative_to(prefix)
                    or not (member.isdir() or member.isreg()) or "\\" in member.name):
                raise ValueError("unexpected object in the module archive")
            seen.add(path)
            target = root / "usr" / path
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with package.extractfile(member) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
    tree = root / "usr" / prefix
    if not (tree / "modules.dep.bin").is_file() or not any(tree.rglob("*.ko")):
        raise ValueError("missing kernel modules or dependency index")


def desktop_asset(config, name):
    # Keep the #197–200 updater reproducible as the live driver selector evolves.
    if name == "etc/opd2515/turnip-proton.py":
        data = (REPO / "armada/archive/197/turnip-proton.py").read_bytes()
        if digest(data) != "395327ef13772e965584b880ae3dcbb5c5d63546ebec2a7fb0df0bd2d133419d":
            raise ValueError("archived #197 Turnip helper changed")
        return data
    if name == SESSION:
        return session_197()
    return (config / Path(name).name).read_bytes()


def session_197():
    # The archived #197 payload is also an input constraint for #198 and #199.
    data = (REPO / "armada/archive/197/opd2515-gamescope-session").read_bytes()
    if digest(data) != "162a6cc50f05387b14a94fb0fb77fadb1af083e8c087f35d71566f43cb573e4d":
        raise ValueError("archived #197 Gamescope session changed")
    return data


def stage(native, prepared, output, candidate):
    if candidate not in UPDATES:
        raise ValueError("no verified update for this candidate")
    if output.exists() or output.is_symlink():
        raise FileExistsError("choose a new offline directory")
    previous, release, archive_sha = UPDATES[candidate]
    archive = native / "kernel-modules.tar.xz"
    LAB["verify"](archive, archive_sha)
    pins = LAB["menu_pins"](candidate)
    for name, pin in pins.items():
        LAB["verify"](prepared / name, pin)
    if (prepared / ENTRY).read_bytes() != menu(candidate):
        raise ValueError("unexpected lab menu target")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        delta = Path(tmp) / "delta"
        boot, root = delta / "esp", delta / "root"
        modules(archive, root, release)
        before = {"esp/" + ENTRY: [digest(menu(previous))]}
        board = LAB["BOARD"]
        if pins[board] != LAB["menu_pins"](previous)[board]:
            before["esp/" + board] = [LAB["menu_pins"](previous)[board], pins[board]]
            (boot / board).parent.mkdir(parents=True)
            shutil.copyfile(prepared / board, boot / board)
            LAB["verify"](boot / board, pins[board])
        absent = [f"root/usr/lib/modules/{release}"]
        for name, pin in LAB["PAIRS"][previous].items():
            before["esp/EFI/Armada/" + name] = [pin]
        for name, pin in LAB["PAIRS"][candidate].items():
            target = boot / "EFI/Armada" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(native / name, target)
            LAB["verify"](target, pin)
            absent.append("esp/EFI/Armada/" + name)
        (boot / ENTRY).parent.mkdir(parents=True)
        (boot / ENTRY).write_bytes(menu(candidate))
        config = REPO / "armada/device-config"
        # Preserve the exact desktop from #197 while isolating the display driver.
        if previous in (197, 198):
            for name in (*DESKTOP, GAMESCOPE, SESSION):
                data = desktop_asset(config, name)
                before["root/" + name] = [digest(data)]
            executable = []
        else:
            for name, accepted in DESKTOP.items():
                before["root/" + name] = accepted
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(desktop_asset(config, name))
            executable = ["root/" + BLUETOOTH]
        if candidate == 200:
            # On this edge only the stock session is replaced. A new loader
            # fragment keeps the verified Gallium on ordinary cache rebuilds.
            before["root/etc/ld.so.conf"] = [
                "239c865e4c0746a01f82b03d38d620853bab2a2ba8e81d6f5606c503e0ea379f"]
            before["root/usr/lib64/libgallium-26.2.6.so"] = [
                "b44a8aa6b88d78230e20343bfd5628980446da2e642702c32ab9b713e69d5e6f"]
            profile = runpy.run_path(str(REPO / "armada/stage-opd2515-profile.py"))
            (root / MESA_CONF).parent.mkdir(parents=True, exist_ok=True)
            (root / MESA_CONF).write_bytes(profile["MESA_CONF"])
            absent.append("root/" + MESA_CONF)
            (root / SESSION).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(config / "opd2515-gamescope-session", root / SESSION)
        if candidate == 197:
            # Never replace an existing local Steam session or compositor wrapper.
            for name, data in ((GAMESCOPE, (config / "opd2515-gamescope").read_bytes()), (SESSION, session_197())):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                absent.append("root/" + name)
            executable.append("root/" + GAMESCOPE)
        files = sorted(p for p in delta.rglob("*") if p.is_file())
        for p in delta.rglob("*"):
            p.chmod(0o755 if p.is_dir() or p.relative_to(delta).as_posix() in executable else 0o644)
        # These are constraints for a later, independently authorized install.
        # This tool never mounts a partition or writes to a tablet.
        plan = {"from": previous, "to": candidate, "release": release,
                "required_sha256": before, "must_be_absent": absent,
                "executable": executable,
                "files": {p.relative_to(delta).as_posix(): digest(p.read_bytes()) for p in files}}
        raw = (json.dumps(plan, indent=2, sort_keys=True) + "\n").encode("utf-8")
        if digest(raw) != INSPECT["PLANS"][candidate]:
            raise ValueError(f"sources differ from archived #{candidate}, use its preserved delta")
        (delta / "plan.json").write_bytes(raw)
        delta.chmod(0o700)
        delta.rename(output)
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("native", "prepared", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--candidate", type=int, required=True, choices=sorted(UPDATES))
    try:
        result = stage(**vars(parser.parse_args()))
    except (OSError, ValueError, tarfile.TarError) as exc:
        parser.error(str(exc))
    print(f"Staged {len(result['files'])} files offline. No device access.")
