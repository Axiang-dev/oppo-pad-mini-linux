#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Inspect or grow the running OPD2515 Armada root filesystem in place."""

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import stat
import subprocess
import sys

DEVICE = Path("/dev/sda17")
SYS = Path("/sys/class/block/sda17")
GIB = 1 << 30
ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}


@dataclass(frozen=True)
class Root:
    identity: str
    block_size: int
    size: int
    capacity: int


def inspect():
    if b"oppo,opd2515" not in Path("/sys/firmware/devicetree/base/compatible").read_bytes().split(b"\0"):
        raise ValueError("需要在 OPD2515 平板上运行。")
    if 'ID=armada' not in Path("/usr/lib/os-release").read_text().replace('"', '').splitlines():
        raise ValueError("当前系统不是 ArmadaOS。")
    info = DEVICE.stat()
    number = f"{os.major(info.st_rdev)}:{os.minor(info.st_rdev)}"
    uevent = dict(line.split("=", 1) for line in (SYS / "uevent").read_text().splitlines() if "=" in line)
    if (not stat.S_ISBLK(info.st_mode) or DEVICE.is_symlink() or
            info.st_rdev != Path("/").stat().st_dev or (SYS / "dev").read_text().strip() != number or
            uevent.get("PARTNAME") != "armada-root"):
        raise ValueError("当前根目录与预期的 armada-root 分区不符。")
    mounts = [row.split() for row in Path("/proc/self/mountinfo").read_text().splitlines()]
    roots = [row for row in mounts if row[4] == "/"]
    if (len(roots) != 1 or roots[0][2:4] != [number, "/"] or
            "rw" not in roots[0][5].split(",") or roots[0][roots[0].index("-") + 1] != "ext4"):
        raise ValueError("需要直接挂载的可写 ext4 根文件系统。")
    capacity = int((SYS / "size").read_text()) * 512
    header = subprocess.check_output(["dumpe2fs", "-h", str(DEVICE)], env=ENV, text=True)
    fields = {k.strip(): v.strip() for k, v in (s.split(":", 1) for s in header.splitlines() if ":" in s)}
    block = int(fields["Block size"])
    size = int(fields["Block count"]) * block
    if (fields["Filesystem volume name"] != "armada-root" or fields["Filesystem state"] != "clean"
            or block != 4096 or not 32 * GIB <= size <= capacity):
        raise ValueError("文件系统标签、状态或容量异常，停止扩容。")
    partuuid = uevent.get("PARTUUID") or subprocess.check_output(
        ["blkid", "-p", "-s", "PART_ENTRY_UUID", "-o", "value", str(DEVICE)], env=ENV, text=True).strip()
    if not partuuid or int(Path("/sys/fs/ext4/sda17/errors_count").read_text()):
        raise ValueError("Missing partition UUID or ext4 errors detected")
    return Root(partuuid + ":" + fields["Filesystem UUID"], block, size, capacity)


def target_bytes(root, choice):
    if choice == "max":
        size = root.capacity // root.block_size * root.block_size
    elif choice.isascii() and choice.isdecimal():
        size = int(choice) * GIB
    else:
        raise ValueError("请填写整数 GiB 或 max。")
    if size < root.size or size > root.capacity:
        raise ValueError("只能扩展到已有分区大小以内，不能缩小。")
    return size


def run(choice, *, first_boot=False):
    before = inspect()
    print(f"armada-root   文件系统 {before.size/GIB:.2f} GiB   分区 {before.capacity/GIB:.2f} GiB")
    if choice is None:
        print("仅查看。扩容时指定 --grow 64 或 --grow max。")
        return
    if first_boot and before.size != 32 * GIB:
        print("Preserving existing filesystem size")
        return
    wanted = target_bytes(before, choice)
    if wanted == before.size:
        print("已达到目标大小。")
        return
    print(f"计划在线扩展 {DEVICE} 的 ext4 到 {wanted/GIB:.2f} GiB。分区边界保持不变。")
    if not first_boot and input("请先备份并接通电源。输入 GROW 继续，其他输入取消：").strip() != "GROW":
        print("已取消。")
        return
    if inspect() != before:
        raise ValueError("设备或容量发生变化，已取消。")
    subprocess.run(["resize2fs", str(DEVICE), str(wanted // before.block_size)], env=ENV, check=True)
    after = inspect()
    if (after.identity, after.capacity, after.size) != (before.identity, before.capacity, wanted):
        raise ValueError("未能确认目标大小，请保留输出并检查文件系统，勿重复操作。")
    print(f"已扩展到 {after.size/GIB:.2f} GiB。")


def first_boot_target(path=Path("/etc/opd2515/first-boot-size")):
    if path.is_symlink() or not path.is_file():
        raise ValueError("缺少首启容量配置，停止扩容。")
    data = path.read_bytes()
    choice = data.rstrip(b"\n").decode("ascii")
    if data != (choice + "\n").encode("ascii") or not (
        choice == "max" or (choice.isdecimal() and 32 <= int(choice) and str(int(choice)) == choice)
    ):
        raise ValueError("首启容量配置无效，停止扩容。")
    return choice


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--first-boot-max", action="store_true", help="Legacy development image")
    modes.add_argument("--first-boot", action="store_true", help="Use the approved installation target")
    modes.add_argument("--grow", metavar="GiB|max")
    options = parser.parse_args()
    if os.geteuid() != 0:
        sys.exit("请在 ArmadaOS 桌面用 sudo python3 -I grow-armada.py 运行。")
    try:
        choice = first_boot_target() if options.first_boot else options.grow
        run("max" if options.first_boot_max else choice, first_boot=options.first_boot_max or options.first_boot)
    except (ValueError, KeyError, OSError, EOFError, subprocess.CalledProcessError) as exc:
        sys.exit(f"停止。{exc}")
