#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Fetch the pinned MdePkg headers used to compile the Armada EFI loader."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def fetch(entry, url, directory):
    expected, name = entry.split("  ", 1)
    path = directory / name
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "3",
         "--connect-timeout", "15", "--max-time", "90", "--output", str(path), f"{url}/{name}"],
        check=True,
    )
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"EDK II header checksum mismatch: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New MdePkg include directory")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("output directory already exists")

    here = Path(__file__).resolve().parent
    lock = json.loads((here.parents[1] / "opd2515-build.lock.json").read_bytes())
    revision = lock["boot"]["edk2_commit"]
    source = f"https://raw.githubusercontent.com/tianocore/edk2/{revision}/MdePkg/Include"
    manifest = (here / "edk2-headers.SHA256SUMS").read_text(encoding="ascii").splitlines()
    try:
        with tempfile.TemporaryDirectory(prefix=".opd-edk2-", dir=args.output.parent) as work:
            staged = Path(work) / "Include"
            with ThreadPoolExecutor(max_workers=6) as workers:
                downloads = [workers.submit(fetch, entry, source, staged) for entry in manifest]
                for download in as_completed(downloads):
                    download.result()
            staged.rename(args.output)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Verified {len(manifest)} EDK II headers at {args.output}")


if __name__ == "__main__":
    main()
