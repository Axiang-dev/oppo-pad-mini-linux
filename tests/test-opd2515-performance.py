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
        for name in ("usr/lib/os-release", "usr/bin/kdialog", *stage.__globals__["INPUTS"]):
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


class DesktopPower(unittest.TestCase):
    def setUp(self):
        self.menu = runpy.run_path(str(assets / "opd2515-power.py"))["main"]
        self.status = dict(profile="Balanced", gpu_level="auto", gpu_auto_min="195",
                           gpu_auto_max="1225", cpu_caps="{'policy0': 3321600, 'policy6': 3436800}")
        self.calls = []

    def exercise(self, choice, cancel=False, decline=False):
        def power(*args):
            self.calls.append(args)
            if args[0] == "profile":
                self.status["profile"] = args[1]
            if args[0] == "gpu-auto":
                self.status["gpu_level"] = "auto"

        def dialog(*args):
            from types import SimpleNamespace
            if "--menu" in args:
                self.assertEqual("gpu-auto" in args, self.status["gpu_level"] == "manual")
                return SimpleNamespace(returncode=int(cancel), stdout=choice)
            return SimpleNamespace(returncode=int(decline))

        def number(path):
            if path.name == "min_freq":
                return 195000000
            return {"policy0": 3321600, "policy6": 3436800, "3d00000.gpu": 1225000000}[path.parent.name]

        with patch.dict(self.menu.__globals__, power=power, read_status=lambda: self.status,
                        dialog=dialog, number=number):
            self.menu()

    def test_keep_gpu_manual_until_explicit_auto(self):
        self.status.update(gpu_level="manual", manual_gpu_clock="589")
        self.exercise("Eco")
        self.assertEqual(self.calls, [("profile", "Eco")])
        self.exercise("gpu-auto")
        self.assertEqual(self.calls[-1], ("gpu-auto",))

    def test_cancel_decline_and_invalid_selection(self):
        self.exercise("Balanced", cancel=True)
        self.exercise("Performance", decline=True)
        with self.assertRaises(ValueError):
            self.exercise("gpu-auto")
        self.assertEqual(self.calls, [])
        self.exercise("Performance")
        self.assertEqual(self.calls, [("profile", "Performance")])

    def test_refuse_suspend_and_unconfirmed_change(self):
        g = self.menu.__globals__
        with patch.dict(g, power=lambda *_: "suspended=True"):
            with self.assertRaises(ValueError):
                g["read_status"]()
        self.status["cpu_caps"] = "{}"
        with self.assertRaises(ValueError):
            self.exercise("Eco")
        self.assertFalse(self.calls)


if __name__ == "__main__":
    unittest.main()
