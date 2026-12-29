#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check offline image staging and menu behavior without live sysfs or D-Bus."""
import hashlib
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import tomllib
from types import SimpleNamespace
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
        duplicate = self.devices / "other.toml"
        duplicate.write_bytes((assets / "sm8845.toml").read_bytes())
        with self.assertRaises(ValueError):
            stage(self.root)
        duplicate.unlink()
        (self.root / "usr/bin/armada-power").write_bytes(b"drift")
        with self.assertRaises(ValueError):
            stage(self.root)
        self.assertFalse(self.target.exists())

    def test_reject_redirected_profile(self):
        try:
            self.target.symlink_to(self.root / "absent")
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                self.skipTest("Windows account cannot create symlinks")
            raise
        with self.assertRaises(ValueError):
            stage(self.root)
        self.assertTrue(self.target.is_symlink())
        self.assertFalse((self.root / "absent").exists())

    def test_concurrent_profile_wins_and_staging_file_is_removed(self):
        def race(path, staged):
            path.write_bytes(b"local")
            original(path, staged)

        original = Path.hardlink_to
        with patch.object(Path, "hardlink_to", race), self.assertRaises(FileExistsError):
            stage(self.root)
        self.assertEqual(list(self.devices.iterdir()), [self.target])
        self.assertEqual(self.target.read_bytes(), b"local")


class DesktopPower(unittest.TestCase):
    def setUp(self):
        self.menu = runpy.run_path(str(assets / "opd2515-power.py"))["main"]
        self.status = dict(profile="Balanced", gpu_level="auto", gpu_auto_min="195",
                           gpu_auto_max="1225", cpu_caps="{'policy0': 3321600, 'policy6': 3436800}")
        self.calls = []
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cpu = Path(temp.name)
        self.gpu = self.cpu / "3d00000.gpu"
        self.gpu.mkdir()
        for name, cap in (("policy0", 3321600), ("policy6", 3436800)):
            policy = self.cpu / name
            policy.mkdir()
            (policy / "scaling_max_freq").write_text(str(cap))
            (policy / "scaling_governor").write_text("conservative\n")
        self.set_gpu(195, 1225, "simple_ondemand")
        self.menu.__globals__.update(CPU=self.cpu, GPU=self.gpu, ZH=False)
        self.limits = self.menu.__globals__["limits"]

    def set_gpu(self, low, high, governor):
        (self.gpu / "min_freq").write_text(str(low * 1000000))
        (self.gpu / "max_freq").write_text(str(high * 1000000))
        (self.gpu / "governor").write_text(governor)

    def test_governors_are_visible_even_when_limits_match(self):
        for name in ("policy0", "policy6"):
            (self.cpu / name / "scaling_governor").write_text("schedutil")
        self.assertIn("schedutil / schedutil", self.limits(self.status))
        (self.cpu / "policy6/scaling_governor").write_text("conservative")
        text = self.limits(self.status)
        self.assertIn("schedutil / conservative", text)
        self.assertIn("different governors", text)
        self.assertNotIn("CPU limits differ", text)
        (self.cpu / "policy0/scaling_max_freq").write_text("2016000")
        self.assertIn("CPU limits differ", self.limits(self.status))

    def test_gpu_readback_in_both_modes(self):
        self.assertNotIn("differ", self.limits(self.status))
        self.set_gpu(195, 1225, "userspace")
        self.assertIn("GPU settings differ", self.limits(self.status))
        self.status.update(gpu_level="manual", manual_gpu_clock="589")
        text = self.limits(self.status)
        self.assertIn("195–1225 MHz", text)
        self.assertIn("Requested 589 MHz", text)
        self.set_gpu(589, 589, "simple_ondemand")
        self.assertIn("GPU settings differ", self.limits(self.status))
        self.set_gpu(589, 589, "userspace")
        text = self.limits(self.status)
        self.assertIn("589 MHz", text)
        self.assertNotIn("differ", text)

    def exercise(self, choice, cancel=False, decline=False, on_select=None, on_confirm=None, on_apply=None):
        def power(*args):
            self.calls.append(args)
            if args[0] == "profile":
                self.status["profile"] = args[1]
            if args[0] == "gpu-auto":
                self.status["gpu_level"] = "auto"
            if on_apply:
                on_apply()

        def dialog(*args):
            if "--menu" in args:
                self.assertEqual("gpu-auto" in args, self.status["gpu_level"] == "manual")
                if on_select:
                    on_select()
                return SimpleNamespace(returncode=int(cancel), stdout=choice)
            if "--warningyesno" in args and on_confirm:
                on_confirm()
            return SimpleNamespace(returncode=int(decline))

        with patch.dict(self.menu.__globals__, power=power, read_status=self.status.copy,
                        dialog=dialog):
            self.menu()

    def test_stock_profile_labels_and_order(self):
        g = self.menu.__globals__
        status = "suspended=False\nprofile=Balanced\ngpu_level=auto"
        with patch.dict(g, power=lambda *_: status, profile_labels=lambda: ("Eco", "Balanced", "Performance")):
            self.assertEqual(g["read_status"]()["profile"], "Balanced")
        for labels in (("Performance", "Balanced", "Eco"), ("Low", "Balanced", "Performance"),
                       ("Eco", "Balanced"), ("Eco", "Balanced", "Balanced")):
            with self.subTest(labels=labels), patch.dict(g, power=lambda *_: status,
                                                        profile_labels=lambda: labels):
                with self.assertRaises(ValueError):
                    g["read_status"]()

    def test_recheck_before_applying_and_after_confirmation(self):
        self.exercise("Performance", on_confirm=lambda: self.status.update(profile="Eco"))
        self.exercise("Balanced", on_select=lambda: self.status.update(gpu_level="manual",
                                                                       manual_gpu_clock="589"))
        self.exercise("gpu-auto", on_select=lambda: self.status.update(manual_gpu_clock="660"))
        self.exercise("gpu-auto", on_select=lambda: self.set_gpu(660, 660, "userspace"))
        self.assertFalse(self.calls)
        self.exercise("Balanced", on_select=lambda: self.status.update(temperature="45"))
        self.assertEqual(self.calls, [("profile", "Balanced")])

    def test_gpu_auto_warning_and_manual_readback(self):
        self.status.update(profile="Performance", gpu_level="manual", manual_gpu_clock="589")
        self.exercise("gpu-auto", decline=True)
        self.assertFalse(self.calls)
        with self.assertRaisesRegex(ValueError, "Manual GPU clock"):
            self.exercise("Eco", on_apply=lambda: self.status.update(manual_gpu_clock="660"))
        with self.assertRaisesRegex(ValueError, "GPU mode"):
            self.exercise("Balanced", on_apply=lambda: self.status.update(gpu_level="auto"))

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

    def test_suspend_during_confirmation_cancels_change(self):
        # Run the real status parser at both reads, including the one after
        # the warning dialog. Never send a stale Performance request.
        self.status.update(suspended="False")

        def power(*args):
            self.assertEqual(args, ("status",))
            return "\n".join(f"{k}={v}" for k, v in self.status.items())

        def dialog(*args):
            if "--warningyesno" in args:
                self.status["suspended"] = "True"
            return SimpleNamespace(returncode=0, stdout="Performance")

        with patch.dict(self.menu.__globals__, power=power, dialog=dialog,
                        profile_labels=lambda: ("Eco", "Balanced", "Performance")):
            with self.assertRaisesRegex(ValueError, "Power management unavailable"):
                self.menu()

    def test_reject_changed_policy_while_menu_is_open(self):
        # Powerd can still report the same CPU caps after a governor change.
        for policy in ("policy0", "policy6"):
            path = self.cpu / policy / "scaling_governor"
            self.exercise("Performance", on_confirm=lambda: path.write_text("schedutil"))
            path.write_text("conservative")
        self.assertFalse(self.calls)


if __name__ == "__main__":
    unittest.main()
