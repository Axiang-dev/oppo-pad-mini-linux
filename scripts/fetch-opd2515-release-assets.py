#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Download and verify the individual OPD2515 GitHub Release assets."""

import argparse
import hashlib
from http.client import HTTPException
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "armada/opd2515-release-assets.json"
DOWNLOAD = "https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download"


def matches(path, expected):
    if not path.is_file() or path.is_symlink():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


def fetch(directory, verify_only, assets=None, manifest=DEFAULT_MANIFEST):
    lock = json.loads(manifest.read_bytes())
    if "candidate_commit" in lock and not verify_only:
        raise ValueError("For a development build, supply -AssetsDirectory from the matching boot job")
    tag = lock["tag"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", tag):
        raise ValueError("Invalid release tag")
    files = lock["files"]
    if assets is not None:
        if not set(assets) <= files.keys():
            raise ValueError("Requested asset is absent from the release lock")
        files = {name: files[name] for name in assets}
    if not verify_only:
        directory.mkdir(parents=True, exist_ok=True)
    for name, expected in files.items():
        if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", name)
                or not re.fullmatch(r"[a-f0-9]{64}", expected)):
            raise ValueError("Invalid release asset lock")
        path = directory / name
        if matches(path, expected):
            print(f"Verified {name}", flush=True)
            continue
        if verify_only or path.exists() or path.is_symlink():
            raise ValueError(f"Release asset is missing or has the wrong SHA-256: {name}")
        print(f"Downloading {name} from {tag}", flush=True)
        request = Request(f"{DOWNLOAD}/{tag}/{name}", headers={"User-Agent": "OPD2515-Armada-Installer"})
        with tempfile.TemporaryDirectory(prefix=".opd2515-release-", dir=directory) as scratch:
            partial = Path(scratch) / name
            with urlopen(request, timeout=90) as response, partial.open("xb") as stream:
                shutil.copyfileobj(response, stream)
            if not matches(partial, expected):
                raise ValueError(f"Downloaded file has the wrong SHA-256: {name}")
            if not path.exists():
                partial.rename(path)
            elif not matches(path, expected):
                raise ValueError(f"Release asset changed during the download: {name}")
        print(f"Verified {name}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--asset", action="append", help="Select a named locked asset; repeat to select more")
    args = parser.parse_args()
    try:
        fetch(args.directory, args.verify_only, args.asset, args.manifest)
    except (OSError, HTTPException, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
