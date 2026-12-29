#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise offline model selection without downloading the Armada image."""

import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("profile_stage", ROOT / "armada/stage-opd2515-profile.py")
stage = module_from_spec(spec)
spec.loader.exec_module(stage)

# Small executable fixture following the pinned device-env control flow.
ENV = b'''#!/bin/bash
set -eu
device_dir=$ARMADA_DEVICE_DIR
source "$device_dir/defaults.conf"
model=$ARMADA_MODEL
case "$model" in
    "Retroid Pocket Duo") profile=retroid-pocket-duo ;;
    *) profile= ;;
esac
if [[ -n "$profile" && -r "$device_dir/$profile.conf" ]]; then
    source "$device_dir/$profile.conf"
fi
echo "$ARMADA_DEVICE_ID|$ARMADA_DEVICE_NAME|$ARMADA_SOC_CLASS|$ARMADA_GAMEPAD_QUIRK"
'''
DEFAULTS = b"""ARMADA_DEVICE_ID=unknown
ARMADA_DEVICE_NAME=unknown
ARMADA_SOC_CLASS=
ARMADA_GAMEPAD_QUIRK=none
"""


HANDHELD = (b"hid_steam\nhid_nintendo\nhid_playstation\nhid_sony\n"
            b"# Built-in controllers\nrsinput\nretroid\nmangmi_pocket_max\n\ncpufreq_conservative\n")


class DeviceProfile(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.devices = self.root / "usr/lib/armada/devices"
        self.devices.mkdir(parents=True)
        self.release = self.root / "usr/lib/os-release"
        self.release.write_bytes(b"ID=armada\n")
        self.env = self.root / "usr/libexec/armada/device-env"
        self.env.parent.mkdir(parents=True)
        self.env.write_bytes(ENV)
        self.defaults = self.devices / "defaults.conf"
        self.defaults.write_bytes(DEFAULTS)
        self.target = self.devices / "oppo-pad-mini.conf"
        (self.devices / "retroid-pocket-duo.conf").write_bytes(
            b"ARMADA_DEVICE_ID=retroid-pocket-duo\nARMADA_SOC_CLASS=SM7750\n")
        self.handheld = self.root / "usr/lib/modules-load.d/armada-handheld.conf"
        self.override = self.root / "etc/modules-load.d/armada-handheld.conf"
        self.handheld.parent.mkdir(parents=True)
        self.override.parent.mkdir(parents=True)
        self.handheld.write_bytes(HANDHELD)
        pins = patch.multiple(stage, ENV_SHA256=hashlib.sha256(ENV).hexdigest(),
                              HANDHELD_SHA256=hashlib.sha256(HANDHELD).hexdigest(),
                              DEFAULTS_SHA256=hashlib.sha256(DEFAULTS).hexdigest())
        pins.start()
        self.addCleanup(pins.stop)

    def identify(self, model):
        return subprocess.check_output(["bash", str(self.env)], text=True, env={
            "PATH": os.defpath, "ARMADA_DEVICE_DIR": str(self.devices), "ARMADA_MODEL": model,
        }).strip()

    def test_only_exact_model_changes_and_cached_base_is_repeatable(self):
        others = ["Retroid Pocket Duo", "OPPO Pad Mini", "OPPO Pad Mini OPD2515 Pro", "unknown"]
        before = [self.identify(model) for model in others]
        self.assertEqual(self.identify("OPPO Pad Mini OPD2515"), "unknown|unknown||none")
        old = os.umask(0o077)
        try:
            stage.stage(self.root)
            once = self.env.read_bytes()
            stage.stage(self.root)
        finally:
            os.umask(old)
        self.assertEqual(self.identify("OPPO Pad Mini OPD2515"),
                         "oppo-pad-mini|OPPO Pad Mini|SM8845|none")
        self.assertEqual([self.identify(model) for model in others], before)
        self.assertEqual(self.defaults.read_bytes(), DEFAULTS)
        self.assertEqual(self.env.read_bytes(), once)
        self.assertEqual(once.count(stage.ENTRY), 1)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o644)
        self.assertEqual(self.env.stat().st_mode & 0o777, 0o755)

    def test_keep_external_controllers_and_governor(self):
        timer = self.handheld.with_name("inputplumber-hrtimer.conf")
        timer.write_bytes(b"iio_trig_hrtimer\n")
        stage.stage(self.root)
        stage.stage(self.root)
        self.assertEqual(self.override.read_bytes(),
                         b"hid_steam\nhid_nintendo\nhid_playstation\nhid_sony\ncpufreq_conservative\n")
        self.assertEqual(self.override.stat().st_mode & 0o777, 0o644)
        self.assertEqual(self.handheld.read_bytes(), HANDHELD)
        self.assertEqual(timer.read_bytes(), b"iio_trig_hrtimer\n")

    def test_protect_existing_module_override(self):
        self.override.write_bytes(b"local_module\n")
        with self.assertRaises(ValueError):
            stage.stage(self.root)
        self.assertEqual(self.override.read_bytes(), b"local_module\n")
        self.override.unlink()
        self.override.symlink_to(self.handheld)
        with self.assertRaises(ValueError):
            stage.stage(self.root)
        self.assertEqual(self.handheld.read_bytes(), HANDHELD)
        self.assertFalse(self.target.exists())

    def gamescope_fixture(self):
        pins = {}
        for name in stage.GAMESCOPE_INPUTS:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(name.encode())
            pins[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        mock = patch.object(stage, "GAMESCOPE_INPUTS", pins)
        mock.start()
        self.addCleanup(mock.stop)
        return self.env.parent / "opd2515-gamescope", self.root / "etc/gamescope-session-plus/sessions.d/steam"

    def test_mesa_cache_directory_reuse_and_owner_settings(self):
        conf = self.root / "etc/ld.so.conf"
        conf.write_bytes(b"include ld.so.conf.d/*.conf\n")
        path = self.root / "etc/ld.so.conf.d/00-opd2515-mesa.conf"
        path.parent.mkdir()
        path.write_bytes(b"/opt/custom\n")
        with self.assertRaisesRegex(ValueError, "conflicting OPD2515 Mesa"):
            stage.stage(self.root)
        self.assertFalse(self.target.exists())
        self.assertEqual(path.read_bytes(), b"/opt/custom\n")
        path.unlink()
        path.symlink_to(conf)
        with self.assertRaises(ValueError):
            stage.stage(self.root)
        path.unlink()
        conf.write_bytes(b"include /etc/other.d/*\n")
        with self.assertRaisesRegex(ValueError, "dynamic loader configuration"):
            stage.stage(self.root)
        self.assertFalse(path.exists())
        conf.write_bytes(b"include ld.so.conf.d/*.conf\n")
        stage.stage(self.root)
        self.assertEqual(path.read_bytes(), b"/run/opd2515-armada/mesa-cache\n")
        self.assertEqual(path.stat().st_mode & 0o777, 0o644)
        inode = path.stat().st_ino
        stage.stage(self.root)
        self.assertEqual(inode, path.stat().st_ino)

    def test_gamescope_session_and_cached_base(self):
        helper, session = self.gamescope_fixture()
        user = self.root / "var/home/armada/.config/gamescope-session-plus/sessions.d/steam"
        user.parent.mkdir(parents=True)
        user.write_bytes(b"TOUCH_MODE=1\n")
        old = os.umask(0o077)
        try:
            stage.stage(self.root)
            before = [path.stat().st_ino for path in (helper, session)]
            stage.stage(self.root)
        finally:
            os.umask(old)
        self.assertEqual(before, [path.stat().st_ino for path in (helper, session)])
        self.assertEqual(helper.read_bytes(), (stage.PROFILE.parent / helper.name).read_bytes())
        self.assertEqual(session.read_bytes(), (stage.PROFILE.parent / "opd2515-gamescope-session").read_bytes())
        for path in (helper, session.parent, session.parent.parent):
            self.assertEqual(path.stat().st_mode & 0o777, 0o755)
        self.assertEqual(session.stat().st_mode & 0o777, 0o644)
        self.assertEqual(user.read_bytes(), b"TOUCH_MODE=1\n")

    def test_gamescope_cache_migrates_only_original_session(self):
        helper, session = self.gamescope_fixture()
        session.parent.mkdir(parents=True)
        old = (stage.PROFILE.parents[1] / "archive/197/opd2515-gamescope-session").read_bytes()
        self.assertEqual(hashlib.sha256(old).hexdigest(), stage.GAMESCOPE_197_SHA256)
        session.write_bytes(old + b"# local settings\n")
        stage.stage(self.root)
        self.assertFalse(helper.exists())
        self.assertEqual(session.read_bytes(), old + b"# local settings\n")
        session.write_bytes(old)
        stage.stage(self.root)
        current = (stage.PROFILE.parent / "opd2515-gamescope-session").read_bytes()
        self.assertNotEqual(current, old)
        self.assertEqual(session.read_bytes(), current)
        self.assertTrue(helper.exists())
        first = session.stat().st_ino
        stage.stage(self.root)
        self.assertEqual(first, session.stat().st_ino)

    def test_keep_custom_gamescope_session(self):
        helper, session = self.gamescope_fixture()
        session.parent.mkdir(parents=True)
        session.write_bytes(b"GAMESCOPE_BIN=/opt/custom\n")
        session.chmod(0o600)
        stage.stage(self.root)
        self.assertEqual(session.read_bytes(), b"GAMESCOPE_BIN=/opt/custom\n")
        self.assertEqual(session.stat().st_mode & 0o777, 0o600)
        self.assertFalse(helper.exists())

    def test_gamescope_reject_redirected_targets_and_changed_launcher(self):
        helper, session = self.gamescope_fixture()
        session.parent.mkdir(parents=True)
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        for path in (helper, session, session.parent, session.parent.parent):
            with self.subTest(path=path):
                if path.is_dir():
                    path.rmdir()
                path.symlink_to(elsewhere)
                with self.assertRaises(ValueError):
                    stage.stage(self.root)
                path.unlink()
                self.assertEqual(list(elsewhere.iterdir()), [])
                self.assertFalse(helper.exists())
                self.assertFalse(self.target.exists())
        helper.write_bytes(b"local")
        with self.assertRaises(ValueError):
            stage.stage(self.root)
        self.assertEqual(helper.read_bytes(), b"local")
        helper.unlink()
        (self.root / next(iter(stage.GAMESCOPE_INPUTS))).write_bytes(b"drift")
        with self.assertRaises(ValueError):
            stage.stage(self.root)
        self.assertFalse(helper.exists())
        self.assertFalse(session.exists())

    def test_cpu_presets_and_identity_only_cache(self):
        old = stage.PROFILE.read_bytes().split(b"\n\n", 1)[0] + b"\n"
        self.assertEqual(hashlib.sha256(old).hexdigest(), stage.IDENTITY_SHA256)
        self.target.write_bytes(old)
        stage.stage(self.root)
        self.assertEqual(self.target.read_bytes(), stage.PROFILE.read_bytes())
        values = subprocess.check_output([
            "bash", "-eu", "-c",
            'source "$1"; echo "$ARMADA_BIG_CORES|$ARMADA_PRIME_CORES|'
            '${ARMADA_LITTLE_CORES-}|${ARMADA_IRQ_CORES-}|${ARMADA_GPU_STOCK_MAX_MHZ-}"',
            "test", str(self.target),
        ], env={"PATH": os.defpath}, text=True)
        self.assertEqual(values.strip(), "0-7|6-7|||")
        self.target.write_bytes(old + b"ARMADA_IRQ_CORES=2\n")
        with self.assertRaises(ValueError):
            stage.stage(self.root)

    def test_unreviewed_inputs_stop_before_writing(self):
        for path in (self.env, self.defaults, self.release, self.handheld, self.target):
            with self.subTest(path=path):
                original = path.read_bytes() if path.exists() else None
                path.write_bytes(b"changed\n")
                before = self.env.read_bytes()
                with self.assertRaises(ValueError):
                    stage.stage(self.root)
                self.assertEqual(self.env.read_bytes(), before)
                if original is None:
                    self.assertEqual(self.target.read_bytes(), b"changed\n")
                    path.unlink()
                else:
                    self.assertFalse(self.target.exists())
                    path.write_bytes(original)

    def marker_fixture(self):
        lib = self.root / "usr/lib/armada/desktop-bootstrap-lib"
        lib.write_bytes(b"fixture")
        pin = patch.object(stage, "BOOTSTRAP_SHA256", hashlib.sha256(lib.read_bytes()).hexdigest())
        pin.start()
        self.addCleanup(pin.stop)
        d = self.root / "var/home/armada/.config/armada"
        d.mkdir(parents=True)
        for name, value in (("rotation", "normal"), ("scale", "1.5"),
                            ("dual-screen", "|||normal|1.5")):
            path = d / f"desktop-{name}.done"
            path.write_bytes(f"v1|unknown|DSI-1|{value}\n".encode())
            path.chmod(0o600)
            if os.geteuid() == 0:
                os.chown(path, 1000, 1000)
        return d

    def test_existing_desktop_keeps_layout_and_ownership(self):
        d = self.marker_fixture()
        layout = d.parent / "kwinoutputconfig.json"
        layout.write_bytes(b"custom rotation and scale")
        before = {p: (p.read_bytes(), p.stat()) for p in d.iterdir()}
        stage.stage(self.root)
        written = {p: p.stat().st_ino for p in d.iterdir()}
        stage.stage(self.root)
        self.assertEqual(layout.read_bytes(), b"custom rotation and scale")
        for p, (data, old) in before.items():
            self.assertEqual(p.read_bytes(), data.replace(b"|unknown|", b"|oppo-pad-mini|"))
            now = p.stat()
            self.assertEqual(now.st_ino, written[p])
            self.assertEqual((now.st_uid, now.st_gid, now.st_mode),
                             (old.st_uid, old.st_gid, old.st_mode))

    def test_marker_conflicts_do_not_partially_upgrade(self):
        d = self.marker_fixture()
        last = d / "desktop-dual-screen.done"
        original = last.read_bytes()
        last.write_bytes(b"custom")
        for case in ("custom", "link", "library"):
            with self.subTest(case=case):
                if case == "link":
                    last.unlink()
                    last.symlink_to(self.env)
                if case == "library":
                    last.unlink()
                    last.write_bytes(original)
                    (self.root / "usr/lib/armada/desktop-bootstrap-lib").write_bytes(b"drift")
                with self.assertRaises(ValueError):
                    stage.stage(self.root)
                self.assertIn(b"|unknown|", (d / "desktop-scale.done").read_bytes())
                self.assertEqual(self.env.read_bytes(), ENV)
                self.assertFalse(self.target.exists())
                self.assertFalse(self.override.exists())

    def test_reject_symlinks_and_live_root(self):
        with self.assertRaises(ValueError):
            stage.stage(Path("/"))
        self.target.symlink_to(self.env)
        with self.assertRaises(ValueError):
            stage.stage(self.root)
        self.target.unlink()
        moved = self.devices.rename(self.root / "elsewhere")
        self.devices.symlink_to(moved)
        with self.assertRaises(ValueError):
            stage.stage(self.root)
        self.assertFalse((moved / self.target.name).exists())
        self.assertEqual(self.env.read_bytes(), ENV)


if __name__ == "__main__":
    unittest.main()
