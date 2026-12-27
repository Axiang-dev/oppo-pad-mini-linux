#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the speaker service against a private fake sysfs with no kernel tools."""

import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "armada/early-boot/sources/speaker-root/usr/libexec/opd2515/opd2515-speaker-hardware.sh"

# Advance discovery and registration one event at a time instead of sleeping.
MOCKS = r'''
# Real remoteproc translates commands into states. A plain file would
# instead return the literal word "stop" and abort before card discovery.
echo() {
    if [[ /dev/fd/1 -ef "$dsp/state" ]]; then
        case "$1" in
            stop) builtin echo offline ;;
            start) builtin echo running ;;
            *) exit 48 ;;
        esac
    else
        builtin echo "$@"
    fi
}
sleep() {
    echo tick
    if [[ ! -f $dsp/name && $scenario != missing ]]; then
        echo adsp > "$dsp/name"
    elif [[ -n $card_loaded && $scenario == listener_exit ]]; then
        kill "$listener"
        wait "$listener" || :
    elif [[ -n $card_loaded && $scenario != timeout ]]; then
        [[ -z $udev_paused ]] || exit 45
        echo OPD2515Speaker > "$root/proc/asound/cards"
    fi
}
udevadm() { echo "$2"; }
modprobe() { :; }
tar() { :; }
insmod() {
    echo "load $1"
    case $1 in
        opd2515-speaker-amdb.ko) mkdir "$root/sys/module/opd2515_speaker_amdb" ;;
        opd2515-speaker-continuous.ko) mkdir "$root/sys/module/opd2515_speaker_card_probe" ;;
    esac
}
rmmod() { echo "unload $1"; }
systemd-notify() {
    grep -q OPD2515Speaker "$root/proc/asound/cards" || exit 46
    echo ready
    exit 0
}
'''


class SpeakerHardware(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = r = Path(temp.name)
        self.dsp = r / "sys/class/remoteproc/remoteproc2"
        self.fw = r / "sys/module/firmware_class/parameters/path"
        self.cards = r / "proc/asound/cards"
        for directory in (r / "bin", r / "runtime", r / "assets", self.dsp, self.fw.parent,
                          self.cards.parent, r / "sys/firmware/devicetree/base", r / "sys/bus/aprbus/devices"):
            directory.mkdir(parents=True)
        for cmd in ("tr", "grep", "sha256sum", "cmp", "mkdir", "ln", "cp", "rm"):
            (r / "bin" / cmd).symlink_to(shutil.which(cmd))
        (r / "sys/firmware/devicetree/base/compatible").write_bytes(b"oppo,opd2515\0")
        (r / "sys/bus/aprbus/devices/gprsvc:service:2:2").touch()
        (self.dsp / "state").write_text("running\n")
        self.cards.write_text("--- no soundcards ---\n")
        self.fw.write_text("\n")
        (r / "proc/wchan").write_text("do_poll\n")
        (r / "runtime/adsprpcd").write_text("#!/bin/sh\nexec /bin/sleep 5\n")
        (r / "runtime/adsprpcd").chmod(0o700)
        (r / "assets/OPD2515-Speaker-feedback.bin").touch()
        (r / "assets/SHA256SUMS").write_text(
            f"{hashlib.sha256(b'').hexdigest()}  OPD2515-Speaker-feedback.bin\n"
        )

    def launch(self, scenario, success=False):
        script = SCRIPT.read_text().replace("/proc/$listener/wchan", "/proc/wchan")
        for prefix in ("/proc/", "/sys/", "/run/", "/var/", "/usr/"):
            script = script.replace(prefix, str(self.root) + prefix)
        result = subprocess.run(
            ["/bin/bash", "-c", MOCKS + script, "audio-fixture", str(self.root / "assets")],
            env=dict(root=str(self.root), dsp=str(self.dsp), scenario=scenario,
                     PATH=str(self.root / "bin"), RUNTIME_DIRECTORY=str(self.root / "runtime")),
            capture_output=True, text=True, timeout=8,
        )
        self.assertEqual(result.returncode == 0, success, result)
        self.assertEqual("ready" in result.stdout.splitlines(), success, result)
        self.assertEqual(self.fw.read_text(), "\n")
        self.assertFalse((self.root / "run/modprobe.d/opd2515-speaker-hardware.conf").exists())
        return result

    def test_deferred_probe(self):
        result = self.launch("delayed", success=True)
        self.assertEqual(result.stdout.count("tick\n"), 2)
        self.assertEqual(result.stdout.count("load opd2515-speaker-continuous.ko\n"), 1)
        self.assertIn("--start-exec-queue\nload opd2515-speaker-continuous.ko\ntick\nready\n", result.stdout)

    def test_timeout_releases_card_before_amdb(self):
        result = self.launch("timeout")
        self.assertIn("Timed out waiting for OPD2515 ALSA speaker card", result.stderr)
        self.assertEqual(result.stdout.count("tick\n"), 11)
        self.assertIn("unload opd2515_speaker_card_probe\nunload opd2515_speaker_amdb", result.stdout)

    def test_missing_adsp(self):
        result = self.launch("missing")
        self.assertIn("Timed out waiting for ADSP remote processor", result.stderr)
        self.assertNotIn("--stop-exec-queue", result.stdout)

    def test_listener_exit(self):
        result = self.launch("listener_exit")
        self.assertIn("listener exited while waiting for OPD2515 ALSA speaker card", result.stderr)
        self.assertEqual(result.stdout.count("tick\n"), 2)

    def test_invalid_calibration(self):
        (self.root / "assets/require-local-calibration").touch()
        calibration = self.root / "var/lib/opd2515/speaker-calibration"
        calibration.mkdir(parents=True)
        for name in ("opd2515-vi.bin", "opd2515-nxp-profile-zero.bin", "SHA256SUMS"):
            (calibration / name).touch()
        self.assertNotIn("--stop-exec-queue", self.launch("invalid").stdout)

    def test_existing_card(self):
        self.cards.write_text("0 [Existing]: active\n")
        self.assertNotIn("--stop-exec-queue", self.launch("active").stdout)

    def test_existing_amdb(self):
        (self.root / "sys/module/opd2515_speaker_amdb").mkdir()
        result = self.launch("owned")
        self.assertNotIn("--stop-exec-queue", result.stdout)
        self.assertNotIn("unload", result.stdout)


if __name__ == "__main__":
    unittest.main()
