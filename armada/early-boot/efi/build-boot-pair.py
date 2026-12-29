#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Package the OPD2515 ARM64 Image and its matching BDS EFI loader."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zlib


HERE = Path(__file__).resolve().parent
DEFAULT_ENTRY = "NativeGh184Runtime"
PAGE = 4096
BASE_RAM_TABLE_OFFSET = 0xE20
RADIO_ENTRIES = {"NativeArmadaRadio", "NativeArmadaLocal", "NativeArmadaMaint",
                 "NativeDesk198", "NativeMesa198", "NativeMesa199"}
RADIO_DTB = "NativeRadio.dtb"


def radio_dtb(template, temporary):
    lock = json.loads((HERE.parent.parent / "opd2515-build.lock.json").read_bytes())
    original = template.read_bytes()
    if hashlib.sha256(original).hexdigest() != lock["boot"]["native_multi_dtb_sha256"]:
        raise ValueError("Radio DTB requires the verified NativeMulti.dtb template")
    ram_table = original[BASE_RAM_TABLE_OFFSET:BASE_RAM_TABLE_OFFSET + 32 * 16]
    dtb = temporary / RADIO_DTB
    dtb.write_bytes(original)
    markers = {
        "INITRD_START": (0xE0145217, 0x98CB4211),
        "INITRD_END": (0xE0245271, 0x9BC82422),
    }
    for field, marker in markers.items():
        name = "linux," + field.lower().replace("_", "-")
        subprocess.run(["fdtput", "-t", "x", dtb, "/chosen", name, *[f"{cell:x}" for cell in marker]], check=True)
    data = dtb.read_bytes()
    if struct.unpack_from(">II", data) != (0xD00DFEED, len(data)) or len(data) > 2 * 1024**2:
        raise ValueError("Invalid radio DTB length")
    anchors = {"RAM_OFFSET": ram_table, **{field: struct.pack(">II", *cells) for field, cells in markers.items()}}
    defines = [
        "-DOPD2515_RADIO_INITRD=1",
        r'-DOPD2515_DTB_PATH=L"\\EFI\\Armada\\NativeRadio.dtb"',
        f"-DOPD2515_DTB_BYTES={len(data)}",
        f"-DOPD2515_DTB_CRC=0x{zlib.crc32(data):08x}",
    ]
    for field, anchor in anchors.items():
        offset = data.find(anchor)
        if offset < 0 or data.find(anchor, offset + 1) >= 0 or offset % 4:
            raise ValueError(f"DTB does not contain a unique, aligned {field} field")
        if field == "RAM_OFFSET" and offset != BASE_RAM_TABLE_OFFSET:
            raise ValueError("DTB changed the placement of the audited RAM table")
        defines.append(f"-DOPD2515_DTB_{field}={offset}")
    return data, defines


def package(kernel, headers, output, entry=DEFAULT_ENTRY, radio_template=None):
    if not re.fullmatch(r"Native[A-Za-z0-9]{1,32}", entry):
        raise ValueError("Expected a Native EFI entry name")
    # Lab kernels share the verified radio DTB and device-local firmware.
    # A renamed loader would still contain the old payload path and CRC.
    test_entry = re.fullmatch(r"NativeTest[1-9][0-9]{0,8}", entry)
    if entry.startswith("NativeTest") and not test_entry:
        raise ValueError("Expected NativeTest followed by a positive build number")
    needs_radio = entry in RADIO_ENTRIES or bool(test_entry)
    if needs_radio != (radio_template is not None):
        raise ValueError("The radio firmware variant requires --radio-dtb-template")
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
        dtb_bytes, extra_defines = radio_dtb(radio_template, temporary) if radio_template else (None, [])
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
                *extra_defines,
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
        files = {loader_name: efi, payload_name: header + payload + bytes(-len(payload) % PAGE)}
        if dtb_bytes is not None:
            if (r"\EFI\Armada\NativeRadio.dtb" + "\0").encode("utf-16le") not in efi:
                raise ValueError("Radio EFI entry is missing its DTB path")
            files[RADIO_DTB] = dtb_bytes
        output.mkdir(mode=0o700)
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
    parser.add_argument("--radio-dtb-template", type=Path, help="Verified NativeMulti.dtb for the radio initrd entry")
    args = parser.parse_args()
    try:
        package(args.image.resolve(strict=True), args.edk2_include.resolve(strict=True),
                args.output.absolute(), args.entry_name, args.radio_dtb_template)
    except (OSError, ValueError, subprocess.CalledProcessError) as failure:
        parser.exit(1, f"{failure}\n")


if __name__ == "__main__":
    main()
