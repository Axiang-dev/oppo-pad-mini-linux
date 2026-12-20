#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Assemble the OPD2515 #184 initramfs from explicit local build inputs."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile

from initramfs_stock import STOCK_KINDS, firmware_data, read_input, stock_entries

HERE = Path(__file__).resolve().parent


def locate_modules(root, required):
    modules = {}
    for path in root.rglob("*.ko"):
        if path.name not in required or not path.is_file():
            continue
        if path.name in modules:
            raise ValueError(f"Ambiguous kernel module: {path.name}")
        modules[path.name] = path.relative_to(root)
    return modules


def assemble(args, root):
    source = HERE / "sources"
    recipe = json.loads((HERE / "layout.json").read_bytes())
    replacements = {
        PurePosixPath("init"): {
            b"@OPD2515_DIAGNOSTIC_CONSOLE@": b"1" if args.diagnostic_console else b"0",
        },
        PurePosixPath("bin/boot-armada"): {
            b"@ARMADA_ROOT_UUID@": args.root_uuid.encode(),
            b"@ARMADA_ROOT_PARTUUID@": args.root_partuuid.encode(),
        },
    }
    modules = locate_modules(args.modules, {entry["input"] for entry in recipe if entry["kind"] == "module"})
    staged = {}
    speaker_manifest = None
    for entry in recipe:
        name = PurePosixPath(entry["path"])
        if name.is_absolute() or ".." in name.parts:
            raise ValueError(f"Unsafe archive path: {name}")
        target = root / name
        mode = int(entry["mode"], 8)
        kind = entry["kind"]
        if kind == "dir":
            target.mkdir(mode=mode)
            target.chmod(mode)
            continue
        if kind == "link":
            target.symlink_to(entry["target"])
            continue
        if kind == "char":
            os.mknod(target, stat.S_IFCHR | mode, os.makedev(entry["major"], entry["minor"]))
            target.chmod(mode)
            continue
        if kind == "speaker-sums":
            speaker_manifest = (target, mode)
            continue
        if kind in STOCK_KINDS:
            if args.external_firmware:
                continue
            data = firmware_data(args.stock, entry)
        elif kind == "source":
            data = read_input(source, name)
            for marker, value in replacements.get(name, {}).items():
                if data.count(marker) != 1:
                    raise ValueError(f"{name} must contain exactly one {marker.decode()} marker")
                data = data.replace(marker, value)
        else:
            roots = {"module": args.modules, "override": args.overrides, "runtime": args.runtime}
            item = entry["input"]
            if kind == "module":
                if item not in modules:
                    raise ValueError(f"Kernel module is missing: {item}")
                item = modules[item]
            data = read_input(roots[kind], item)
            if kind in {"module", "override"} and not data.startswith(b"\x7fELF"):
                raise ValueError(f"Invalid kernel module: {item}")
        target.write_bytes(data)
        target.chmod(mode)
        staged[name] = hashlib.sha256(data).hexdigest()

    helpers = []
    if args.efi_root_config:
        helpers.append(PurePosixPath("bin/read-armada-root-config"))
    if args.external_firmware:
        helpers.append(PurePosixPath("bin/load-armada-early-firmware"))
        paths = "".join(f"{entry['path']}\n" for entry in stock_entries(recipe))
        (root / "bin/early-firmware.paths").write_text(paths, encoding="ascii")
    if args.external_speaker_calibration:
        (root / "speaker-root/usr/lib/opd2515/speaker-assets/require-local-calibration").touch()
    for name in helpers:
        (root / name).write_bytes(read_input(source, name))
        (root / name).chmod(0o755)

    manifest, mode = speaker_manifest
    relative = PurePosixPath(manifest.relative_to(root))
    checksums = [f"{digest}  {path.name}\n" for path, digest in sorted(staged.items()) if path.parent == relative.parent]
    manifest.write_text("".join(checksums), encoding="ascii")
    manifest.chmod(mode)

    names = sorted(root.rglob("*"), key=lambda path: (len(path.relative_to(root).parts), path.relative_to(root)))
    for path in names:
        os.utime(path, (0, 0), follow_symlinks=False)
    listing = b"".join(os.fsencode(path.relative_to(root)) + b"\0" for path in names)
    with tempfile.TemporaryDirectory(prefix=".opd2515-cpio-", dir=args.output.parent) as directory:
        temporary = Path(directory) / "initramfs.cpio"
        with temporary.open("xb") as archive:
            subprocess.run(
                ["cpio", "--null", "--create", "--format=newc", "--owner=0:0", "--reproducible", "--quiet"],
                input=listing, stdout=archive, cwd=root, check=True,
            )
        temporary.chmod(0o600)
        os.link(temporary, args.output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("modules", "overrides", "runtime", "output"):
        parser.add_argument(f"--{flag}", required=True, type=lambda text: Path(text).resolve())
    binding = parser.add_mutually_exclusive_group(required=True)
    binding.add_argument("--root-uuid")
    binding.add_argument("--efi-root-config", action="store_true", help="Read root UUIDs from the existing Armada EFI partition at boot")
    parser.add_argument("--stock", type=lambda text: Path(text).resolve())
    parser.add_argument("--external-firmware", action="store_true", help="Read locally collected early firmware from the verified Armada root")
    parser.add_argument("--external-speaker-calibration", action="store_true",
                        help="Require local calibration before the speaker service starts")
    parser.add_argument("--diagnostic-console", action="store_true", help="Enable USB root shell on a local diagnostic image")
    args = parser.parse_args()
    if args.external_firmware and not args.efi_root_config:
        parser.error("--external-firmware requires --efi-root-config")
    if not args.external_firmware and args.stock is None:
        parser.error("--stock is required when firmware is embedded")
    if args.root_uuid and not re.fullmatch(r"[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}", args.root_uuid):
        parser.error("expected a lowercase root filesystem UUID")
    if os.geteuid() != 0:
        parser.error("run as root to create the initramfs console devices")
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("output must be a new file with an existing parent directory")
    try:
        if args.efi_root_config:
            args.root_uuid = args.root_partuuid = ""
        else:
            args.root_partuuid = read_input(args.stock, "armada-root-partuuid").decode("ascii").strip()
            if not re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", args.root_partuuid):
                raise ValueError("Invalid locally collected Armada root partition UUID")
        with tempfile.TemporaryDirectory(prefix="opd2515-early-boot-") as work:
            assemble(args, Path(work))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
