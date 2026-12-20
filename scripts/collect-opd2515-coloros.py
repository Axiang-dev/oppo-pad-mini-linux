#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Collect allowlisted OPD2515 build inputs from rooted ColorOS over ADB."""

import argparse
import hashlib
import json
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
        'capacity=$(blockdev --getsize64 "$root"); '
        'printf "%s\\n" "$capacity" | awk \'/^[0-9]+$/ && $1 + 0 >= 34359738368 { ok=1 } END { exit !ok }\'; '
        'sed -n "s/^PARTUUID=//p" /sys/class/block/sda17/uevent'
    ).splitlines()
    if len(values) != 2 or values[0] != "PARTNAME=armada-root":
        raise ValueError("Expected the Armada root partition at sda17")
    uuid = values[1].lower()
    if not re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", uuid) or not uuid.replace("-", "").strip("0"):
        raise ValueError("ColorOS did not report a valid Armada root partition UUID")
    return uuid


def efi_template_sha256():
    lock_path = Path(__file__).resolve().parents[1] / "armada/opd2515-build.lock.json"
    return json.loads(lock_path.read_bytes())["boot"]["native_multi_dtb_sha256"]


def verify_efi_template(data):
    if hashlib.sha256(data).hexdigest() != efi_template_sha256():
        raise ValueError("NativeMulti.dtb does not match the verified OPD2515 EFI layout")


def read_efi_template(device, require_legacy=False):
    try:
        script = r"""
set -eu
esp=$(readlink -f /dev/block/by-name/armada-esp)
test "$esp" = /dev/block/sda16
test -b "$esp"
grep -qx PARTNAME=armada-esp /sys/class/block/sda16/uevent
id=$(cat /sys/class/block/sda16/dev)
if awk -v device="$id" '$3 == device {found=1} END {exit !found}' /proc/1/mountinfo /proc/self/mountinfo; then
    exit 1
fi
point=$(mktemp -d /data/local/tmp/opd2515-efi-XXXXXXXX)
mounted=0
cleanup() {
    if [ "$mounted" = 1 ]; then umount "$point" || return; fi
    rmdir "$point"
}
trap cleanup EXIT
mount -t vfat -o ro,nosuid,nodev,noexec "$esp" "$point"
mounted=1
file="$point/EFI/Armada/NativeMulti.dtb"
__LEGACY_CHECK__
test -f "$file"
test "$(wc -c < "$file")" -eq 110048
cat "$file"
umount "$point"
mounted=0
"""
        legacy = 'test -s "$point/EFI/Armada/NativeGh184.efi"\ntest -s "$point/EFI/Armada/NativeGh184.img"'
        data = device.run(script.replace("__LEGACY_CHECK__", legacy if require_legacy else ""))
    except subprocess.SubprocessError as error:
        raise ValueError("Could not read NativeMulti.dtb from the existing Armada EFI partition") from error
    verify_efi_template(data)
    return data


def require_coloros(device):
    identity = device.text(
        'id -u; getprop ro.product.model; getprop sys.boot_completed; getprop ro.boot.slot_suffix'
    ).splitlines()
    if len(identity) != 4 or identity[:3] != ["0", "OPD2515", "1"] or identity[3] not in {"_a", "_b"}:
        raise ValueError("A rooted OPD2515 running ColorOS is required")
    return identity[3]


def inspect_install(device, template, release_template=False):
    require_coloros(device)
    partuuid = root_partition_uuid(device)
    probe = device.text(r"""
set -eu
test "$(readlink -f /dev/block/by-name/armada-esp)" = /dev/block/sda16
test -b /dev/block/sda16
grep -qx PARTNAME=armada-esp /sys/class/block/sda16/uevent
test "$(blockdev --getsize64 /dev/block/sda16)" -eq 536870912
for name in sda16 sda17; do
    number=$(cat "/sys/class/block/$name/dev")
    if awk -v dev="$number" '$3==dev { found=1 } END { exit !found }' /proc/1/mountinfo /proc/self/mountinfo; then
        exit 1
    fi
    test -z "$(ls -A "/sys/class/block/$name/holders")"
done
getprop ro.build.display.id
blockdev --getsize64 /dev/block/sda17
cat /sys/class/power_supply/battery/capacity
""").splitlines()
    if len(probe) != 3 or not all(value.isdecimal() for value in probe[1:]):
        raise ValueError("Could not verify Armada storage and battery status")
    if template is not None:
        verify_efi_template(template.read_bytes())
    elif release_template:
        release_lock = Path(__file__).resolve().parents[1] / "armada/opd2515-release-assets.json"
        release_digest = json.loads(release_lock.read_bytes())["files"]["NativeMulti.dtb"]
        if release_digest != efi_template_sha256():
            raise ValueError("Release template is inconsistent with the OPD2515 build lock")
    else:
        read_efi_template(device)
    bluetooth_address(device)
    return {
        "model": "OPD2515",
        "coloros_build": probe[0],
        "root_partition": "/dev/block/sda17",
        "root_partuuid": partuuid,
        "root_capacity_bytes": int(probe[1]),
        "efi_partition": "/dev/block/sda16",
        "boot_template": "verify-release-asset-during-preparation" if release_template else "verified",
        "battery_percent": int(probe[2]),
    }


def collect(device, directory, speaker_calibration=False, root_partition=False, efi_template=False):
    slot = require_coloros(device)
    address = bluetooth_address(device)
    if root_partition:
        descriptor = directory / "armada-root-partuuid"
        descriptor.write_text(root_partition_uuid(device) + "\n", encoding="ascii", newline="\n")
        descriptor.chmod(0o600)
    if efi_template:
        (directory / "NativeMulti.dtb").write_bytes(read_efi_template(device))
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

    qup = device.read(f"/dev/block/by-name/qupfw{slot}", block=True)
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
    parser.add_argument("--efi-template", action="store_true", help="Read NativeMulti.dtb from the existing Armada EFI partition")
    parser.add_argument("--check-layout", action="store_true", help="Check ColorOS and the existing Armada layout without collecting files")
    parser.add_argument("--inspect-install", action="store_true", help="Print the checked portable install layout as JSON")
    template = parser.add_mutually_exclusive_group()
    template.add_argument("--local-template", type=Path, help="Check a local NativeMulti.dtb against the build lock")
    template.add_argument("--release-template", action="store_true",
                          help="Use the pinned Release DTB instead of reading an installed copy")
    parser.add_argument("output", nargs="?", type=Path, help="New directory for private device inputs")
    args = parser.parse_args()
    if (args.local_template is not None or args.release_template) and not args.inspect_install:
        parser.error("template selection requires --inspect-install")
    if args.inspect_install:
        if args.output or args.check_layout:
            parser.error("--inspect-install does not collect files or require a legacy EFI entry")
        try:
            print(json.dumps(inspect_install(Device(args.adb, args.serial), args.local_template, args.release_template)))
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            parser.exit(1, f"Could not verify the ColorOS installation layout: {error}\n")
        return 0
    if args.check_layout:
        if args.output:
            parser.error("--check-layout does not use an output directory")
        try:
            device = Device(args.adb, args.serial)
            require_coloros(device)
            root_partition_uuid(device)
            read_efi_template(device, require_legacy=True)
            bluetooth_address(device)
        except subprocess.SubprocessError:
            print("ColorOS could not confirm a supported Armada layout. Check root access and the existing Armada partitions.", file=sys.stderr)
            return 1
        except (OSError, ValueError) as error:
            print(f"ColorOS or the existing Armada layout failed preflight: {error}", file=sys.stderr)
            return 1
        print("The existing Armada layout passed the read-only check.")
        return 0
    if args.output is None:
        parser.error("output is required for collection")
    output = args.output.resolve()
    if output.exists() or args.output.is_symlink():
        parser.error("output must be a new directory")
    try:
        with tempfile.TemporaryDirectory(dir=output.parent, prefix=".opd2515-", ignore_cleanup_errors=True) as work:
            collected = Path(work)
            collect(Device(args.adb, args.serial), collected, args.speaker_calibration, args.root_partition, args.efi_template)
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
