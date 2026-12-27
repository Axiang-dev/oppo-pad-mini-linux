# SPDX-License-Identifier: GPL-2.0-only
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

helper = runpy.run_path(sys.argv[1])
install = helper["install"]
choices = {"default": "devel", "124": "winnative", "125": "stable", "126": None}
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    turnip = base / "devel"
    lib = turnip / "aarch64/libvulkan_freedreno.so"
    lib.parent.mkdir(parents=True)
    lib.touch()
    (turnip / "icd.aarch64.json").write_text(json.dumps({"ICD": {"library_path": str(lib)}}))
    settings = base / "user_settings.py"
    install(base, turnip, choices, base / "missing")
    assert not settings.exists()
    (base / "proton").touch()
    install(base, turnip, choices, base / "missing")
    icd = base / "adreno829.json"
    assert json.loads(icd.read_text())["ICD"]["library_path"] == "/run/host" + str(lib)
    for app, enabled, available in (("630", "1", True), ("123", "1", True),
                                    ("123", "0", True), ("123", "1", False), ("", "1", True)):
        g_session = SimpleNamespace(env={})
        with patch.dict(os.environ, clear=True, SteamAppId=app, OPD2515_TURNIP=enabled), patch.object(sys, "argv", ["proton", "swarm.exe"]):
            config = {"__file__": str(settings)}
            with patch("os.path.isfile", return_value=available):
                exec(settings.read_text(), config)
            if enabled == "1" and app and available:
                assert g_session.env["VK_DRIVER_FILES"] == g_session.env["VK_ICD_FILENAMES"] == str(icd)
                assert ("1280" in sys.argv) == (app == "630")
                assert (config["user_settings"].get("TU_DEBUG") == "sysmem") == (app == "630")
            else:
                assert not g_session.env and len(sys.argv) == 2 and not config["user_settings"]
    other = base / "winnative/aarch64/libvulkan_freedreno.so"
    other.parent.mkdir(parents=True)
    other.touch()
    (base / "winnative/icd.aarch64.json").write_text(json.dumps({"ICD": {"library_path": str(other)}}))
    stable = base / "stable.json"
    stable.write_text(json.dumps({"ICD": {"library_path": "/usr/lib64/libvulkan_freedreno.so"}}))
    original = Path.is_file
    with patch.object(Path, "is_file", lambda p: str(p) == "/usr/lib64/libvulkan_freedreno.so" or original(p)):
        read = Path.read_bytes
        with patch.object(Path, "read_bytes", lambda p: b"future" if str(p) == "/usr/lib64/libvulkan_freedreno.so" else read(p)):
            install(base, turnip, choices, stable)
    prefix = "/usr/lib/pressure-vessel/overrides/share/vulkan/icd.d/"
    default = prefix + "lvp_icd.aarch64.json:" + prefix + "freedreno_icd.aarch64.json"
    for app, inherited, target in (
            ("123", default, "adreno829.json"), ("124", default, "adreno829-winnative.json"),
            ("125", default, "adreno829-stable.json"), ("126", default, None),
            ("630", "/custom.json", None), ("630", prefix + "icd.aarch64.json", None)):
        g_session = SimpleNamespace(env={"VK_DRIVER_FILES": inherited})
        with patch.dict(os.environ, clear=True, SteamAppId=app), patch("os.path.isfile", return_value=True):
            exec(settings.read_text(), {"__file__": str(settings)})
        if target:
            assert g_session.env["VK_DRIVER_FILES"] == g_session.env["VK_ICD_FILENAMES"] == str(base / target)
        else:
            assert g_session.env == {"VK_DRIVER_FILES": inherited}
    settings.write_text("custom")
    install(base, turnip, choices, base / "missing")
    assert settings.read_text() == "custom"

resolve = helper["supported_choices"]
with patch.object(Path, "read_bytes", return_value=b"test"), patch("hashlib.sha256") as digest:
    digest.return_value.hexdigest.return_value = helper["UNSUPPORTED_STABLE"]
    assert resolve(choices, {"stable", "winnative", "devel"}) == {**choices, "125": "devel"}
    assert resolve(choices, {"stable"})["125"] == "stable"
    assert resolve(choices, {"devel"})["125"] is None
