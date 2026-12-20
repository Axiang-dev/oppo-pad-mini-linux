#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Prepare or apply an OPD2515 Adreno plugin update for an existing installation."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat
import struct
import subprocess
import tempfile


NAME = "ksystemstats_plugin_gpu.so"
PLUGIN = Path(".local/lib/opd2515/qt6/plugins/ksystemstats") / NAME
DROP_IN = Path(".config/systemd/user/plasma-ksystemstats.service.d/90-opd2515-adreno.conf")
CHECKER = "check-monitor-runtime.sh"
METADATA = "monitor-update.json"
DIGEST = re.compile(r"[a-f0-9]{64}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def plugin_bytes(path, expected=None):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular plugin file at {path}")
    data = path.read_bytes()
    if len(data) < 64 or data[:7] != b"\x7fELF\x02\x01\x01" or struct.unpack_from("<HH", data, 16) != (3, 183):
        raise ValueError(f"Plugin is not an AArch64 ELF shared object: {path}")
    if expected is not None and digest(data) != expected:
        raise ValueError(f"Plugin failed SHA-256 verification: {path}")
    return data


def verified_asset(directory):
    matches = [
        line[:64] for line in (directory / "SHA256SUMS").read_text(encoding="ascii").splitlines()
        if line[64:] == f"  {NAME}" and DIGEST.fullmatch(line[:64])
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected a single plugin checksum in {directory}")
    return plugin_bytes(directory / NAME, matches[0])


def prepare(previous, update, service, output):
    old_hash = digest(verified_asset(previous))
    new_data = verified_asset(update)
    new_hash = digest(new_data)
    if new_hash == old_hash:
        raise ValueError("The two plugin builds are identical")
    metadata = {"previous": old_hash, "update": new_hash, "service": digest(service.read_bytes())}
    here = Path(__file__).resolve().parent
    if output.exists() or output.is_symlink():
        raise ValueError(f"Output already exists: {output}")
    with tempfile.TemporaryDirectory(prefix=".opd2515-monitor-package-", dir=output.parent) as work:
        bundle = Path(work) / "bundle"
        bundle.mkdir(mode=0o700)
        (bundle / NAME).write_bytes(new_data)
        (bundle / METADATA).write_text(json.dumps(metadata, indent=2) + "\n", encoding="ascii")
        for name in (CHECKER, Path(__file__).name):
            (bundle / name).write_bytes((here / name).read_bytes())
        bundle.rename(output)


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace_file(path, data, mode):
    # Write a complete file on the same filesystem before changing the active name.
    with tempfile.TemporaryDirectory(prefix=".opd2515-monitor-", dir=path.parent) as work:
        pending = Path(work) / path.name
        with pending.open("wb") as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), mode)
            os.fsync(stream.fileno())
        os.replace(pending, path)
        sync_directory(path.parent)


def update_plugin(action, package, root, home):
    compatible = root / "sys/firmware/devicetree/base/compatible"
    if b"oppo,opd2515" not in compatible.read_bytes().split(b"\0"):
        raise ValueError("This update is for the OPPO Pad Mini OPD2515")
    subprocess.run(["bash", str(package / CHECKER), str(root)], check=True)
    metadata = json.loads((package / METADATA).read_text(encoding="ascii"))
    if (not isinstance(metadata, dict) or set(metadata) != {"previous", "update", "service"}
            or not all(isinstance(value, str) and DIGEST.fullmatch(value) for value in metadata.values())
            or metadata["previous"] == metadata["update"]):
        raise ValueError("Invalid monitor update metadata")

    home = home.resolve(strict=True)
    target = home / PLUGIN
    service = home / DROP_IN
    for path in (target, service):
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f"Expected the installed Armada monitor file at {path}")
    if digest(service.read_bytes()) != metadata["service"]:
        raise ValueError("The monitor service configuration differs from the supported installation")

    previous = metadata["previous"]
    updated = metadata["update"]
    backup = target.with_name(f".opd2515-previous-{previous}")
    directory = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        # One update or rollback at a time, including retries after interruption.
        fcntl.flock(directory, fcntl.LOCK_EX)
        installed = plugin_bytes(target)
        current = digest(installed)
        if action != "rollback":
            new_data = plugin_bytes(package / NAME, updated)
        if current not in {previous, updated}:
            raise ValueError("Installed plugin does not match either supported version")
        saved_data = None
        if backup.exists() or backup.is_symlink():
            saved_data = plugin_bytes(backup, previous)

        if action == "check":
            return "Monitor update already installed." if current == updated else "Monitor update preflight passed."
        if action == "apply" and current == updated:
            return "Monitor update already installed."
        if action == "rollback" and current == previous:
            return "The earlier monitor plugin is already active on disk."

        mode = stat.S_IMODE(target.stat().st_mode)
        if action == "apply":
            if saved_data is None:
                replace_file(backup, installed, 0o600)
            replace_file(target, new_data, mode)
            return "Monitor plugin updated."
        if saved_data is None:
            raise ValueError("No previous plugin was saved on this installation")
        replace_file(target, saved_data, mode)
        return "Earlier monitor plugin restored."
    finally:
        os.close(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("prepare", help="create a local update directory from verified build outputs")
    for name in ("previous", "update", "service", "output"):
        build.add_argument(name, type=Path)
    for name in ("check", "apply", "rollback"):
        commands.add_parser(name)
    args = parser.parse_args()

    try:
        if args.command == "prepare":
            prepare(args.previous, args.update, args.service, args.output)
        else:
            if os.geteuid() == 0:
                raise ValueError("Run this command as the Armada desktop user, without sudo")
            home = Path(pwd.getpwuid(os.getuid()).pw_dir)
            package = Path(__file__).resolve().parent
            print(update_plugin(args.command, package, Path("/"), home))
            if args.command != "check":
                result = subprocess.run(["systemctl", "--user", "try-restart", "plasma-ksystemstats.service"])
                if result.returncode:
                    print("Sign out and back in to load the plugin.")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
