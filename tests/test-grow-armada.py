#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Test capacity choices without opening any physical device."""

from pathlib import Path
from types import ModuleType
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

tool = ModuleType("grow_armada")
source = Path(__file__).resolve().parents[1] / "scripts/grow-armada.py"
exec(compile(source.read_bytes(), str(source), "exec"), tool.__dict__)
G = tool.GIB
root = tool.Root("test", 4096, 32 * G, 139 * G + 512)


class GrowthTests(unittest.TestCase):
    def test_first_boot(self):
        full = tool.Root(root.identity, 4096, 139 * G, root.capacity)
        custom = tool.Root(root.identity, 4096, 64 * G, root.capacity)
        with patch.object(tool, "inspect", side_effect=[root, root, full, full, custom]), patch.object(tool.subprocess, "run") as call:
            for _ in range(3):
                tool.run("max", first_boot=True)
            call.assert_called_once_with(["resize2fs", str(tool.DEVICE), str(139 * G // 4096)], env=tool.ENV, check=True)

    def test_explicit_first_boot_target(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "choice"
            with self.assertRaises(ValueError):
                tool.first_boot_target(path)
            for bad in ("", "31\n", "32", "032\n", "96\nmax\n", "64;echo\n", "MAX\n", "max\n\n"):
                path.write_bytes(bad.encode())
                with self.assertRaises(ValueError):
                    tool.first_boot_target(path)
            for value in ("32", "96", "max"):
                path.write_bytes((value + "\n").encode())
                self.assertEqual(tool.first_boot_target(path), value)
            path.write_bytes(b"96\n")
            after = tool.Root(root.identity, 4096, 96 * G, root.capacity)
            with patch.object(tool, "inspect", side_effect=[root, root, after, after]), patch.object(tool.subprocess, "run") as call:
                tool.run(tool.first_boot_target(path), first_boot=True)
                tool.run(tool.first_boot_target(path), first_boot=True)
                call.assert_called_once_with(["resize2fs", str(tool.DEVICE), "25165824"], env=tool.ENV, check=True)

    def test_bounds(self):
        self.assertEqual(tool.target_bytes(root, "max"), 139 * G)
        self.assertEqual(tool.target_bytes(root, "96"), 96 * G)
        for bad in ("0", "-1", "31", "140", "1.5", "all", "64G", "64;echo"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tool.target_bytes(root, bad)

    def test_read_only(self):
        with patch.object(tool, "inspect", return_value=root), patch("builtins.input", return_value="no"), \
                patch.object(tool.subprocess, "run") as call:
            for arg in (None, "32", "64"):
                tool.run(arg)
            call.assert_not_called()

    def test_partition_change(self):
        other = tool.Root("second", 4096, root.size, root.capacity)
        with patch.object(tool, "inspect", side_effect=[root, other]), patch("builtins.input", return_value="GROW"), \
                patch.object(tool.subprocess, "run") as call:
            with self.assertRaises(ValueError):
                tool.run("64")
            call.assert_not_called()

    def test_write_and_readback(self):
        larger = tool.Root(root.identity, 4096, 96 * G, root.capacity)
        with patch.object(tool, "inspect", side_effect=[root, root, larger, root, root, root]), \
                patch("builtins.input", return_value="GROW"), patch.object(tool.subprocess, "run") as call:
            tool.run("96")
            call.assert_called_once_with(["resize2fs", str(Path("/dev/sda17")), "25165824"], env=tool.ENV, check=True)
            with self.assertRaises(ValueError):
                tool.run("96")


if __name__ == "__main__":
    unittest.main()
