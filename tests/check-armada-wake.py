#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the stock suspend quirk on fake sysfs and inspect the Plasma override."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
STAGE = REPO / "armada/early-boot/sources/bin/armada-wake"
QML = "usr/share/plasma/plasmoids/org.kde.desktopcontainment/contents/ui/FolderView.qml"


def check(source, root):
    runpy.run_path(str(REPO / "tests/test-armada-cpu.py"))["stage"](source, root)
    quirks = root / "usr/libexec/armada/device-quirks"
    quirks.with_name("device-env").chmod(0o755)
    quirks.write_bytes((source / quirks.relative_to(root)).read_bytes())
    original = (source / QML).read_bytes()
    qml = root / QML
    qml.parent.mkdir(parents=True)
    qml.write_bytes(original)
    base = root / "run/opd2515-armada"
    base.mkdir(parents=True)
    units = root / "run/systemd/system"
    dropin = units / "armada-device-quirks.service.d/50-opd2515-sync.conf"
    user = units.parent / "user/plasma-plasmashell.service.d/50-opd2515-selection.conf"

    def stage():
        subprocess.run(["sh", STAGE, root, base, units, "/usr/bin/env"], check=True)

    stage()
    assert not user.exists() and not dropin.exists()
    (base / "diagnostic-console").touch()
    stage()
    assert "Environment=ARMADA_SYNC_SUSPEND=1" in dropin.read_text()
    assert f"BindReadOnlyPaths=-{base}/FolderView.qml:/{QML}" in user.read_text()
    before = original.decode()
    after = (base / "FolderView.qml").read_text()
    start, end = "                function close() {", "        onContainsMouseChanged:"
    assert before.count(start) == after.count(start) == 1
    assert before.split(start)[0] == after.split(start)[0]
    assert before.split(start)[1].split(end)[1] == after.split(start)[1].split(end)[1]
    assert "opacityAnimation" not in after
    assert after.index("rubberBand.visible = false") < after.index("Qt.callLater(finishClose)")
    assert after.count("rubberBand.destroy();") == 1 and qml.read_bytes() == original
    assert after.count("{") == after.count("}")
    user.unlink()
    qml.write_bytes(b"new upstream version")
    stage()
    assert not user.exists()

    # Keep all power, sleep and network accesses in this temporary fixture.
    mem, pm, nm = (root / s for s in ("mem_sleep", "pm_async", "nm-ignore"))
    env = dict(PATH=os.defpath, ARMADA_MODEL="OPPO Pad Mini OPD2515",
               ARMADA_DEVICE_DIR=str(root / "usr/lib/armada/devices"),
               ARMADA_DEVICE_ENV=str(quirks.with_name("device-env")),
               ARMADA_SLEEP_CONFIG=str(root / "sleep.conf"),
               ARMADA_MEM_SLEEP_PATH=str(mem), ARMADA_PM_ASYNC_PATH=str(pm),
               ARMADA_NM_IGNORE_SLEEP=str(nm))
    for sync in ("0", "1"):
        mem.write_text("[s2idle] deep")
        pm.write_text("1")
        nm.touch()
        subprocess.run(["bash", quirks], env=dict(env, ARMADA_SYNC_SUSPEND=sync), check=True)
        assert pm.read_text().strip() == ("0" if sync == "1" else "1")
        assert not nm.exists() and mem.read_text().strip() == "s2idle"
    print("Armada sync suspend, untouched public boot and Plasma selection checks passed")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        sys.exit("Usage: python3 -B tests/check-armada-wake.py PINNED_ROOT")
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(sys.argv[1]), Path(tmp))
