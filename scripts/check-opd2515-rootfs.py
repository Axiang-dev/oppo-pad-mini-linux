#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compare the project lock with upstream ARM64 tags without downloading any image layers."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

IMAGE = "ghcr.io/armada-os/armada"
LOCK = Path(__file__).resolve().parents[1] / "armada/opd2515-build.lock.json"


def inspect(tag):
    raw = subprocess.check_output(["skopeo", "inspect", "--raw", f"docker://{IMAGE}:{tag}"], timeout=90)
    digest = "sha256:" + hashlib.sha256(raw).hexdigest()
    manifest = json.loads(raw)
    if not manifest.get("layers"):
        raise ValueError(f"{tag}: expected a single image manifest. Review its ARM64 descriptor.")
    config = subprocess.check_output(["skopeo", "inspect", "--config", f"docker://{IMAGE}@{digest}"],
                                     timeout=90)
    data = json.loads(config)
    if (data["os"], data["architecture"]) != ("linux", "arm64"):
        raise ValueError(f"{tag}: unexpected platform")
    print(tag, digest, len(manifest["layers"]), "layers",
          data["config"]["Labels"]["org.opencontainers.image.revision"], flush=True)
    return f"{IMAGE}@{digest}", len(manifest["layers"])


def main():
    rootfs = json.loads(LOCK.read_bytes())["rootfs"]
    print("Locked", rootfs["build_id"], rootfs["image"], flush=True)
    results = [inspect(tag) for tag in ("stable", "latest")]
    if rootfs["platform"] != "linux/arm64" or any(
        result != (rootfs["image"], rootfs["layers"]) for result in results
    ):
        print("Upstream and lock differ. Review and rebuild the complete candidate before promotion.")
        return 1
    print("Stable and latest match the locked ARM64 manifest.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Unable to check the rootfs: {error}")
