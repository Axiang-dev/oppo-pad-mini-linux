#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the exact initramfs touch gate without a compositor or real input devices."""
from configparser import ConfigParser
from pathlib import Path
import subprocess
import tempfile
import unittest

BOOT = (Path(__file__).resolve().parents[1] / "armada/early-boot/sources/bin/boot-armada").read_text()
SCRIPT = BOOT.split("<<'START_TOUCH'\n")[1].split("\nSTART_TOUCH\n")[0]
UNIT = BOOT.split("<<'TOUCH'\n")[1].split("\nTOUCH\n")[0]


def fixture(reader):
    return (SCRIPT.replace("/dev/uinput", "/dev/null")
            .replace("/dev/goodix-hbp", "/dev/null")
            .replace("/sys/class/drm/", "./")
            .replace("/run/opd2515-armada/hbp_input", reader)
            .replace("sleep 1", ":"))


class TouchStart(unittest.TestCase):
    def test_login_independent(self):
        self.assertIn("opd2515-armada-probe.target.wants/sddm.service", BOOT)
        self.assertIn("Session=armada-plasma.desktop", BOOT)
        self.assertIn("ExecStart=/bin/sh /run/opd2515-armada/start-touch", UNIT)
        for token in ("sddm", "kwin", "pgrep", "plasma"):
            self.assertNotIn(token, (UNIT + SCRIPT).lower())

    def test_reopen_after_stream_failure(self):
        config = ConfigParser()
        config.read_string(UNIT)
        self.assertEqual(config["Unit"]["StartLimitIntervalSec"], "10min")
        self.assertEqual(config["Unit"]["StartLimitBurst"], "3")
        self.assertEqual(config["Service"]["Restart"], "on-failure")
        self.assertEqual(config["Service"]["RestartSec"], "2s")
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            panel = directory / "card1-DSI-1"
            panel.mkdir()
            (panel / "enabled").write_text("enabled")
            reader = directory / "reader"
            reader.write_text("#!/bin/sh\ntest \"$1\" = --swap-xy || exit 2\n"
                              "if ! test -f opened; then touch opened; exit 1; fi\n")
            reader.chmod(0o755)
            script = fixture("./reader")
            for expected in (1, 0):
                result = subprocess.run(["/bin/sh", "-c", script], cwd=directory, timeout=5)
                self.assertEqual(result.returncode, expected)

    def test_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            script = fixture("/bin/echo")

            def start(body):
                result = subprocess.run(["/bin/sh", "-c", body], cwd=directory,
                                        capture_output=True, text=True, timeout=5)
                return result.returncode, result.stdout.strip()
            for card, mode in [("card0-HDMI-A-1", "enabled"), ("card0-DSI-1", "disabled"),
                               ("card2-DSI-1", "enabled")]:
                (directory / card).mkdir()
                (directory / card / "enabled").write_text(mode + "\n")
                expected = (0, "--swap-xy") if card == "card2-DSI-1" else (1, "")
                self.assertEqual(start(script), expected)
            self.assertEqual(start(script.replace("test -c /dev/null &&", "test -c ./missing &&")), (1, ""))


if __name__ == "__main__":
    unittest.main()
