#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Package the OPD2515 ARM64 Image and its matching BDS EFI loader."""

import argparse
import hashlib
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zlib


HERE = Path(__file__).resolve().parent
DEFAULT_ENTRY = "NativeGh184Runtime"
PAGE = 4096


def package(kernel, headers, output, entry=DEFAULT_ENTRY):
    if not re.fullmatch(r"Native[A-Za-z0-9]{1,32}", entry):
        raise ValueError("Expected a Native EFI entry name")
    payload_name = f"{entry}.img"
    loader_name = f"{entry}.efi"
    payload_path = rf"\\EFI\\Armada\\{payload_name}"
    payload = kernel.read_bytes()
    if len(payload) < 64 or payload[56:60] != b"ARMd":
        raise ValueError("Expected an ARM64 Linux Image")
    load_offset, memory_size, flags = struct.unpack_from("<QQQ", payload, 8)
    if load_offset or flags & 1 or not len(payload) <= memory_size <= 512 * 1024**2:
        raise ValueError("Kernel layout does not match the OPD2515 EFI loader")

    header = bytearray(PAGE)
    struct.pack_into("<8sIII", header, 0, b"ANDROID!", len(payload), 0, 0)
    struct.pack_into("<I", header, 20, 1584)
    struct.pack_into("<I", header, 40, 4)
    crc = zlib.crc32(payload)
    with tempfile.TemporaryDirectory(prefix=".opd2515-efi-", dir=output.parent) as work:
        temporary = Path(work)
        loader = temporary / loader_name
        target = ["clang", "--target=aarch64-pc-windows-msvc"]
        loader_obj = temporary / "loader.obj"
        entry_obj = temporary / "entry.obj"
        subprocess.run(
            [*target, "-c", HERE / "entry.S", "-o", entry_obj], check=True
        )
        subprocess.run(
            [
                *target, "-ffreestanding", "-fshort-wchar", "-fno-stack-protector",
                "-O2", "-Wall", "-Wextra", f"-DOPD2515_PAYLOAD_CRC=0x{crc:08x}",
                f'-DOPD2515_PAYLOAD_PATH=L"{payload_path}"',
                f"-I{headers}", f"-I{headers / 'AArch64'}", f"-I{HERE}",
                "-c", HERE / "loader.c", "-o", loader_obj,
            ],
            check=True,
        )
        subprocess.run(
            [
                "lld-link", "/subsystem:efi_application", "/entry:efi_main",
                "/nodefaultlib", "/machine:arm64", f"/out:{loader}", loader_obj, entry_obj,
            ],
            check=True,
        )
        efi = loader.read_bytes()
        pe_offset = struct.unpack_from("<I", efi, 0x3C)[0]
        expected_path = (rf"\EFI\Armada\{payload_name}" + "\0").encode("utf-16le")
        if efi[pe_offset:pe_offset + 6] != b"PE\0\0\x64\xaa" or expected_path not in efi:
            raise ValueError("EFI architecture or image path mismatch")
        output.mkdir(mode=0o700)
        files = {loader_name: efi, payload_name: header + payload + bytes(-len(payload) % PAGE)}
        for name, data in files.items():
            (output / name).write_bytes(data)
        (output / "SHA256SUMS").write_text(
            "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items()),
            encoding="ascii",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("edk2_include", type=Path, help="EDK II MdePkg/Include")
    parser.add_argument("output", type=Path, help="A new output directory")
    parser.add_argument("--entry-name", default=DEFAULT_ENTRY, help="Build a separate BDS entry for testing")
    args = parser.parse_args()
    try:
        package(args.image.resolve(strict=True), args.edk2_include.resolve(strict=True), args.output.absolute(), args.entry_name)
    except (OSError, ValueError, subprocess.CalledProcessError) as failure:
        parser.exit(1, f"{failure}\n")


if __name__ == "__main__":
    main()
