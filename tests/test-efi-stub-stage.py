#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""No hardware, actual boot loader or personal inputs are used."""
import gzip
import io
import json
from pathlib import Path
import runpy
import struct
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/stage-armada-efi-stub.py"))
stub = ns["STUB"]
stage = ns["stage"]
release = json.loads(ns["PIN"].read_bytes())["release"] + "-efilab"
digest = ns["digest"]


def archive(path, files, mode):
    with tarfile.open(path, mode) as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))


def image():
    pe = bytearray(1024)
    pe[:2] = b"MZ"
    pe[56:60] = b"ARMd"
    struct.pack_into("<I", pe, 60, 64)
    pe[64:70] = b"PE\0\0\x64\xaa"
    struct.pack_into("<H", pe, 88, 0x20b)
    struct.pack_into("<I", pe, 104, 512)
    struct.pack_into("<H", pe, 156, 10)
    cfg = b"""CONFIG_EFI=y
CONFIG_EFI_STUB=y
CONFIG_EFI_PARAMS_FROM_FDT=y
CONFIG_BLK_DEV_INITRD=y
CONFIG_CMDLINE_FORCE=y
CONFIG_CMDLINE="rdinit=/init psi=1 efi=noruntime,novamap"
CONFIG_OPD2515_ICC_BOOT_QUIRKS=y
CONFIG_EXTRA_FIRMWARE=""
CONFIG_INITRAMFS_SOURCE=""
# CONFIG_PSTORE_RAM is not set
# CONFIG_ARM64_BUILTIN_FDT is not set
# CONFIG_INITRAMFS_FORCE is not set
"""
    return pe + b"Linux version " + release.encode() + b" " + b"IKCFG_ST" + gzip.compress(cfg) + b"IKCFG_ED"


class Stage(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.out = self.root / "output"
        self.result = self.root / "result"
        self.result.mkdir()
        (self.result / "kernel.json").write_bytes(ns["PIN"].read_bytes())
        (self.result / "linux.efi").write_bytes(image())
        (self.result / "speaker-calibration-runtime").write_bytes(b"1\n")
        (self.result / "board.dtb").write_bytes(b"fixture")
        tag = b"vermagic=" + release.encode() + b" test\0"
        prefix = "lib/modules/" + release + "/"
        files = {prefix + name: b"test" for name in ("modules.dep.bin", "modules.alias.bin", "modules.builtin")}
        files[prefix + "kernel/test.ko"] = tag
        archive(self.result / ns["MODULES"], files, "w:xz")
        base = self.root / "initramfs"
        files = {"bin/read-armada-root-config": stub["READER"].read_bytes(),
                 "bin/boot-armada": b"armada_uuid=\narmada_partuuid=\n", "bin/armada-mesa": b"test",
                 "bin/early-firmware.paths": b"test", "modules/armada/uinput.ko": tag,
                 "modules/opd2515-speaker-id.ko": tag, "init": b"diagnostic_console=0\n",
                 "speaker-root/usr/lib/opd2515/speaker-assets/require-local-calibration": b""}
        for name, data in files.items():
            (base / name).parent.mkdir(parents=True, exist_ok=True)
            (base / name).write_bytes(data)
        cpio = subprocess.check_output(["cpio", "--quiet", "-o", "-H", "newc"], cwd=base,
                                       input=("\n".join(files) + "\n").encode())
        (self.result / "base.cpio").write_bytes(cpio)
        radio = {name: bytes([i]) * size for i, (name, (size, _)) in enumerate(stub["LAB"]["RADIO"].items(), 1)}
        self.radio = stub["radio_initrd"](radio)
        self.radio.extend(bytes(-len(self.radio) % 512))
        for mapping, changes in (
            (stub, {"BOARD": digest(b"fixture"), "check_layout": lambda path: 0,
                    "inspect_package": lambda path: bytearray(self.radio)}),
            (ns["LAB"], {"menu_pins": lambda number: {}}),
        ):
            mock = patch.dict(mapping, changes)
            mock.start()
            self.addCleanup(mock.stop)

    def seal(self):
        data = "".join(f"{digest((self.result / name).read_bytes())}  {name}\n"
                       for name in sorted(ns["EXPECTED"])).encode()
        (self.result / "SHA256SUMS").write_bytes(data)
        return digest(data)

    def test_complete(self):
        index = self.seal()
        stage(self.result, index, self.root, self.root, self.out)
        self.assertEqual(self.out.stat().st_mode & 0o777, 0o700)
        self.assertFalse(list(self.out.rglob("*.conf")))
        self.assertEqual((self.out / "initrd.cpio").read_bytes(),
                         self.radio + (self.result / "base.cpio").read_bytes())
        for directive in ("linux", "devicetree", "initrd"):
            self.assertIn(f"{directive} /EFI/ArmadaLab/".encode(), ns["ENTRY"])
        with self.assertRaises(ValueError):
            stage(self.result, index, self.root, self.root, self.out)

    def test_wrong_abi(self):
        for check, obj in (("check_base", self.result / "base.cpio"),
                           ("check_modules", self.result / ns["MODULES"]), ("check_image", image())):
            with self.subTest(check), self.assertRaises(ValueError):
                ns[check](obj, release.removesuffix("-efilab"))

    def test_wrong_index_and_mixed_result(self):
        index = self.seal()
        with self.assertRaises(ValueError):
            stage(self.result, "0" * 64, self.root, self.root, self.out)
        (self.result / "kernel.json").write_bytes(b"{}")
        for value in (index, self.seal()):
            with self.assertRaises(ValueError):
                stage(self.result, value, self.root, self.root, self.out)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
