import logging
from pathlib import Path
import subprocess
import time

import pyudev


BACKENDS = Path.home() / ".local/share/opd-input"
KWIN = ("busctl", "--user", "call", "org.kde.KWin")
LOG = logging.getLogger("opd-input-switch")


def keyboard_connected(context):
    return any(
        device.sys_name.startswith("event") and device.get("ID_INPUT_KEYBOARD") == "1"
        for device in context.list_devices(subsystem="input")
    )


def run(*command):
    subprocess.run(command, check=True, timeout=8)


def select_backend(has_keyboard):
    path = BACKENDS / "physical.desktop"
    if not has_keyboard:
        path = Path("/usr/share/applications/org.kde.plasma.keyboard.desktop")
        # An already-running KWin can still have the pre-fix environment.
        legacy_launcher = Path("/run/user/1000/opd-plasma-keyboard-clean.desktop")
        if legacy_launcher.is_file():
            path = legacy_launcher
    run("kwriteconfig6", "--notify", "--file", "kwinrc", "--group", "Wayland",
        "--key", "InputMethod", str(path))
    run(*KWIN, "/KWin", "org.kde.KWin", "reconfigure")
    if not has_keyboard and path != Path("/usr/share/applications/org.kde.plasma.keyboard.desktop"):
        run("kwriteconfig6", "--file", "kwinrc", "--group", "Wayland",
            "--key", "InputMethod", "/usr/share/applications/org.kde.plasma.keyboard.desktop")
    LOG.info("Input backend: %s", "physical / Fcitx 5" if has_keyboard else "touch / Plasma Keyboard")


def main():
    context = pyudev.Context()
    monitor = pyudev.Monitor.from_netlink(context)
    monitor.filter_by(subsystem="input")
    monitor.start()
    current = False
    configured = subprocess.check_output(
        ["kreadconfig6", "--file", "kwinrc", "--group", "Wayland", "--key", "InputMethod"],
        text=True, timeout=8,
    ).strip()
    if configured.endswith("/opd-input/physical.desktop"):
        current = True
    while True:
        detected = keyboard_connected(context)
        if detected and not Path("/usr/bin/fcitx5").exists():
            detected = False
        if detected != current:
            select_backend(detected)
            current = detected
        if monitor.poll(timeout=5) is not None:
            time.sleep(0.35)
            while monitor.poll(timeout=0) is not None:
                pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
