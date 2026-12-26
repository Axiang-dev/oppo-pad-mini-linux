# SPDX-License-Identifier: GPL-2.0-only
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

install = runpy.run_path(sys.argv[1])["install"]
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    lib = base / "aarch64/libvulkan_freedreno.so"
    lib.parent.mkdir()
    lib.touch()
    (base / "icd.aarch64.json").write_text(json.dumps({"ICD": {"library_path": str(lib)}}))
    settings = base / "user_settings.py"
    install(base, base)
    assert not settings.exists()
    (base / "proton").touch()
    install(base, base)
    icd = base / "adreno829.json"
    assert json.loads(icd.read_text())["ICD"]["library_path"] == "/run/host" + str(lib)
    for app, enabled, available in (("630", "1", True), ("123", "1", True),
                                    ("123", "0", True), ("630", "1", False), ("", "1", True)):
        g_session = SimpleNamespace(env={})
        with patch.dict(os.environ, SteamAppId=app, OPD2515_TURNIP=enabled), patch.object(sys, "argv", ["proton", "swarm.exe"]):
            config = {"__file__": str(settings)}
            with patch("os.path.isfile", return_value=available):
                exec(settings.read_text(), config)
            if enabled == "1" and app and available:
                assert g_session.env["VK_DRIVER_FILES"] == g_session.env["VK_ICD_FILENAMES"] == str(icd)
                assert ("1280" in sys.argv) == (app == "630")
                assert (config["user_settings"].get("TU_DEBUG") == "sysmem") == (app == "630")
            else:
                assert not g_session.env and len(sys.argv) == 2 and not config["user_settings"]
    settings.write_text("custom")
    install(base, base)
    assert settings.read_text() == "custom"
