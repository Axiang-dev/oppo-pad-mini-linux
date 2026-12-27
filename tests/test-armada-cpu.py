#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check OPD2515 with the locked upstream system_files tree, without launching Steam."""

import argparse
import hashlib
import os
from pathlib import Path
import runpy
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "lib/modules-load.d/armada-handheld.conf": "9186fa528b6873a9563a8b94d51bd1df2e059f7bf044fca127025afbd4c919d9",
    "lib/armada/armada_perf.py": "dfde400e2fc96ca7e93bd40b6b6c686d0bd34a2081ef0600169eb8b2c45bf9af",
    "libexec/armada/armada-game-launch": "a29f6a0a07fc48366072997b57931a15f1d971172c0e0f89b5f37a3e6ca68102",
    "libexec/armada/device-env": "71794e9fda1455932e9026d8443eaf8fbf84c45eb3bd7f63560564495de5422e",
    "lib/armada/devices/defaults.conf": "3e195ac299bfcb19ae6d09b13a456709052fdc9a981aa93c940494ca18e95f63",
}
ALL = list(range(8))


def stage(source, root):
    for relative, expected in PINS.items():
        data = (source / "usr" / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"wrong upstream version: {relative}")
        target = root / "usr" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (root / "etc/modules-load.d").mkdir(parents=True)
    (root / "usr/lib/os-release").write_text("ID=armada\n")
    subprocess.run([sys.executable, ROOT / "armada/stage-opd2515-profile.py", root], check=True)


def check(root):
    lib = root / "usr/lib/armada"
    helpers = root / "usr/libexec/armada"
    sys.path.insert(0, str(lib))
    import armada_perf as perf

    perf.DEVICE_ENV_HELPER = str(helpers / "device-env")
    perf.online_cpus = lambda: ALL.copy()
    stubs = {f"armada_{name}": Mock() for name in ("fex_thunks", "game_tweaks", "turnip")}
    with patch.dict(sys.modules, stubs), patch.object(sys, "path", sys.path.copy()):
        launch = runpy.run_path(str(helpers / "armada-game-launch"))["apply_perf"]

    env = dict(PATH=os.defpath, ARMADA_DEVICE_DIR=str(lib / "devices"),
               ARMADA_MODEL="OPPO Pad Mini OPD2515", ARMADA_SLEEP_CONFIG=os.devnull,
               ARMADA_MEM_SLEEP_PATH=os.devnull)
    with patch.dict(os.environ, env, clear=True):
        profile = perf.device_env()
        assert profile["ARMADA_SOC_CLASS"] == "SM8845"
        assert not any(profile[key] for key in (
            "ARMADA_LITTLE_CORES", "ARMADA_IRQ_CORES", "ARMADA_GPU_STOCK_MAX_MHZ"))
        for preset, expected in (("prime", [6, 7]), ("big", ALL), ("little", ALL), ("all", ALL)):
            assert perf.resolve_cores(preset) == expected
            assert perf.sanitize_perf({"gamescopeCores": preset})["gamescopeCores"] == expected

    full = "8:0,1,2,3,4,5,6,7"
    cases = [
        ({}, ALL, None),
        ({"cores": "all"}, ALL, full),
        ({"cores": "big"}, ALL, full),
        ({"cores": "little"}, ALL, full),
        ({"cores": "prime"}, [6, 7], "2:6,7"),
        ({"cores": "prime", "scheduler": "cosmos"}, ALL, "2:6,7"),
        ({"cores": "prime", "wineTopology": False}, [6, 7], None),
        ({"cores": "prime", "env": {"PROTON_CPU_TOPOLOGY": "1:7"}}, [6, 7], "1:7"),
        ({"cores": "2,4"}, [2, 4], "2:2,4"),
        ({"cores": "8"}, ALL, None),
    ]
    for settings, affinity, topology in cases:
        with patch.dict(os.environ, env, clear=True), patch.object(socket, "socket"), \
                patch.object(os, "sched_setaffinity") as bind:
            launch(settings, "test")
            bind.assert_called_once_with(0, affinity)
            for key in ("WINE_CPU_TOPOLOGY", "PROTON_CPU_TOPOLOGY"):
                assert os.getenv(key) == topology, (settings, key, os.getenv(key))
    print(f"Upstream Armada CPU checks passed: 4 Gamescope presets, {len(cases)} launch cases")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("system_files", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("run without Python optimization")
    with TemporaryDirectory() as work:
        root = Path(work)
        stage(args.system_files, root)
        check(root)
