#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise same-run pairing without a kernel build, network or rootfs image."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

scripts = Path(__file__).resolve().parents[1] / "scripts"
ci = runpy.run_path(str(scripts / "stage-armada-ci-locks.py"))
fetch = runpy.run_path(str(scripts / "fetch-opd2515-release-assets.py"))["fetch"]
stage = ci["stage"]
build, assets = ci["BUILD"], ci["ASSETS"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


class CandidateLocks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.boot = self.root / "boot"
        self.output = self.root / "output"
        self.lock = ci["build_lock"]()
        self.lock["boot"]["native_multi_dtb_sha256"] = digest(b"NativeMulti.dtb")
        override = patch.dict(stage.__globals__, build_lock=lambda: self.lock)
        override.start()
        self.addCleanup(override.stop)
        stage(self.boot)
        for name in ci["NAMES"]:
            (self.boot / name).write_bytes(name.encode("ascii"))
        self.index = self.boot / "SHA256SUMS"
        self.seal()

    def seal(self):
        rows = [f"{digest(p.read_bytes())}  {p.name}\n"
                for p in sorted(self.boot.iterdir()) if p != self.index]
        self.index.write_bytes("".join(rows).encode())

    def pair(self):
        stage(self.output, self.boot, digest(self.index.read_bytes()), "123", "1" * 40)

    def test_paired_download_is_local_only(self):
        self.pair()
        self.assertEqual((self.output / build).read_bytes(), (self.boot / build).read_bytes())
        path = self.output / assets
        actual = json.loads(path.read_bytes())
        self.assertEqual(set(actual["files"]), ci["NAMES"])
        self.assertEqual(actual["actions_run"], 123)
        self.assertEqual(actual["boot_index_sha256"], digest(self.index.read_bytes()))
        fetch(self.boot, True, manifest=path)
        with self.assertRaisesRegex(ValueError, "AssetsDirectory"):
            fetch(self.boot, False, manifest=path)
        with self.assertRaises(FileExistsError):
            self.pair()

    def test_other_kernel_even_if_rehashed(self):
        (self.boot / build).write_bytes(b"{}")
        self.seal()
        with self.assertRaisesRegex(ValueError, "kernel"):
            self.pair()
        self.assertFalse(self.output.exists())

    def test_template_and_content(self):
        template = self.boot / "NativeMulti.dtb"
        template.write_bytes(b"other board")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.pair()
        self.seal()
        with self.assertRaisesRegex(ValueError, "template"):
            self.pair()

    def test_index_binding_and_exact_set(self):
        with self.assertRaisesRegex(ValueError, "index differs"):
            stage(self.output, self.boot, "a" * 64, "123", "1" * 40)
        data = self.index.read_bytes()
        self.index.write_bytes(data + data)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.pair()
        self.index.write_bytes(data.split(b"\n", 1)[1])
        with self.assertRaisesRegex(ValueError, "missing file"):
            self.pair()
        (self.boot / "Radio-private").write_bytes(b"fixture")
        with self.assertRaisesRegex(ValueError, "unexpected boot"):
            self.pair()
        self.assertFalse(self.output.exists())

    def test_unbound_run(self):
        with self.assertRaises(ValueError):
            stage(self.output, self.boot, digest(self.index.read_bytes()))
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
