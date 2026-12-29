#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Inspect native lab images for EFI Stub handoff constraints. Never produce an ESP or a boot entry."""

import argparse
import hashlib
from pathlib import Path
import re
import runpy
import struct
import subprocess
import tarfile
import zlib

HERE = Path(__file__).resolve().parent
LAB = runpy.run_path(str(HERE / "stage-armada-efi-lab.py"))
READER = HERE.parent / "armada/early-boot/sources/bin/read-armada-root-config"
BOARD = LAB["SPLIT_BOARD"]
RAMDISKS = {
    200: "17033918a0ad8e70d91e6b6dd12ce0e916621f09d2101c70b878cf5bec268715",
    199: "d3c662fc79a5e41043cbe0a104a77cd987475bec2d6e73645502818cd5617d3f",
    198: "3d3c332e8e4e2d964245eb81cbe335c2a1eda8ef25d85c15e0b946e86911849c",
    196: "f8eb8c59be843bf33001bc520ca0a4aff052dd8805c59ab8f55b1f9f30e90c24",
    197: "c0096481c5640c5f362766e703b93216bba4b9f40939d511f81baa1d13a952e8",
}
PAGE = 4096


def digest(data):
    return hashlib.sha256(data).hexdigest()


def local(path):
    if not path.is_file() or path.absolute() != path.resolve():
        raise ValueError(f"missing or linked input {path.name}")
    return path


def unwrap(image):
    """The lab .img includes a v4 boot header and page padding outside the PE."""
    if len(image) < PAGE + 256 or image[:8] != b"ANDROID!":
        raise ValueError("expected an Android v4 wrapper")
    size, ramdisk = struct.unpack_from("<II", image, 8)
    if (struct.unpack_from("<I", image, 40)[0] != 4 or ramdisk or size < 256 or
            len(image) != PAGE + size + (-size % PAGE) or any(image[PAGE + size:])):
        raise ValueError("unexpected wrapper layout")
    kernel = image[PAGE:PAGE + size]
    return check_pe(kernel)


def check_pe(kernel):
    size = len(kernel)
    if size < 256:
        raise ValueError("short ARM64 Image")
    pe = struct.unpack_from("<I", kernel, 60)[0]
    if (kernel[:2] != b"MZ" or kernel[56:60] != b"ARMd" or pe < 64 or
            pe + 24 + 70 > size or kernel[pe:pe + 6] != b"PE\0\0\x64\xaa"):
        raise ValueError("missing ARM64 EFI Stub")
    opt = pe + 24
    if (struct.unpack_from("<H", kernel, opt)[0] != 0x20b or
            struct.unpack_from("<H", kernel, opt + 68)[0] != 10 or
            not 0 < struct.unpack_from("<I", kernel, opt + 16)[0] < size):
        raise ValueError("invalid EFI application header")
    return kernel


def embedded_config(kernel):
    start = kernel.index(b"IKCFG_ST") + 8
    end = kernel.index(b"IKCFG_ED", start)
    config = zlib.decompress(kernel[start:end], wbits=31).decode().splitlines()
    return start, config


def inspect_kernel(kernel, board, candidate=196):
    # Only called after checking the entire pinned native image.
    if kernel.count(board) != 1:
        raise ValueError("wrong built-in DTB")
    start, config = embedded_config(kernel)
    for option in ("EFI_STUB", "ARM64_BUILTIN_FDT", "CMDLINE_FORCE", "BLK_DEV_INITRD"):
        if f"CONFIG_{option}=y" not in config:
            raise ValueError(f"unexpected {option} setting")
    for match in re.finditer(b"\x1f\x8b\x08", kernel):
        if match.start() == start:
            continue
        data = zlib.decompress(kernel[match.start():], wbits=31)
        if digest(data) == RAMDISKS[candidate] and READER.read_bytes() in data:
            return next(line for line in config if line.startswith("CONFIG_CMDLINE="))
    raise ValueError("missing matching built-in initramfs or root reader")


def check_layout(dtb):
    # The pinned trees use two address and two size cells. Never fill the RAM
    # placeholder with a static guess or silently shrink the GPU reservation.
    def region(path):
        reg = subprocess.check_output(["fdtget", "-tx", dtb, path, "reg"])
        ahi, alo, shi, slo = (int(cell, 16) for cell in reg.split())
        return ahi << 32 | alo, shi << 32 | slo

    if region("/memory@a0000000") != (0xa0000000, 0):
        raise ValueError("RAM layout changed, review the handoff before proceeding")
    start, size = region("/reserved-memory/firmware-hold@8aa00000")
    gpu, length = region("/reserved-memory/gpu-microcode@9959a000")
    if (start, gpu, length) != (0x8aa00000, 0x9959a000, 8192) or start + size not in (gpu, gpu + length):
        raise ValueError("unexpected firmware and GPU reservations")
    return start + size - gpu


def radio_target(source):
    name = source.removeprefix("Radio-")
    folder = "qcom/opd2515" if name == "qupv3fw.elf" else "qca"
    return f"lib/firmware/{folder}/{name}"


def radio_initrd(files):
    """Mirror radio-initrd.h and radio-newc.h for the separate initrd experiment."""
    archive = bytearray()
    dirs = ["lib", "lib/firmware", "lib/firmware/qcom", "lib/firmware/qcom/opd2515", "lib/firmware/qca"]
    entries = [(path, 0o40755, b"") for path in dirs]
    for source, (minimum, maximum) in LAB["RADIO"].items():
        if source not in files or not minimum <= len(files[source]) <= maximum:
            raise ValueError(f"invalid firmware size for {source}")
        entries.append((radio_target(source), 0o100644, files[source]))
    entries.append(("TRAILER!!!", 0, b""))
    for index, (name, mode, data) in enumerate(entries, start=1):
        fields = (index, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name) + 1, 0)
        archive.extend(("070701" + "".join(f"{n:08x}" for n in fields) + name + "\0").encode("ascii"))
        archive.extend(bytes(-len(archive) % 4))
        archive.extend(data)
        archive.extend(bytes(-len(archive) % 4))
    return archive


def inspect_package(package):
    """Use only an existing private package. Keep UUIDs and radio contents local."""
    cfg = local(package / "ArmadaRoot.cfg")
    partition = local(package / "armada-root-partuuid")
    script = 'bb=command\n. "$1"\nread_armada_root_config "$2" && [ "$armada_partuuid" = "$(cat "$3")" ]'
    if subprocess.run(["sh", "-c", script, "sh", READER, cfg, partition]).returncode:
        raise ValueError("invalid ArmadaRoot.cfg or mismatched partition")
    files = {}
    for source, (_, maximum) in LAB["RADIO"].items():
        path = local(package / source)
        if path.stat().st_size > maximum:
            raise ValueError(f"oversized {source}")
        files[source] = path.read_bytes()
    # Compare against the copies actually destined for /usr/lib/firmware.
    expected = {"usr/" + radio_target(source): data for source, data in files.items()}
    seen = set()
    with tarfile.open(local(package / "opd2515-device-addon.tar.gz"), "r|gz") as overlay:
        for item in overlay:
            if item.name in expected:
                data = expected[item.name]
                if (item.name in seen or not item.isfile() or item.size != len(data)
                        or overlay.extractfile(item).read() != data):
                    raise ValueError("radio copies disagree with system overlay")
                seen.add(item.name)
    if seen != set(expected):
        raise ValueError("system overlay missing radio files")
    return radio_initrd(files)


def inspect(native, prepared, board, package=None, candidate=196):
    menu = local(prepared / LAB["BOARD"])
    pins = LAB["menu_pins"](195 if candidate == 196 and digest(menu.read_bytes()) != BOARD else candidate)
    for base, pins in ((native, LAB["BASE"] | LAB["PAIRS"][candidate]), (prepared, pins)):
        for name, sha in pins.items():
            LAB["verify"](local(base / name), sha)
    LAB["verify"](local(board), BOARD)
    if check_layout(board):
        raise ValueError("overlapping GPU reservation in built-in tree")
    overlap = check_layout(menu)
    if overlap:
        print(f"Menu DTB overlaps {overlap} bytes of GPU microcode. Keep it out of direct boot.")
    else:
        print("Menu and kernel use the same board tree with separate GPU microcode.")
    kernel = unwrap((native / f"NativeTest{candidate}.img").read_bytes())
    cmdline = inspect_kernel(kernel, board.read_bytes(), candidate)
    print(f"ARM64 EFI Stub, {len(kernel)} bytes, SHA-256 {digest(kernel)}")
    print(f"Embedded board, initramfs and root reader verified. Forced {cmdline}")
    if package is not None:
        inspect_package(package)
        print("Package root binding format, partition reference and five radio pairs checked.")
        print("Prepared radio initrd in memory only. Target filesystem UUID still needs verification.")
    else:
        print("Private package omitted. Root binding and radio inputs remain unchecked.")
    # setup.c replaces the incoming FDT. opd2515_fdt_memory.h imports only
    # positive RAM ranges and reservations. The EFI Stub's /chosen properties
    # are therefore unavailable to the kernel using its built-in tree.
    print("BLOCKED: both DTBs have zero RAM length. The native loader builds a runtime RAM map.")
    print("The built-in FDT import drops EFI handoff properties. Validate placement, reservations")
    print("and radio initrd delivery before considering a separate EFI Stub entry.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("native", "prepared", "board"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--candidate", type=int, choices=sorted(RAMDISKS), default=196)
    parser.add_argument("--package", type=Path, help="optional private offline installer package")
    try:
        inspect(**vars(parser.parse_args()))
    except (OSError, ValueError, zlib.error, tarfile.TarError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    raise SystemExit(3)  # A completed offline inspection never authorizes a direct boot.
