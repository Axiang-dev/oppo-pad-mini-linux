#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the pinned upstream daemon on a temporary copy and fake sysfs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
import os
import runpy
import shutil
import sys

HERE = Path(__file__).resolve().parents[1]
# Frequency tables observed on #194. Test inputs only.
TABLES = {
    "policy0": "384000 556800 691200 806400 902400 1036800 1152000 1267200 1401600 1555200 1651200 "
               "1747200 1900800 2016000 2188800 2265600 2361600 2476800 2611200 2707200 2841600 3033600 3129600 3321600",
    "policy6": "384000 556800 806400 921600 1017600 1152000 1248000 1382400 1497600 1651200 1862400 "
               "1996800 2112000 2227200 2476800 2688000 2841600 2995200 3091200 3244800 3436800",
}
GPU = "195 301 403 496 589 660 714 732 795 891 975 1025 1075 1150 1225"


def check(source, root):
    perf = runpy.run_path(str(HERE / "armada/stage-opd2515-performance.py"))
    cpu = runpy.run_path(str(HERE / "tests/test-armada-cpu.py"))
    cpu["stage"](source, root)
    for name in (*perf["INPUTS"], "usr/bin/kdialog"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, root / name)
    (root / "usr/share/applications").mkdir()
    shutil.copytree(source / perf["DEVICES"], root / perf["DEVICES"])
    perf["stage"](root)
    perf["stage"](root)
    lib = root / "usr/lib/armada"
    helpers = root / "usr/libexec/armada"
    sys.path.insert(0, str(lib))
    import armada_perf
    with patch.object(sys, "path", sys.path.copy()):
        cls = runpy.run_path(str(helpers / "armada-powerd"))["ArmadaPower"]
    # Bypass __init__, which would discover the real system and start the daemon.
    d = cls.__new__(cls)
    g = cls.parse_config.__globals__
    g["FACTORY_CONFIG_FILE"] = root / "usr/share/armada/power-profiles.conf"
    g["CONFIG_FILE"] = root / "etc/armada/power-profiles.conf"
    g["restore_factory_config"] = Mock(side_effect=AssertionError("factory reset requested"))
    with patch.dict(os.environ, dict(PATH=os.defpath, ARMADA_DEVICE_ENV=str(helpers / "device-env"),
                    ARMADA_MODEL="OPPO Pad Mini OPD2515", ARMADA_DEVICE_DIR=str(lib / "devices"),
                    ARMADA_SLEEP_CONFIG=os.devnull, ARMADA_MEM_SLEEP_PATH=os.devnull), clear=True):
        d.env = g["shell_env"]()
    assert d.cpu_device_class() == "SM8845"
    d.load_config()
    menu = runpy.run_path(str(helpers / "opd2515-power.py"))
    assert tuple(d.label_for(pid) for pid in g["PROFILES"]) == menu["PROFILES"]
    assert [d.profile_for_label(label) for label in menu["PROFILES"]] == g["PROFILES"]
    d.apply_underclock_refs()
    d.cpu_policies = []
    for policy, table in TABLES.items():
        p = root / policy
        p.mkdir()
        d.cpu_policies.append(p)
        (p / "scaling_available_frequencies").write_text(table)
        (p / "scaling_available_governors").write_text("schedutil performance conservative")
    d.gpu = root / "3d00000.gpu"
    d.gpu.mkdir()
    (d.gpu / "available_frequencies").write_text(" ".join(str(int(n)*1000000) for n in GPU.split()))
    d.gpu_level, d.manual_gpu_clock, d.gpu_manual_shown = "auto", 0, {}
    d.connection, d.fan_pwm, d.suspend_save = None, None, {}
    d.fan_tick = lambda: None

    def write(path, value):
        assert path.parent in [*d.cpu_policies, d.gpu]
        path.write_text(str(value))
        return True

    g["write_text"] = write
    for name, caps, gpu, governor in [
        ("eco", (2016000, 2227200), (195, 975), "conservative"),
        ("performance", (3321600, 3436800), (1225, 1225), "performance"),
        ("balanced", (3321600, 3436800), (195, 1225), "conservative"),
    ]:
        d.profile = name
        d.apply_profile()
        d.suspend()
        assert int((d.gpu / "max_freq").read_text()) == 195000000
        assert all(int((p / "scaling_max_freq").read_text()) == 384000 for p in d.cpu_policies)
        d.resume()
        assert all((p / "scaling_governor").read_text() == governor for p in d.cpu_policies)
        assert tuple(int((p / "scaling_max_freq").read_text()) for p in d.cpu_policies) == caps
        assert tuple(int((d.gpu / k).read_text()) // 1000000 for k in ("min_freq", "max_freq")) == gpu
        assert (d.gpu / "governor").read_text() == "simple_ondemand"
        print(name, caps, gpu, "resume OK")
    g["STATE_FILE"] = root / "var/lib/armada/powerd.state"
    d.profile, d.gpu_level, d.manual_gpu_clock = "eco", "manual", 590
    d.save_state()
    d.profile, d.gpu_level, d.manual_gpu_clock = "balanced", "auto", 0
    d.load_state()
    assert (d.profile, d.gpu_level, d.manual_gpu_clock) == ("eco", "manual", 590)
    d.apply_profile()
    assert (d.gpu / "governor").read_text() == "userspace"
    assert int((d.gpu / "max_freq").read_text()) == 589000000


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        sys.exit("Usage: python3 -B tests/check-armada-power.py PINNED_ARMADA_ROOT")
    with TemporaryDirectory() as work:
        check(Path(sys.argv[1]), Path(work))
