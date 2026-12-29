#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the Preview 2 Windows installer and optionally fetch its missing rootfs parts.

No device access. The default is local verification only.
"""

import argparse
import hashlib
from http.client import HTTPException
import os
from pathlib import Path
import tempfile
from urllib.request import urlopen

# SHA-256 of the files used by the Windows prebuilt path at
# 43483aae0c58b9b1ba29db05f44061cdc0bd73a6. Keep these separate from main.
TOOLS = {
    "scripts/armada-agent.ps1": "13a36e6b2522a46cdc9f9feea1d9b71fb7532bd349f1e168bc1696589639f9d9",
    "scripts/collect-opd2515-coloros.py": "4b9b86c4fb75dfbb7b69d8bfe207bb2b008a8074a899cba28b6940629c3553ed",
    "scripts/fetch-opd2515-release-assets.py": "6d2a967888e697d322563a3b534bd5a4288e273a80ab0c5c05787f53b5a48120",
    "scripts/prepare-opd2515-cloud-package.py": "139962538c903a45b791a84dfd5d7e574f62f1e5ba5bc9e25228541a634e7a09",
    "scripts/stage-opd2515-installer-inputs.py": "6c450e12c94589b79d566ea2ab1bc123192f03989610a0e6f25b504fa19e0cda",
    "scripts/install-opd2515.ps1": "86db4af611f336fb5591945974fd89fa7e491ac2c57f25d9993dd868b9b43beb",
    "scripts/install-opd2515-rootfs.ps1": "fe2c0c8ae8fe60a04818001da3fdc35957028ba8bd478e172e4e0088b3334c14",
    "armada/opd2515-build.lock.json": "759544e5a1cc9f0c37f25dc440570bb857b6e4480dedbea80bb6e1601a8f7265",
    "armada/opd2515-release-assets.json": "623ddb8c1f9a5188024438cfaee5e4694e87a171f89aa221a265f945633454c5",
    "armada/early-boot/initramfs_stock.py": "0346df72c1d7e08102a05e3496406101745b4dc1e6ab8ad47815ca19aa8c2826",
    "armada/early-boot/layout.json": "e386d56cedbcce3898c81d8489106c1f48b92c7b8339a00207bebebd8cbd757e",
    "armada/early-boot/build-speaker-headers.py": "2ce92bd2833ca47ea5a175b10e6f99fcb0c008352fb7fb9ef76d0bb1cf134b90",
    "armada/early-boot/efi/write-armada-root-config.py": "d5a5765d63bccc40f81231af97588f923b66c114834fe36859e6aa701aeceea5"
}

# GitHub release asset names, byte lengths and SHA-256 digests.
BASE = "https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/"
PARTS = {
    "opd2515-build.lock.json": (696, TOOLS["armada/opd2515-build.lock.json"]),
    "opd2515-release-assets.json": (565, TOOLS["armada/opd2515-release-assets.json"]),
    "SHA256SUMS": (376, "cc9d4916ad4cb1a270bc2dbb64ce00c35c07d31ddc62a911dd6b63ca8ff56803"),
    "armada-root.ext4.sha256": (83, "4080ee3daf4ac184b7d414fa6759ae1d7050ec12d85fca75fbed61bba4884243"),
    "armada-root.ext4.gz.sha256": (86, "efba46daa199187a038c23ff277145b0fed910da4b2df236d2cc967483608c07"),
    "armada-root.ext4.gz.part-00": (1992294400, "84d60507846953650ed7b1d6a17117c849874a8905d203ce59eb5c53513e4983"),
    "armada-root.ext4.gz.part-01": (1992294400, "0d30e8a986234b82c00322277376bc805dfcf52b383daa014fc70d254b4967fa"),
    "armada-root.ext4.gz.part-02": (1992294400, "f7df28aa0d483aa20b1ac9e8e5bdfca6f9e215d3c0a04a7c5d831868696aa81d"),
    "armada-root.ext4.gz.part-03": (1227679780, "3afd2e5bf64bad98b99e504a2bb3743b91dccc398a32dd62be69881fc4f7358c"),
}


def verify(path, digest, size=None):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected regular file: {path.name}")
    if size is not None and path.stat().st_size != size:
        raise ValueError(f"Size mismatch: {path.name}")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Preview 2 SHA-256 mismatch: {path.name}")


def fetch_one(path, size, digest):
    with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
        pending = Path(scratch) / path.name
        with urlopen(BASE + path.name, timeout=90) as response, pending.open("xb") as target:
            if response.geturl().split(":", 1)[0] != "https":
                raise ValueError("Expected an HTTPS asset")
            total = 0
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > size:
                    raise ValueError(f"Download too large: {path.name}")
                target.write(chunk)
        verify(pending, digest, size)
        # Never replace another process's download, including on POSIX.
        if os.name == "nt":
            pending.rename(path)
        else:
            os.link(pending, path)


def check_parts(directory, fetch):
    missing = []
    for name, (size, digest) in PARTS.items():
        path = directory / name
        if not path.exists() and not path.is_symlink():
            missing.append(name)
        else:
            verify(path, digest, size)
    if missing and not fetch:
        raise ValueError("Missing files: " + ", ".join(missing))
    if missing:
        directory.mkdir(parents=True, exist_ok=True)
        for name in missing:
            print("Fetching", name, flush=True)
            fetch_one(directory / name, *PARTS[name])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", required=True, type=Path, help="Extracted Preview 2 installer root")
    parser.add_argument("--parts", type=Path, help="Directory for the nine rootfs files")
    parser.add_argument("--fetch", action="store_true", help="Fetch missing rootfs files only")
    args = parser.parse_args()
    if args.fetch and not args.parts:
        parser.error("--fetch requires --parts")
    try:
        for name, digest in TOOLS.items():
            verify(args.tools / name, digest)
        print("PREVIEW2_TOOLS_VERIFIED")
        if args.parts:
            check_parts(args.parts, args.fetch)
            print("PREVIEW2_PARTS_VERIFIED")
    except (OSError, HTTPException, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
