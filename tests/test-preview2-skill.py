#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check Preview 2 skill behavior with in-memory downloads and tiny local files."""
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import io
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = spec_from_file_location(
    "preview2", ROOT / ".agents/skills/install-opd2515-armada/scripts/preview2.py"
)
preview = module_from_spec(SPEC)
SPEC.loader.exec_module(preview)


def description(data):
    return len(data), hashlib.sha256(data).hexdigest()


class PreviewFiles(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parts = Path(tmp.name)
        parts = patch.object(preview, "PARTS", {"a": description(b"one"), "b": description(b"two")})
        parts.start()
        self.addCleanup(parts.stop)
        network = patch.object(preview, "urlopen")
        self.fetch = network.start()
        self.addCleanup(network.stop)

    def response(self, data):
        response = io.BytesIO(data)
        response.geturl = lambda: preview.BASE + "b"
        self.fetch.return_value = response

    def test_offline_and_reuse(self):
        (self.parts / "a").write_bytes(b"one")
        with self.assertRaisesRegex(ValueError, "Missing files: b"):
            preview.check_parts(self.parts, False)
        self.fetch.assert_not_called()
        self.response(b"two")
        preview.check_parts(self.parts, True)
        preview.check_parts(self.parts, True)
        self.fetch.assert_called_once_with(preview.BASE + "b", timeout=90)
        self.assertEqual((self.parts / "b").read_bytes(), b"two")

    def test_bad_existing_part_blocks_fetch_and_is_preserved(self):
        (self.parts / "b").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            preview.check_parts(self.parts, True)
        self.fetch.assert_not_called()
        self.assertEqual((self.parts / "b").read_bytes(), b"bad")

    def test_reject_partial_corrupt_and_oversized_downloads(self):
        (self.parts / "a").write_bytes(b"one")
        for data in (b"t", b"bad", b"toolong"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.response(data)
                preview.check_parts(self.parts, True)
            self.assertEqual(list(self.parts.iterdir()), [self.parts / "a"])


INSTALL_SPEC = spec_from_file_location("skill_runner", Path(SPEC.origin).with_name("install.py"))
runner = module_from_spec(INSTALL_SPEC)
INSTALL_SPEC.loader.exec_module(runner)


class AssistantFlow(unittest.TestCase):
    def setUp(self):
        import argparse
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        self.approval = "c" * 64
        self.device = dict(model="OPD2515", root_partition=runner.ROOT, efi_partition=runner.ESP,
                           root_capacity_bytes=runner.SIZE, coloros_build="demo",
                           root_partuuid="example", battery_percent=70)
        self.args = argparse.Namespace(action="inspect", serial="example", cache=self.folder,
                                       package=None, approved_plan=None, fetch=False,
                                       parts=None, assets=None, tools=None, size=None, variant=None, usb_login=False)
        self.data = dict(Stage="AWAITING_OWNER_APPROVAL", PlanId=self.approval, Serial="example",
                         Model="OPD2515", Package=str(self.folder), RootPartition=runner.ROOT,
                         RootPartUuid="example", EfiPartition=runner.ESP, EfiEntry=runner.EFI,
                         RootBytes=runner.SIZE, RootImageSha256=runner.IMAGE)
        self.calls = []
        self.results = list(runner.VERIFIED)
        for name in ("tools_for", "check_package", "prepare", "invoke"):
            mocker = patch.object(runner, name)
            setattr(self, name, mocker.start())
            self.addCleanup(mocker.stop)
        opts = patch.dict(runner.settings, inspect_package=lambda *_: (None, False))
        opts.start()
        self.addCleanup(opts.stop)

        self.prepare.return_value = self.folder
        self.invoke.side_effect = self.agent

    def agent(self, tools, serial, action, **parameters):
        import json
        self.calls.append(action)
        self.assertEqual(serial, "example")
        if action == "Inspect":
            return json.dumps(dict(Stage="INSPECTED", Serial=serial, Device=self.device))
        if action == "Plan":
            return ("ARMADA_ESP_PREFLIGHT_VERIFIED\nChecks passed. Test\n" +
                    json.dumps(self.data, indent=4))
        self.assertEqual(action, "Install")
        self.assertEqual(parameters, dict(PackageDirectory=self.folder, ApprovedPlan=self.approval))
        return "\n".join(self.results)

    def test_inspect_and_plan_stop_before_install(self):
        runner.run(self.args)
        self.assertEqual(self.calls, ["Inspect"])
        self.prepare.assert_not_called()
        self.args.action = "plan"
        runner.run(self.args)
        self.assertEqual(self.calls, ["Inspect", "Inspect", "Plan"])
        self.prepare.assert_called_once()

    def test_reject_wrong_model_partition_and_size_before_preparing(self):
        self.args.action = "plan"
        for field, value in (("model", "other"), ("root_partition", "/dev/block/sda16"),
                             ("efi_partition", "unixnu"), ("root_capacity_bytes", runner.SIZE - 1)):
            with self.subTest(field=field), patch.dict(self.device, {field: value}):
                with self.assertRaises(ValueError):
                    runner.run(self.args)
        self.prepare.assert_not_called()

    def test_capacity_bound_before_download_and_existing_package_immutable(self):
        self.args.action = "plan"
        self.args.size = "128"
        with self.assertRaises(ValueError):
            runner.run(self.args)
        self.prepare.assert_not_called()
        self.args.size = "32"
        self.args.package = self.folder
        with self.assertRaises(ValueError):
            runner.run(self.args)
        self.prepare.assert_not_called()

    def test_never_install_a_changed_plan(self):
        self.args.action = "install"
        self.args.package = self.folder
        with self.assertRaises(ValueError):
            runner.run(self.args)
        self.assertFalse(self.calls)
        self.args.approved_plan = self.approval
        for key, value in (("PlanId", "d" * 64), ("Serial", "different"), ("RootPartUuid", "changed"),
                           ("RootBytes", 1), ("RootImageSha256", "f" * 64), ("EfiEntry", "test.efi")):
            with self.subTest(key=key), patch.dict(self.data, {key: value}):
                with self.assertRaises(ValueError):
                    runner.run(self.args)
        self.assertNotIn("Install", self.calls)
        self.prepare.assert_not_called()

    def test_install_replans_and_requires_all_readbacks(self):
        self.args.action = "install"
        self.args.package = self.folder
        self.args.approved_plan = self.approval
        runner.run(self.args)
        self.assertEqual(self.calls, ["Inspect", "Plan", "Install"])
        for missing in runner.VERIFIED:
            self.results = [item for item in runner.VERIFIED if item != missing]
            with self.assertRaisesRegex(ValueError, "Readback incomplete"):
                runner.run(self.args)
        self.prepare.assert_not_called()


class FirstBootOptions(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.opts = runner.settings
        self.capacity = 139 * (1 << 30) + 512
        self.addon = self.folder / self.opts["ADDON"]
        self.files = self.folder / self.opts["FILES"]
        self.manifest = self.folder / "SHA256SUMS"
        self.stock = "etc/opd2515/bluetooth-address"
        self.make_bundle()

    def make_bundle(self):
        payload = b"local test input\n"
        with tarfile.open(self.addon, "w:gz") as dst:
            item = tarfile.TarInfo(self.stock)
            item.mode = 0o600
            item.size = len(payload)
            dst.addfile(item, io.BytesIO(payload))
        self.opts["save_sums"](self.files, {self.stock: self.opts["digest"](payload)})
        self.opts["save_sums"](self.manifest, {
            self.addon.name: self.opts["digest"](self.addon.read_bytes()),
            self.files.name: self.opts["digest"](self.files.read_bytes()),
            "armada-root.ext4": runner.IMAGE,
        })

    def test_sizing(self):
        self.assertEqual(self.opts["RECOMMENDED"], {"8+256": 96, "12+256": 96, "12+512": 192})
        for valid in ("32", "64", "96", "128", "139", "max"):
            expected = 139 if valid == "max" else int(valid)
            self.assertEqual(self.opts["target"](valid, self.capacity), expected << 30)
        for bad in ("31", "-1", "096", "140", "192", "MAx", "max\n", "48.5", "0;true"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.opts["target"](bad, self.capacity)

    def test_settings_and_checksums_round_trip(self):
        before = self.manifest.read_bytes()
        self.assertEqual(self.opts["inspect_package"](self.folder, self.capacity), (None, False))
        for choice, login in (("96", True), ("32", False), ("max", True), (None, True)):
            with self.subTest(choice=choice, login=login):
                self.make_bundle()
                self.opts["personalize"](self.folder, self.capacity, self.opts["additions"](choice, login, False))
                self.assertNotEqual(self.manifest.read_bytes(), before)
                self.assertEqual(self.opts["inspect_package"](self.folder, self.capacity), (choice, login))
                self.assertEqual(self.opts["read_sums"](self.manifest)["armada-root.ext4"], runner.IMAGE)
                with tarfile.open(self.addon) as src:
                    self.assertEqual(src.getmember(self.stock).mode, 0o600)
                    self.assertEqual(src.extractfile(self.stock).read(), b"local test input\n")
                    if choice:
                        self.assertEqual(src.extractfile(self.opts["SIZE"]).read(), (choice + "\n").encode())
                        self.assertEqual(src.getmember("etc/systemd/system/multi-user.target.d").mode, 0o755)
                    self.assertEqual(self.opts["LOGIN"] in src.getnames(), login)
                    self.assertFalse(any("wants/opd2515-usb" in name for name in src.getnames()))

    def test_reject_damaged_firmware_or_incomplete_options(self):
        data = self.opts["additions"]("96", True, False)
        data.pop(self.opts["UNIT"])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.opts["personalize"](self.folder, self.capacity, data)
        self.make_bundle()
        self.addon.write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "Changed add-on"):
            self.opts["inspect_package"](self.folder, self.capacity)

    def test_prepare_publishes_a_new_package_after_settings_are_verified(self):
        from types import SimpleNamespace
        cache = self.folder / "cache"
        parts = self.folder / "parts"
        parts.mkdir()
        def prepare(tools, serial, action, **params):
            self.assertEqual(action, "Prepare")
            staged = params["OutputDirectory"] / "armada-install-test"
            staged.mkdir()
            for p in (self.addon, self.files, self.manifest):
                (staged / p.name).write_bytes(p.read_bytes())
            return f"OPD2515_PACKAGE_READY={staged}\n"

        with patch.dict(runner.preview, PARTS={}, check_parts=lambda *_: None), \
                patch.object(runner, "invoke", side_effect=prepare), \
                patch.object(runner.shutil, "disk_usage", return_value=SimpleNamespace(free=20 << 30)):
            package = runner.prepare(self.folder, "example", cache, parts, self.folder, False,
                                     self.capacity, self.opts["additions"]("128", True, False))
            self.assertEqual(package, cache / "armada-install-test")
            self.assertEqual(self.opts["inspect_package"](package, self.capacity), ("128", True))
            self.assertEqual(self.opts["inspect_package"](self.folder, self.capacity), (None, False))
            with self.assertRaisesRegex(ValueError, "existing package"):
                runner.prepare(self.folder, "example", cache, parts, self.folder, False, self.capacity, {})
            self.assertEqual(self.opts["inspect_package"](package, self.capacity), ("128", True))

    def test_plan_size_tamper_and_changed_capacity(self):
        extra = self.opts["additions"]("96", True, False)
        self.opts["personalize"](self.folder, self.capacity, extra)
        with self.assertRaises(ValueError):
            self.opts["inspect_package"](self.folder, 64 << 30)
        self.make_bundle()
        extra[self.opts["LOGIN"]] += b"Modified\n"
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            self.opts["personalize"](self.folder, self.capacity, extra)

class ToolBootstrap(unittest.TestCase):
    def test_fetch_allowlist_reuse_and_tampering(self):
        import zipfile
        response = io.BytesIO()
        with zipfile.ZipFile(response, "w") as archive:
            archive.writestr(f"oppo-pad-mini-linux-{runner.REV}/scripts/test", b"verified")
            archive.writestr("../escape", b"bad")
        response.seek(0)
        response.geturl = lambda: runner.ZIP_URL
        files = {"scripts/test": description(b"verified")[1]}
        with TemporaryDirectory() as tmp, patch.dict(runner.preview, TOOLS=files), \
                patch.object(runner, "urlopen", return_value=response) as fetch:
            directory = Path(tmp) / "tools"
            with self.assertRaisesRegex(ValueError, "regular file"):
                runner.tools_for(directory, False)
            fetch.assert_not_called()
            runner.tools_for(directory, True)
            self.assertFalse((Path(tmp) / "escape").exists())
            runner.tools_for(directory, False)
            (directory / "scripts/test").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                runner.tools_for(directory, True)
            fetch.assert_called_once()


if __name__ == "__main__":
    unittest.main()
