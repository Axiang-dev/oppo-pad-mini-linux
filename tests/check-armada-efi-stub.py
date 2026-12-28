#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise EFI handoff checks with synthetic images and a private-package fixture."""
import gzip
import io
from pathlib import Path
import runpy
import struct
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
stub = runpy.run_path(str(ROOT / "scripts/inspect-armada-efi-stub.py"))


class StubInputs(unittest.TestCase):
    def test_unwrap(self):
        page = stub["PAGE"]
        wrapper = bytearray(2 * page)
        wrapper[:8] = b"ANDROID!"
        struct.pack_into("<I", wrapper, 8, 1024)
        struct.pack_into("<I", wrapper, 40, 4)
        wrapper[page:page+2] = b"MZ"
        wrapper[page+56:page+60] = b"ARMd"
        struct.pack_into("<I", wrapper, page+60, 64)
        wrapper[page+64:page+70] = b"PE\0\0\x64\xaa"
        struct.pack_into("<H", wrapper, page+88, 0x20b)
        struct.pack_into("<I", wrapper, page+104, 512)
        struct.pack_into("<H", wrapper, page+156, 10)
        unwrap = stub["unwrap"]
        self.assertEqual(unwrap(wrapper), wrapper[page:page+1024])
        for offset in (0, 10, 12, 40, page, page+56, page+60, page+68, page+88, page+156, -1):
            damaged = bytearray(wrapper)
            damaged[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                unwrap(damaged)

    def test_embedded_inputs(self):
        board = b"synthetic DTB"
        ramdisk = stub["READER"].read_bytes()
        config = (b"CONFIG_EFI_STUB=y\nCONFIG_ARM64_BUILTIN_FDT=y\nCONFIG_CMDLINE_FORCE=y\n"
                  b"CONFIG_BLK_DEV_INITRD=y\nCONFIG_CMDLINE=fixture\n")
        kernel = board + b"IKCFG_ST" + gzip.compress(config) + b"IKCFG_ED"
        with patch.dict(stub["RAMDISKS"], {196: stub["digest"](ramdisk)}):
            with self.assertRaises(ValueError):
                stub["inspect_kernel"](kernel + gzip.compress(ramdisk), board, candidate=197)
            self.assertEqual(stub["inspect_kernel"](kernel + gzip.compress(ramdisk), board),
                             "CONFIG_CMDLINE=fixture")
            with self.assertRaises(ValueError):
                stub["inspect_kernel"](kernel + gzip.compress(b"wrong"), board)
            with self.assertRaises(ValueError):
                stub["inspect_kernel"](kernel + gzip.compress(ramdisk), b"wrong board")

    def test_reservations(self):
        def check(memory_length, reserved_length):
            values = [f"0 a0000000 0 {memory_length}", f"0 8aa00000 0 {reserved_length}", "0 9959a000 0 2000"]
            with patch("subprocess.check_output", side_effect=values):
                return stub["check_layout"](Path("board.dtb"))

        self.assertEqual(check("0", "eb9a000"), 0)
        self.assertEqual(check("0", "eb9c000"), 8192)
        with self.assertRaises(ValueError):
            check("1000", "eb9a000")
        with self.assertRaises(ValueError):
            check("0", "eb99000")

    def test_package(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            part = "12345678-1234-1234-1234-123456789abc"
            fs = "abcdefab-cdef-abcd-efab-cdefabcdefab"
            cfg = root / "ArmadaRoot.cfg"
            cfg.write_bytes(f"OPD2515_ARMADA_ROOT_V1\nPARTUUID={part}\nROOTUUID={fs}\n".encode())
            (root / "armada-root-partuuid").write_bytes((part + "\n").encode())
            sources = stub["LAB"]["RADIO"]
            files = {name: bytes([i]) * low for i, (name, (low, _)) in enumerate(sources.items(), 1)}
            header = (ROOT / "armada/early-boot/efi/radio-initrd.h").read_text()
            with tarfile.open(root / "opd2515-device-addon.tar.gz", "w:gz") as overlay:
                for source, data in files.items():
                    target = stub["radio_target"](source)
                    self.assertIn(f'{source}", "{target}"', header)
                    (root / source).write_bytes(data)
                    item = tarfile.TarInfo("usr/" + target)
                    item.size = len(data)
                    overlay.addfile(item, io.BytesIO(data))
            inspect = stub["inspect_package"]
            before = set(root.iterdir())
            archive = inspect(root)
            self.assertEqual(before, set(root.iterdir()))
            for name, data in files.items():
                unpacked = subprocess.check_output(
                    ["cpio", "-i", "--quiet", "--to-stdout", stub["radio_target"](name)], input=archive)
                self.assertEqual(unpacked, data)
                with self.assertRaises(ValueError):
                    stub["radio_initrd"](dict(files, **{name: bytes(sources[name][1] + 1)}))
                with self.assertRaises(ValueError):
                    stub["radio_initrd"]({k: v for k, v in files.items() if k != name})
            one = root / "Radio-ornnv10.bin"
            one.write_bytes(b"x")
            with self.assertRaises(ValueError):
                inspect(root)
            one.write_bytes(files[one.name])
            (root / "armada-root-partuuid").write_bytes((fs + "\n").encode())
            with self.assertRaises(ValueError):
                inspect(root)


if __name__ == "__main__":
    unittest.main()
