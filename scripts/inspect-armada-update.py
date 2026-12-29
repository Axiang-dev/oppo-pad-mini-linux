#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Verify an offline lab delta and optionally inspect its target without installing."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import runpy
import shlex
import subprocess
import time

HERE = Path(__file__).resolve().parent
LAB = runpy.run_path(str(HERE / "stage-armada-efi-lab.py"))
COLOR = runpy.run_path(str(HERE / "collect-opd2515-coloros.py"))
# Pin the whole plan, including every module, old-file allowlist and absent path.
PLANS = {
    200: "1c7afec0db91b63017af1ac5b53b3ab212a13f850a4b41114e6dd0bbbad8f7cb",
    199: "e029006b643d3871c017ba849aa520a4010765f4903a4b26f80da68283881556",
    198: "26b108d95e0facafce93cb2c00a683b025ac59977f7c9a612a88c8e09aa0670d",
    196: "e6ab56c4be6b8759a5165027c31e283bcd08fcc55866810886635d234e675133",
    197: "adefbbdad74a00ae86f94452c521235776d96e308d421c80b4600e10f68f1c59",
}


SOURCE_MODULES = {
    198: "root/usr/lib/modules/7.4.0-rc1-opd2515-maint14",
    195: "root/usr/lib/modules/7.4.0-rc1-opd2515-maint11",
    197: "root/usr/lib/modules/7.4.0-rc1-opd2515-maint13",
}


def read_plan(directory, candidate):
    manifest = directory / "plan.json"
    if (directory.is_symlink() or manifest.is_symlink() or not manifest.is_file()
            or manifest.stat().st_nlink != 1):
        raise ValueError("linked update root or invalid manifest")
    raw = manifest.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLANS.get(candidate):
        raise ValueError("unknown or modified update plan")
    plan = json.loads(raw)
    if plan["to"] != candidate:
        raise ValueError("wrong update target")
    return plan


def verify_delta(directory, candidate):
    plan = read_plan(directory, candidate)
    remaining = set(plan["files"])
    sizes = {"esp": 0, "root": 0}
    for path in directory.rglob("*"):
        name = path.relative_to(directory).as_posix()
        if path.is_symlink():
            raise ValueError(f"linked update path {name}")
        if name == "plan.json" or path.is_dir():
            continue
        if name not in remaining or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError(f"unexpected update object {name}")
        LAB["verify"](path, plan["files"][name])
        remaining.remove(name)
        sizes[name.split("/", 1)[0]] += path.stat().st_size
    if remaining:
        raise ValueError(f"missing update file {min(remaining)}")
    return plan, sizes


MOUNT = r"""
set -eu
test "$(id -u)" = 0
test "$(getprop ro.product.model)" = OPD2515
test "$(getprop sys.boot_completed)" = 1
for vol in sda16 sda17; do
    case "$vol" in sda16) label=armada-esp;; sda17) label=armada-root;; esac
    test -b "/dev/block/$vol"
    test "$(readlink -f /dev/block/by-name/$label)" = "/dev/block/$vol"
    grep -qx PARTNAME=$label /sys/class/block/$vol/uevent
    num=$(cat /sys/class/block/$vol/dev)
    awk -v n="$num" '$3==n {found=1} END {exit found ? 1 : 0}' /proc/1/mountinfo /proc/self/mountinfo
    test -z "$(ls -A /sys/class/block/$vol/holders)"
done
test "$(blockdev --getsize64 /dev/block/sda16)" = 536870912
tmp=$(mktemp -d /data/local/tmp/opd-lab-XXXXXXXX)
m1=0
m2=0
cleanup() {
    cd /
    if test "$m2" = 1; then umount "$tmp/root" || return 1; m2=0; fi
    if test "$m1" = 1; then umount "$tmp/esp" || return 1; m1=0; fi
    rmdir "$tmp/root" "$tmp/esp" "$tmp"
}
trap cleanup EXIT
mkdir "$tmp/root" "$tmp/esp"
mount -t vfat -o ro,nosuid,nodev,noexec /dev/block/sda16 "$tmp/esp"
m1=1
mount -t ext4 -o ro,noload,nosuid,nodev,noexec /dev/block/sda17 "$tmp/root"
m2=1
cd "$tmp"
for p in root/etc root/etc/opd2515 root/etc/systemd root/etc/systemd/system root/usr root/usr/lib root/usr/lib/modules \
         root/usr/libexec root/usr/libexec/armada; do
    test -d "$p"
    test ! -L "$p"
done
grep -qx ID=armada root/usr/lib/os-release
cfg=esp/EFI/Armada/ArmadaRoot.cfg
# Use ColorOS's shell utilities with the same parser as boot-armada.
bb=command
__READ_ROOT_CONFIG__
read_armada_root_config "$cfg"
grep -Fixq "PARTUUID=$armada_partuuid" /sys/class/block/sda17/uevent
uuid=$armada_uuid
blkid /dev/block/sda17 | grep -Fq " UUID=\"$uuid\""
check_hash() {
    test -f "$1" && test ! -L "$1" || { echo "missing $1"; exit 1; }
    h=$(sha256sum "$1")
    old=$1
    shift
    for allowed do
        if test "${h%% *}" = "$allowed"; then return 0; fi
    done
    echo "modified $old"
    exit 1
}
"""


def probe(plan):
    # All paths come from trusted source constants and a digest-pinned plan.
    pins = {"esp/" + key: [sha] for key, sha in LAB["menu_pins"](plan["from"]).items()}
    pins.update(plan["required_sha256"])
    pins.update({"esp/EFI/Armada/" + key: [sha] for key, sha in LAB["BASE"].items()})
    parser = HERE.parent / "armada/early-boot/sources/bin/read-armada-root-config"
    lines = [MOUNT.replace("__READ_ROOT_CONFIG__", parser.read_text(encoding="utf-8"))]
    modules = SOURCE_MODULES[plan["from"]]
    lines += [f"test ! -L {modules}", f"test ! -L {modules}/modules.dep.bin",
              f"test -f {modules}/modules.dep.bin", f"test -s {modules}/modules.dep.bin"]
    # Gamescope's two configuration directories can be missing on #195.
    # Reject an alias or a non-directory before testing a child for absence.
    parents = {str(parent) for name in set(plan["must_be_absent"]) | set(pins)
               for parent in PurePosixPath(name).parents if len(parent.parts) > 1}
    for parent in sorted(parents):
        p = shlex.quote(parent)
        lines.append(f'test ! -L {p} && {{ test ! -e {p} || test -d {p}; }} || '
                     f'{{ echo "occupied "{p}; exit 1; }}')
    if plan["to"] == 200:
        # The read-only ColorOS mount is noexec. Check the stored owner
        # execute bit without attempting to execute code from the tablet.
        lines += ["test -d root/etc/ld.so.conf.d", "test -d root/usr/bin",
                  "test ! -L root/usr/bin", "test ! -L root/usr/bin/ldconfig",
                  "test -f root/usr/bin/ldconfig",
                  "stat -c '%a' root/usr/bin/ldconfig | grep -Eq '^[1357][0-7]{2}$'",
                  "test -f root/usr/lib/systemd/system/sddm.service"]
    for path, allowed in pins.items():
        lines.append(shlex.join(["check_hash", path, *allowed]))
    for path in plan["must_be_absent"]:
        p = shlex.quote(path)
        lines.append(f'test ! -e {p} && test ! -L {p} || {{ echo "occupied "{p}; exit 1; }}')
    for name, (minimum, maximum) in LAB["RADIO"].items():
        path = shlex.quote("esp/EFI/Armada/" + name)
        lines += [f'test -f {path}', f'n=$(wc -c < {path})',
                  f'test "$n" -ge {minimum}', f'test "$n" -le {maximum}']
    lines.append(r"""
for dir in esp root; do
    df -k "$dir" | tail -n 1 | awk '{print $4}'
done
cleanup
trap - EXIT
echo UNMOUNTED
""")
    return "\n".join(lines)


def wait_for_usb(device, seconds):
    """Wait for this USB serial and normal boot before any privileged query."""
    end = time.monotonic() + seconds

    def adb(*args, max_time):
        remaining = end - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("USB wait expired without a booted OPD2515")
        return subprocess.run([*device.adb, *args], cwd=device.cwd, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=min(max_time, remaining), check=True)

    while True:
        try:
            adb("wait-for-usb-device", max_time=seconds)
            state = adb("shell", "getprop ro.product.model; getprop sys.boot_completed",
                        max_time=5).stdout.splitlines()
            if state and state[0].strip() not in (b"", b"OPD2515"):
                raise ValueError("unexpected model on selected USB serial")
            if state == [b"OPD2515", b"1"]:
                return
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            pass  # Booting or briefly detached. Never retry a mounted inspection.
        remaining = end - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("USB wait expired without a booted OPD2515")
        time.sleep(min(2, remaining))


def inspect(device, plan, sizes):
    COLOR["require_coloros"](device)
    COLOR["root_partition_uuid"](device)
    result = device.text(probe(plan))
    if re.fullmatch(r"(?:missing|modified|occupied) [a-zA-Z0-9._/-]+", result):
        raise ValueError(result)
    match = re.fullmatch(r"([0-9]+)\n([0-9]+)\nUNMOUNTED", result)
    if not match:
        raise ValueError("incomplete storage, firmware, root identity or unmount checks")
    free = dict(zip(("esp", "root"), (int(n) * 1024 for n in match.groups())))
    for key, size in sizes.items():
        if free[key] < size:
            raise ValueError(f"{key} has less space than the payload alone")
    return free


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--candidate", type=int, required=True, choices=sorted(PLANS))
    parser.add_argument("--serial", help="opt into a read-only ColorOS check on this tablet")
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--wait-usb", type=int, metavar="SECONDS",
                        help="wait once for the selected USB tablet to finish booting ColorOS")
    args = parser.parse_args()
    if args.wait_usb is not None and (not args.serial or args.wait_usb <= 0):
        parser.error("--wait-usb needs --serial and a positive timeout")
    try:
        plan, sizes = verify_delta(args.directory, args.candidate)
        print(f"Verified {len(plan['files'])} files, #{plan['from']} to #{plan['to']}. Payload bytes {sizes}")
        if args.serial:
            device = COLOR["Device"](args.adb, args.serial)
            if args.wait_usb:
                print(f"Waiting up to {args.wait_usb} seconds for the selected USB tablet", flush=True)
                wait_for_usb(device, args.wait_usb)
            free = inspect(device, plan, sizes)
            print(f"Read-only checks passed and volumes unmounted. Available bytes {free}")
    except subprocess.SubprocessError:
        parser.error("ColorOS ADB query failed")
    except (OSError, ValueError) as error:
        parser.error(str(error))
