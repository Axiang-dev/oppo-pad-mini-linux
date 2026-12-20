#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Prepare a local installation overlay from the owner's ColorOS over ADB."""

import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from uuid import UUID, uuid4


HERE = Path(__file__).resolve().parent
ARMADA = HERE.parent / "armada"
QCA = ("ornbcscal10.b11", "ornbcscal10.bin", "ornbtfw10.tlv", "ornnv10.bin")
QCOM = ("gen80900_sqe.fw", "gen80900_aqe.fw", "gen80900_gmu.bin", "gen80900_zap.mbn")
GPU = "usr/lib/firmware/qcom/opd2515"
STATE = "var/lib/opd2515"
ADDRESS = "etc/opd2515/bluetooth-address"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def normalize_file(entry):
    if not (entry.isdir() or entry.isreg()):
        raise ValueError(f"Unexpected type in private stock archive: {entry.name}")
    entry.uid = entry.gid = entry.mtime = 0
    entry.uname = entry.gname = "root"
    early = f"{STATE}/early-firmware"
    speaker = f"{STATE}/speaker-calibration"
    if entry.isdir():
        entry.mode = 0o700 if entry.name == early or entry.name.startswith(early + "/") or entry.name == speaker else 0o755
    elif entry.name == ADDRESS or entry.name == f"{early}/SHA256SUMS" or entry.name.startswith(speaker + "/"):
        entry.mode = 0o600
    else:
        entry.mode = 0o644
    return entry


def create(stock, output):
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a new output directory")
    address = (stock / "bluetooth-address").read_text(encoding="ascii").strip().upper()
    if (not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", address)
            or address in {"00:00:00:00:00:00", "02:00:00:00:00:00"} or int(address[:2], 16) & 1):
        raise ValueError("ColorOS did not provide a usable Bluetooth address")
    partition_id = UUID((stock / "armada-root-partuuid").read_text(encoding="ascii").strip())
    if not partition_id.int:
        raise ValueError("The target root partition identifier is empty")

    with tempfile.TemporaryDirectory(prefix=".armada-local-", dir=output.parent) as temporary:
        work = Path(temporary)
        bundle = work / "device"
        bundle.mkdir()
        overlay = work / "overlay"
        (overlay / STATE).mkdir(parents=True)
        esp = bundle / "boot"
        esp.mkdir()

        def copy(source, target):
            path = stock / source
            if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size == 0:
                raise ValueError(f"Invalid local device input: {source}")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)

        for name in QCOM:
            copy(f"vendor/{name}", overlay / GPU / name)
        touch = "vnd_tp_fw_main.bin"
        copy(f"odm/tp/ivy/{touch}", overlay / "usr/lib/firmware" / touch)
        radio = [(f"qca/{name}", f"usr/lib/firmware/qca/{name}") for name in QCA]
        radio.append(("qcom/opd2515/qupv3fw.elf", f"{GPU}/qupv3fw.elf"))
        for source, target in radio:
            copy(source, overlay / target)
            copy(source, esp / ("Radio-" + Path(source).name))
        expected_adsp = {
            "adsp.mdt", "adsp_dtb.mdt", *(f"adsp_dtb.b{index:02}" for index in range(3)),
            *(f"adsp.b{index:02}" for index in range(55) if index not in {29, 53}),
        }
        for line in (stock / "adsp/SHA256SUMS").read_text(encoding="ascii").splitlines():
            match = re.fullmatch(r"([a-f0-9]{64})  (adsp(?:_dtb)?\.(?:mdt|b[0-9]{2}))", line)
            if not match or match[2] not in expected_adsp:
                raise ValueError("Invalid ADSP checksum entry")
            expected, name = match.groups()
            expected_adsp.remove(name)
            target = overlay / GPU / name
            copy(f"adsp/{name}", target)
            if digest(target) != expected:
                raise ValueError(f"ADSP checksum mismatch: {name}")
        if expected_adsp:
            raise ValueError("ADSP firmware is incomplete")

        early = ARMADA / "early-boot"
        subprocess.run([sys.executable, early / "initramfs_stock.py", stock,
                        overlay / STATE / "early-firmware"], check=True)
        subprocess.run([sys.executable, early / "build-speaker-headers.py",
                        stock / "speaker/acdb_cal.acdb", overlay / STATE / "speaker-calibration",
                        "--runtime-calibration"], check=True)
        local_address = overlay / ADDRESS
        local_address.parent.mkdir(parents=True)
        local_address.write_text(address + "\n", encoding="ascii", newline="\n")
        (bundle / "bluetooth-address").write_bytes(local_address.read_bytes())
        (bundle / "armada-root-partuuid").write_bytes(f"{partition_id}\n".encode("ascii"))
        (bundle / "root-filesystem-uuid").write_bytes(f"{uuid4()}\n".encode("ascii"))
        with tarfile.open(bundle / "opd2515-device-addon.tar.xz", "w:xz", format=tarfile.PAX_FORMAT) as archive:
            for path in sorted(overlay.iterdir()):
                archive.add(path, path.name, filter=normalize_file)
        relative = sorted(path.relative_to(bundle).as_posix() for path in bundle.rglob("*") if path.is_file())
        (bundle / "SHA256SUMS").write_text(
            "".join(f"{digest(bundle / name)}  {name}\n" for name in relative),
            encoding="ascii", newline="\n",
        )
        bundle.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="A new directory for private local inputs")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--serial", help="Collect from the selected ColorOS tablet")
    source.add_argument("--collected", type=Path, help="Reuse a stock snapshot from this tablet")
    parser.add_argument("--adb", default="adb")
    args = parser.parse_args()
    output = args.output.absolute()
    try:
        if args.serial:
            with tempfile.TemporaryDirectory(prefix=".opd2515-collect-", dir=output.parent) as scratch:
                stock = Path(scratch) / "stock"
                subprocess.run([sys.executable, HERE / "collect-opd2515-coloros.py",
                                "--adb", args.adb, "--serial", args.serial,
                                "--root-partition", "--speaker-calibration", stock], check=True)
                create(stock.resolve(strict=True), output)
        else:
            create(args.collected.resolve(strict=True), output)
    except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Private installation inputs saved at {output}")


if __name__ == "__main__":
    main()
