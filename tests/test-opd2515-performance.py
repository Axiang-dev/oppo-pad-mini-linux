#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the offline rootfs installer. No sysfs or live D-Bus writes."""
import hashlib
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
stage = runpy.run_path(str(ROOT / "armada/stage-opd2515-performance.py"))["stage"]
assets = ROOT / "armada/device-config"


class PerformanceImage(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.devices = self.root / "usr/share/steamos-manager/devices"
        self.devices.mkdir(parents=True)
        self.target = self.devices / "sm8845.toml"
        for name in ("usr/lib/os-release", *stage.__globals__["INPUTS"]):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"ID=armada\n" if name.endswith("os-release") else b"fixture")
        for name in stage.__globals__["FILES"]:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        pins = {k: hashlib.sha256(b"fixture").hexdigest() for k in stage.__globals__["INPUTS"]}
        mock = patch.dict(stage.__globals__, INPUTS=pins)
        mock.start()
        self.addCleanup(mock.stop)

    def test_precise_match_and_reuse(self):
        user = self.root / "etc/armada/power-profiles.conf"
        user.parent.mkdir(exist_ok=True)
        user.write_bytes(b"owner settings")
        stage(self.root)
        data = tomllib.loads(self.target.read_text())
        self.assertEqual(set(data), {"device", "cpu_scaling"})
        self.assertEqual(data["cpu_scaling"], {"driver": "none"})
        self.assertEqual([d["dt"]["compatible"] for d in data["device"]], ["oppo,opd2515"])
        self.assertEqual(data["device"][0]["variant"], "OPD2515")
        inode = self.target.stat().st_ino
        stage(self.root)
        self.assertEqual(self.target.stat().st_ino, inode)
        self.assertEqual(user.read_bytes(), b"owner settings")

    def test_reject_conflicts(self):
        with self.assertRaises(ValueError):
            stage(Path("/"))
        self.target.write_text("custom")
        with self.assertRaises(ValueError):
            stage(self.root)
        self.assertEqual(self.target.read_text(), "custom")
        self.target.unlink()
        self.target.symlink_to(self.root / "absent")
        with self.assertRaises(ValueError):
            stage(self.root)
        self.target.unlink()
        duplicate = self.devices / "other.toml"
        duplicate.write_bytes((assets / "sm8845.toml").read_bytes())
        with self.assertRaises(ValueError):
            stage(self.root)
        duplicate.unlink()
        (self.root / "usr/bin/armada-power").write_bytes(b"drift")
        with self.assertRaises(ValueError):
            stage(self.root)
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
