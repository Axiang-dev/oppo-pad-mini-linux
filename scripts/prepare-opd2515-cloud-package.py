#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Join a CI-built root image and prepare the target tablet's private files."""

import argparse
import gzip
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ARMADA = HERE.parent / "armada"
IMAGE = "armada-root.ext4"
ARCHIVE = IMAGE + ".gz"
IMAGE_BYTES = 32 * 1024**3
OVERLAY = "opd2515-device-addon.tar.gz"
OVERLAY_FILES = "device-files.sha256"
BOOT_FILES = ("NativeArmadaLocal.efi", "NativeArmadaLocal.img", "NativeMulti.dtb", "NativeRadio.dtb")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checksums(directory, filename):
    result = {}
    for line in (directory / filename).read_text(encoding="ascii").splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  ([a-zA-Z0-9._/-]+)", line)
        if not match or match[2] in result:
            raise ValueError(f"Invalid entry in {filename}")
        result[match[2]] = match[1]
    return result


def join_image(source, target):
    for name in ("opd2515-build.lock.json", "opd2515-release-assets.json"):
        if (source / name).read_bytes() != (ARMADA / name).read_bytes():
            raise ValueError(f"The rootfs was built for a different configuration: {name}")
    parts = checksums(source, "SHA256SUMS")
    names = [f"{ARCHIVE}.part-{i:02d}" for i in range(len(parts))]
    if not names or set(parts) != set(names):
        raise ValueError("The rootfs part list must be complete and consecutively numbered")
    archive_hashes = checksums(source, ARCHIVE + ".sha256")
    raw_hashes = checksums(source, IMAGE + ".sha256")
    if set(archive_hashes) != {ARCHIVE} or set(raw_hashes) != {IMAGE}:
        raise ValueError("Invalid rootfs checksum names")
    compressed_size = sum((source / name).stat().st_size for name in names)
    if shutil.disk_usage(target.parent).free < compressed_size + 512 * 1024**2:
        raise ValueError("Choose a local disk with room for the combined rootfs and device firmware")

    whole = hashlib.sha256()
    with target.open("xb") as joined:
        for name in names:
            part = hashlib.sha256()
            with (source / name).open("rb") as stream:
                while chunk := stream.read(4 * 1024**2):
                    part.update(chunk)
                    whole.update(chunk)
                    joined.write(chunk)
            if part.hexdigest() != parts[name]:
                raise ValueError(f"Rootfs part failed its checksum: {name}")
    if whole.hexdigest() != archive_hashes[ARCHIVE]:
        raise ValueError("The combined rootfs failed its checksum")
    raw = hashlib.sha256()
    size = 0
    with gzip.open(target, "rb") as stream:
        while chunk := stream.read(4 * 1024**2):
            size += len(chunk)
            if size > IMAGE_BYTES:
                raise ValueError("The decompressed rootfs exceeds 32 GiB")
            raw.update(chunk)
    if size != IMAGE_BYTES or raw.hexdigest() != raw_hashes[IMAGE]:
        raise ValueError("The decompressed rootfs failed its size or checksum check")
    return archive_hashes[ARCHIVE], raw_hashes[IMAGE]


def prepare(args, work):
    subprocess.run([sys.executable, HERE / "fetch-opd2515-release-assets.py", args.assets, "--verify-only"], check=True)
    package = work / "package"
    package.mkdir()
    archive = package / ARCHIVE
    compressed_hash, raw_hash = join_image(args.rootfs, archive)

    private = work / "private"
    source = ["--collected", args.collected] if args.collected else ["--adb", args.adb, "--serial", args.serial]
    subprocess.run([sys.executable, HERE / "stage-opd2515-installer-inputs.py", private, *source], check=True)
    radio = sorted((private / "boot").glob("Radio-*"))
    if len(radio) != 5:
        raise ValueError("The target's radio firmware set is incomplete")
    for path in (*[args.assets / name for name in BOOT_FILES], *radio,
                 private / "armada-root-partuuid", private / "bluetooth-address"):
        shutil.copyfile(path, package / path.name)

    firmware_files = []
    with tarfile.open(private / "opd2515-device-addon.tar.xz", "r:xz") as original, \
            tarfile.open(package / OVERLAY, "w:gz", format=tarfile.GNU_FORMAT) as overlay:
        for member in original:
            if member.isdir():
                overlay.addfile(member)
                continue
            if not member.isfile():
                raise ValueError("The private firmware archive contains an unexpected entry")
            with original.extractfile(member) as contents:
                checksum = hashlib.file_digest(contents, "sha256").hexdigest()
                contents.seek(0)
                overlay.addfile(member, contents)
            firmware_files.append(f"{checksum}  {member.name}\n")
    (package / OVERLAY_FILES).write_bytes("".join(firmware_files).encode("ascii"))
    subprocess.run([sys.executable, ARMADA / "early-boot/efi/write-armada-root-config.py", archive,
                    package / "armada-root-partuuid", package / "ArmadaRoot.cfg"], check=True)

    entries = [*BOOT_FILES, *[path.name for path in radio], "ArmadaRoot.cfg",
               "armada-root-partuuid", "bluetooth-address", OVERLAY, OVERLAY_FILES]
    manifest = "".join(f"{digest(package / name)}  {name}\n" for name in entries)
    (package / "SHA256SUMS").write_bytes((manifest + f"{raw_hash}  {IMAGE}\n").encode("ascii"))
    (package / (ARCHIVE + ".sha256")).write_bytes(f"{compressed_hash}  {ARCHIVE}\n".encode("ascii"))
    package.rename(args.output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rootfs", type=Path, help="Verified build attachments and checksum files")
    parser.add_argument("assets", type=Path, help="Matching pinned boot assets")
    parser.add_argument("output", type=Path, help="New directory for the personalized installation package")
    parser.add_argument("--adb", default="adb")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--serial", help="Selected OPD2515 in ColorOS")
    source.add_argument("--collected", type=Path, help="Existing stock snapshot for the same tablet")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("output must be a new directory")
    try:
        with tempfile.TemporaryDirectory(prefix=".opd2515-cloud-", dir=args.output.parent) as scratch:
            prepare(args, Path(scratch))
    except (OSError, EOFError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")
    print(f"OPD2515_PACKAGE_READY={args.output.resolve()}")


if __name__ == "__main__":
    main()
