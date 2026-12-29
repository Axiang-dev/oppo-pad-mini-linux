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


if __name__ == "__main__":
    unittest.main()
