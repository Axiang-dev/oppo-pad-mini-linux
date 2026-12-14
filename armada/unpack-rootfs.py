#!/usr/bin/env python3
"""Verify cached Armada OCI blobs and unpack the locked image with umoci."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


def check_blob(path, descriptor):
    expected = descriptor["digest"]
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", expected):
        raise ValueError(f"Unsupported digest {expected!r}")
    if "size" in descriptor and path.stat().st_size != descriptor["size"]:
        raise ValueError(f"Incorrect size for {path.name}")
    with path.open("rb") as stream:
        actual = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Digest mismatch for {path.name}: {actual}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="Directory containing MANIFEST.json and blobs")
    parser.add_argument("config", type=Path, help="Original OCI configuration blob")
    parser.add_argument("output", type=Path, help="New directory for the OCI layout and bundle")
    args = parser.parse_args()
    lock_path = Path(__file__).resolve().with_name("opd2515-build.lock.json")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))["rootfs"]

    manifest_path = (args.cache / "MANIFEST.json").resolve(strict=True)
    manifest_digest = lock["image"].rsplit("@", 1)[1]
    check_blob(manifest_path, {"digest": manifest_digest})
    manifest = json.loads(manifest_path.read_bytes())
    config_path = args.config.resolve(strict=True)
    check_blob(config_path, manifest["config"])
    config = json.loads(config_path.read_bytes())
    if f'{config["os"]}/{config["architecture"]}' != lock["platform"]:
        raise ValueError("OCI configuration platform differs from the build lock")
    if len(manifest["layers"]) != lock["layers"]:
        raise ValueError("OCI manifest layer count differs from the build lock")

    args.output.mkdir()
    layout = args.output / "oci"
    blobs = layout / "blobs" / "sha256"
    blobs.mkdir(parents=True)
    (blobs / manifest_digest.removeprefix("sha256:")).symlink_to(manifest_path)
    (blobs / manifest["config"]["digest"].removeprefix("sha256:")).symlink_to(config_path)
    for number, descriptor in enumerate(manifest["layers"], 1):
        digest = descriptor["digest"].removeprefix("sha256:")
        if not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError(f"Invalid layer digest {descriptor['digest']!r}")
        layer = (args.cache / "blobs" / "sha256" / digest).resolve(strict=True)
        check_blob(layer, descriptor)
        (blobs / digest).symlink_to(layer)
        if number % 16 == 0 or number == lock["layers"]:
            print(f"Verified {number}/{lock['layers']} OCI layers", flush=True)

    descriptor = {
        "mediaType": "application/vnd.oci.image.manifest.v1+json",
        "digest": manifest_digest,
        "size": manifest_path.stat().st_size,
        "annotations": {"org.opencontainers.image.ref.name": "locked"},
    }
    (layout / "oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}\n', encoding="utf-8")
    (layout / "index.json").write_text(
        json.dumps({"schemaVersion": 2, "manifests": [descriptor]}) + "\n", encoding="utf-8"
    )
    subprocess.run(
        ["umoci", "unpack", "--image", f"{layout}:locked", str(args.output / "bundle")],
        check=True,
    )

    root = args.output / "bundle" / "rootfs"
    releases = dict(
        line.partition("=")[::2]
        for line in (root / "usr/lib/os-release").read_text(encoding="utf-8").splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    )
    if releases.get("BUILD_ID", "").strip('"') != lock["build_id"]:
        raise ValueError("Unpacked release does not match the build lock")
    for path in ("usr/lib/systemd/systemd", "usr/bin/plasmashell", "usr/lib/modules"):
        if not (root / path).exists():
            raise FileNotFoundError(root / path)
    print(f"Armada build {lock['build_id']} unpacked at {root}", flush=True)


if __name__ == "__main__":
    main()
