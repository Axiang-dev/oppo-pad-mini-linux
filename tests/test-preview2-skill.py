#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check Preview 2 skill behavior with in-memory downloads and tiny local files."""
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import io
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
                                       parts=None, assets=None, tools=None)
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
