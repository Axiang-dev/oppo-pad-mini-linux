#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Collect allowlisted OPD2515 build inputs from rooted ColorOS over ADB."""

import argparse
import hashlib
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile


GPU = (
    "gen80900_sqe.fw",
    "gen80900_aqe.fw",
    "gen80900_gmu.bin",
    "gen80900_zap.mbn",
)
QCA = ("ornbcscal10.b11", "ornbcscal10.bin", "ornbtfw10.tlv", "ornnv10.bin")
NXP = ("libtfadsp_sb7_0_rx.so", "libtfadsp_sb7_0_tx.so")
WIFI = {
    **{f"wcn7750/wpss.b{index:02}": f"wpss.b{index:02}" for index in range(1, 11)},
    "wcn7750/wpss.mdt": "wpss.mdt",
    **{
        f"ath12k/WCN7750/hw1.0/{local}": stock
        for local, stock in (
            ("aux_ucode.bin", "aux_ucode.elf"),
            ("board.bin", "bdwlan.bin"),
            ("regdb.bin", "regdb.bin"),
            ("phy_ucode.elf", "phy_ucode.elf"),
            ("qdss_trace_config_perf_v1.cfg", "qdss_trace_config_perf_v1.cfg"),
        )
    },
}
ADSP = (
    "adsp.mdt",
    *(f"adsp.b{index:02}" for index in range(55) if index not in {29, 53}),
    "adsp_dtb.mdt",
    *(f"adsp_dtb.b{index:02}" for index in range(3)),
)


class Device:
    def __init__(self, adb, serial):
        self.adb = [adb, "-s", serial]
        self.cwd = Path(adb).resolve().parent if Path(adb).is_absolute() and adb.lower().endswith(".exe") else None

    def run(self, command):
        result = subprocess.run(
            [*self.adb, "exec-out", f"su -c {shlex.quote(command)}"],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            cwd=self.cwd,
            timeout=90,
            check=True,
        )
        return result.stdout

    def text(self, command):
        return self.run(command).decode("ascii").strip()

    def read(self, remote, block=False):
        name = shlex.quote(remote)
        check_kind = "-b" if block else "-f"
        expected = self.text(f"test {check_kind} {name} && sha256sum {name}")
        match = re.fullmatch(r"([0-9a-f]{64})\s+\S+", expected)
        if not match:
            raise ValueError(f"Could not read or hash {remote}")
        data = self.run(f"cat {name}")
        if not data or hashlib.sha256(data).hexdigest() != match[1]:
            raise ValueError(f"Firmware readback mismatch for {remote}")
        return data


def bluetooth_address(device):
    address = device.text("settings get secure bluetooth_address").upper()
    octets = re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", address)
    if (
        not octets
        or address in {"00:00:00:00:00:00", "02:00:00:00:00:00"}
        or int(address[:2], 16) & 1
    ):
        raise ValueError("ColorOS did not provide a usable Bluetooth address")
    return address + "\n"


def root_partition_uuid(device):
    values = device.text(
        'set -eu; root=$(readlink -f /dev/block/by-name/armada-root); '
        'test "$root" = /dev/block/sda17; test -b "$root"; '
        'grep -x PARTNAME=armada-root /sys/class/block/sda17/uevent; '
        'sed -n "s/^PARTUUID=//p" /sys/class/block/sda17/uevent'
    ).splitlines()
    if len(values) != 2 or values[0] != "PARTNAME=armada-root":
        raise ValueError("Expected the Armada root partition at sda17")
    uuid = values[1].lower()
    if not re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", uuid) or not uuid.replace("-", "").strip("0"):
        raise ValueError("ColorOS did not report a valid Armada root partition UUID")
    return uuid


def collect(device, directory, speaker_calibration=False, root_partition=False):
    identity = device.text(
        'id -u; getprop ro.product.model; getprop sys.boot_completed; getprop ro.boot.slot_suffix'
    ).splitlines()
    if len(identity) != 4 or identity[:3] != ["0", "OPD2515", "1"] or identity[3] not in {"_a", "_b"}:
        raise ValueError("A rooted OPD2515 running ColorOS is required")

    address = bluetooth_address(device)
    if root_partition:
        descriptor = directory / "armada-root-partuuid"
        descriptor.write_text(root_partition_uuid(device) + "\n", encoding="ascii", newline="\n")
        descriptor.chmod(0o600)
    for subdirectory in ("vendor", "odm/tp/ivy", "qca", "qcom/opd2515", "adsp", "speaker"):
        (directory / subdirectory).mkdir(parents=True)
    for name in GPU:
        (directory / "vendor" / name).write_bytes(device.read(f"/vendor/firmware/{name}"))
    touch = "tp/ivy/vnd_tp_fw_main.bin"
    (directory / "odm" / touch).write_bytes(device.read(f"/odm/firmware/{touch}"))
    for name in QCA:
        (directory / "qca" / name).write_bytes(device.read(f"/vendor/bt_firmware/image/{name}"))

    for name in NXP:
        (directory / "speaker" / name).write_bytes(device.read(f"/odm/lib/rfsa/adsp/{name}"))

    if speaker_calibration:
        data = device.read("/odm/etc/acdbdata/acdb_cal.acdb")
        (directory / "speaker/acdb_cal.acdb").write_bytes(data)

    qup = device.read(f"/dev/block/by-name/qupfw{identity[3]}", block=True)
    if len(qup) != 81920 or not qup.startswith(b"\x7fELF"):
        raise ValueError("Unexpected OPD2515 QUP firmware partition layout")
    (directory / "qcom/opd2515/qupv3fw.elf").write_bytes(qup[:65536])

    with (directory / "adsp/SHA256SUMS").open("w", encoding="ascii", newline="\n") as manifest:
        for name in ADSP:
            data = device.read(f"/vendor/firmware_mnt/image/{name}")
            (directory / "adsp" / name).write_bytes(data)
            manifest.write(f"{hashlib.sha256(data).hexdigest()}  {name}\n")

    for local, stock in WIFI.items():
        target = directory / "wifi" / local
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(device.read(f"/vendor/firmware_mnt/image/wcn7750/{stock}"))

    with (directory / "bluetooth-address").open("x", encoding="ascii", newline="\n") as descriptor:
        descriptor.write(address)
    (directory / "bluetooth-address").chmod(0o600)


def verify_wifi(directory, ramdisk):
    for local in WIFI:
        name = f"armada-wifi/firmware/{local}"
        with ramdisk.open("rb") as source:
            data = subprocess.run(
                ["cpio", "-i", "--quiet", "--to-stdout", name],
                stdin=source,
                capture_output=True,
                check=True,
            ).stdout
        if data != (directory / "wifi" / local).read_bytes():
            raise ValueError(f"Embedded Wi-Fi firmware does not match ColorOS: {local}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--serial", required=True, help="Use the identifier shown by adb devices")
    parser.add_argument("--boot-ramdisk", type=Path, help="Verify Wi-Fi firmware against the #184 initramfs")
    parser.add_argument("--speaker-calibration", action="store_true", help="Read the stock ACDB for local kernel builds")
    parser.add_argument("--root-partition", action="store_true", help="Read the local Armada root partition UUID")
    parser.add_argument("output", type=Path, help="New directory for private device inputs")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or args.output.is_symlink():
        parser.error("output must be a new directory")
    try:
        with tempfile.TemporaryDirectory(dir=output.parent, prefix=".opd2515-", ignore_cleanup_errors=True) as work:
            collected = Path(work)
            collect(Device(args.adb, args.serial), collected, args.speaker_calibration, args.root_partition)
            if args.boot_ramdisk:
                verify_wifi(collected, args.boot_ramdisk)
            if output.exists() or output.is_symlink():
                raise ValueError("output already exists")
            collected.rename(output)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        if isinstance(error, subprocess.SubprocessError):
            print("ADB command failed. Check the selected device, USB debugging and root access.", file=sys.stderr)
        else:
            print(str(error), file=sys.stderr)
        return 1
    count = len(GPU) + len(QCA) + len(ADSP) + len(WIFI) + len(NXP) + 2 + int(args.speaker_calibration)
    print(f"Verified {count} firmware files and saved the Bluetooth address privately.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
