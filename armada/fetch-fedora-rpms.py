#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Download Fedora 44 RPMs from an OPD2515 SHA-256 manifest."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile


FEDORA = "https://dl.fedoraproject.org/pub/fedora/linux"
KOJI = "https://kojipkgs.fedoraproject.org/packages"
SUBPACKAGES = {
    "fcitx5-chinese-addons-data": "fcitx5-chinese-addons",
    "fcitx5-data": "fcitx5",
    "fcitx5-libs": "fcitx5",
    "fcitx5-qt-libfcitx5qt6widgets": "fcitx5-qt",
    "libime-data": "libime",
}


def download(line, directory):
    digest, relative = line.split()
    filename = Path(relative).name
    name, version, release_arch = filename.removesuffix(".rpm").rsplit("-", 2)
    release, arch = release_arch.rsplit(".", 1)
    source = SUBPACKAGES.get(name, name.removesuffix("-devel"))
    rpm = directory / filename
    routes = (
        f"{FEDORA}/updates/44/Everything/aarch64/Packages/{name[0]}/{filename}",
        f"{FEDORA}/releases/44/Everything/aarch64/os/Packages/{name[0]}/{filename}",
        f"{KOJI}/{source}/{version}/{release}/{arch}/{filename}",
    )
    failures = []
    for url in routes:
        result = subprocess.run(
            ["curl", "-fsSL", "--retry", "1", "--connect-timeout", "12", "--max-time", "1800",
             "--speed-time", "60", "--speed-limit", "1024",
             "--output", str(rpm), url],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        if result.returncode != 0:
            failures.append(f"{url}: {result.stderr.decode(errors='replace').strip()}")
            continue
        with rpm.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() == digest:
                return filename
        failures.append(f"{url}: SHA-256 mismatch")
    raise ValueError(f"Cannot fetch the pinned RPM {filename}\n" + "\n".join(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Pinned RPM SHA-256 manifest")
    parser.add_argument("output", type=Path, help="New directory for the verified RPMs")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("output already exists")
    try:
        entries = args.manifest.read_text(encoding="ascii").splitlines()
        entry_pattern = re.compile(r"[0-9a-f]{64}\s+(?:\./)?[A-Za-z0-9.+_-]+\.rpm")
        if not entries or any(not entry_pattern.fullmatch(line) for line in entries):
            raise ValueError("Invalid RPM SHA-256 manifest")
        with tempfile.TemporaryDirectory(prefix=".opd-fcitx-", dir=args.output.parent) as work:
            cache = Path(work) / "rpms"
            cache.mkdir()
            with ThreadPoolExecutor(max_workers=6) as workers:
                for job in as_completed([workers.submit(download, line, cache) for line in entries]):
                    print(f"Verified {job.result()}", flush=True)
            cache.rename(args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
