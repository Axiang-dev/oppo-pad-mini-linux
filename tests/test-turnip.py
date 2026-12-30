# SPDX-License-Identifier: GPL-2.0-only
import hashlib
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
    elf = b"\x7fELF\x02\x01\x01" + bytes(9) + b"\x03\x00\xb7\x00" + bytes(48)
    lib.write_bytes(elf + b"devel")
    future = base / "stable.so"
    future.write_bytes(elf + b"stable")
    system = "/usr/lib64/libvulkan_freedreno.so"

    def execute(config):
        def host_open(name, *args, **kwargs):
            path = str(name).removeprefix("/run/host")
            return open(future if path == system else path, *args, **kwargs)

        config["open"] = host_open
        exec(settings.read_text(), config)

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
                execute(config)
            if enabled == "1" and app and available:
                assert g_session.env["VK_DRIVER_FILES"] == g_session.env["VK_ICD_FILENAMES"] == str(icd)
                assert ("1280" in sys.argv) == (app == "630")
                assert (config["user_settings"].get("TU_DEBUG") == "sysmem") == (app == "630")
            else:
                assert not g_session.env and len(sys.argv) == 2 and not config["user_settings"]
    other = base / "winnative/aarch64/libvulkan_freedreno.so"
    other.parent.mkdir(parents=True)
    other.write_bytes(elf + b"winnative")
    (base / "winnative/icd.aarch64.json").write_text(json.dumps({"ICD": {"library_path": str(other)}}))
    stable = base / "stable.json"
    stable.write_text(json.dumps({"ICD": {"library_path": "/usr/lib64/libvulkan_freedreno.so"}}))
    original = Path.is_file
    with patch.object(Path, "is_file", lambda p: str(p) == "/usr/lib64/libvulkan_freedreno.so" or original(p)):
        original_open = Path.open
        with patch.object(Path, "open", lambda p, *a, **kw: original_open(future if str(p) == system else p, *a, **kw)):
            install(base, turnip, choices, stable)
    prefix = "/usr/lib/pressure-vessel/overrides/share/vulkan/icd.d/"
    default = prefix + "lvp_icd.aarch64.json:" + prefix + "freedreno_icd.aarch64.json"
    for app, inherited, target in (
            ("123", default, "adreno829.json"), ("124", default, "adreno829-winnative.json"),
            ("125", default, "adreno829-stable.json"), ("126", default, None),
            ("630", "/custom.json", None), ("630", prefix + "icd.aarch64.json", None)):
        g_session = SimpleNamespace(env={"VK_DRIVER_FILES": inherited})
        with patch.dict(os.environ, clear=True, SteamAppId=app), patch("os.path.isfile", return_value=True):
            execute({"__file__": str(settings)})
        if target:
            assert g_session.env["VK_DRIVER_FILES"] == g_session.env["VK_ICD_FILENAMES"] == str(base / target)
        else:
            assert g_session.env == {"VK_DRIVER_FILES": inherited}

    # Mirror the official launcher's ID precedence, including non-Steam
    # shortcuts. An old SteamAppId must not leak 630's workarounds.
    for ids, target in (
            ({"STEAM_COMPAT_APP_ID": " 124 ", "SteamAppId": "630"}, "adreno829-winnative.json"),
            ({"STEAM_COMPAT_APP_ID": "0", "SteamAppId": "125", "SteamGameId": "630"}, "adreno829-stable.json"),
            ({"SteamAppId": "unknown", "SteamGameId": "123"}, "adreno829.json"),
            ({"STEAM_COMPAT_APP_ID": "0", "SteamGameId": "0"}, None)):
        g_session = SimpleNamespace(env={})
        with patch.dict(os.environ, ids, clear=True), patch("os.path.isfile", return_value=True):
            config = {"__file__": str(settings)}
            execute(config)
            assert not config["user_settings"]
            assert g_session.env.get("VK_DRIVER_FILES") == (str(base / target) if target else None)
    g_session = SimpleNamespace(env={"VK_DRIVER_FILES": default, "VK_ICD_FILENAMES": default})
    with patch.dict(os.environ, clear=True, SteamAppId="123", VK_ICD_FILENAMES="/mine.json"):
        execute({"__file__": str(settings)})
    assert g_session.env == {"VK_DRIVER_FILES": "/mine.json", "VK_ICD_FILENAMES": "/mine.json"}

    def launch(app, args=(), inherited=None, session=None, available=lambda path: True):
        config = {"__file__": str(settings)}
        argv = ["proton", *args]
        game = SimpleNamespace(env=dict(session or {}))
        with patch.object(sys.modules["__main__"], "g_session", game), \
                patch.dict(os.environ, inherited or {}, clear=True, SteamAppId=app), \
                patch.object(sys, "argv", argv), patch("os.path.isfile", side_effect=available):
            execute(config)
        return game.env, argv[1:], config["user_settings"]

    # Keep manual display, D3D and queue options independent of each other.
    manual = [r"games\Swarm.EXE", "-FULLSCREEN", "-width", "1920", "-height", "1080",
              "-d3d9ex", "+mat_queue_mode", "2"]
    for inherited, session in (({"TU_DEBUG": "gmem"}, {}), ({}, {"TU_DEBUG": ""})):
        env, argv, overrides = launch("630", manual, inherited, session)
        assert argv == manual and not overrides
        assert env.get("TU_DEBUG") == session.get("TU_DEBUG")
    for arg in ("-W=1920", "-h", "-window", "-noborder", "+mat_setvideomode"):
        _, argv, _ = launch("630", ["swarm.exe", arg])
        assert argv == ["swarm.exe", arg, "-nod3d9ex", "+mat_queue_mode", "0"]
    _, argv, _ = launch("630", ["swarm.exe", "-nod3d9ex", "+MAT_QUEUE_MODE=1"])
    assert argv[3:] == "-windowed -noborder -w 1280 -h 720".split()
    assert launch("630", ["other-swarm.exe"])[1] == ["other-swarm.exe"]
    assert launch("630", ["swarm.exe"], session={"OPD2515_TURNIP": "0"}) == (
        {"OPD2515_TURNIP": "0"}, ["swarm.exe"], {})

    # The Armada launcher sets a per-driver vkd3d cache. Keep custom paths
    # and still select Turnip if a new cache directory cannot be created.
    for app, driver in (("123", "devel"), ("124", "winnative")):
        g_session = SimpleNamespace(env={"STEAM_COMPAT_SHADER_PATH": str(base)})
        with patch.dict(os.environ, clear=True, SteamAppId=app), patch("os.path.isfile", return_value=True):
            execute({"__file__": str(settings)})
        cache = base / ("vkd3d-" + hashlib.sha256(driver.encode()).hexdigest()[:16])
        assert g_session.env["VKD3D_SHADER_CACHE_PATH"] == str(cache) and cache.is_dir()
    for override in ({}, {"VKD3D_SHADER_CACHE_PATH": "/custom"}):
        g_session = SimpleNamespace(env={"STEAM_COMPAT_SHADER_PATH": str(base), **override})
        with patch.dict(os.environ, clear=True, SteamAppId="124"), patch("os.path.isfile", return_value=True), \
                patch("os.makedirs", side_effect=PermissionError):
            execute({"__file__": str(settings)})
        assert g_session.env.get("VKD3D_SHADER_CACHE_PATH") == override.get("VKD3D_SHADER_CACHE_PATH")
        assert g_session.env["VK_DRIVER_FILES"] == str(base / "adreno829-winnative.json")

    policy = base / "opd2515-turnip.json"
    manifest = turnip / "icd.aarch64.json"
    original_data = json.loads(manifest.read_text())
    # An edit after staging must not redirect games to a different library.
    win = base / "adreno829-winnative.json"
    saved = win.read_bytes()
    win.write_bytes(icd.read_bytes())
    env, _, _ = launch("124", session={"STEAM_COMPAT_SHADER_PATH": str(base)})
    assert env["VK_DRIVER_FILES"] == str(icd)
    assert env["VKD3D_SHADER_CACHE_PATH"] == str(base / ("vkd3d-" + hashlib.sha256(b"devel").hexdigest()[:16]))
    assert launch("124", session={"VK_DRIVER_FILES": "/custom.json"})[0] == {"VK_DRIVER_FILES": "/custom.json"}
    win.unlink()
    backup = base / "backup.json"
    backup.write_bytes(saved)
    win.symlink_to(backup)
    assert launch("124")[0]["VK_DRIVER_FILES"] == str(icd)
    win.unlink()
    assert launch("124")[0]["VK_DRIVER_FILES"] == str(icd)
    backup.rename(win)
    assert launch("123", available=lambda path: path != "/run/host" + str(lib))[0]["VK_DRIVER_FILES"] == str(win)
    assert launch("124", available=lambda path: not path.startswith("/run/host/"))[0] == {}
    for broken in ("{", "{}", '{"ICD":{"library_path":"/wrong"}}'):
        manifest.write_text(broken)
        install(base, turnip, choices, base / "missing")
        result = json.loads(policy.read_text())
        assert result["default"] == result["124"] == result["125"] == "winnative"
        assert result["126"] is None
        # Preserve ownership for a future refresh, without considering the
        # obsolete Devel manifest if WinNative disappears in the meantime.
        assert "devel" in result["_icds"] and "devel" not in result["_available"]
        assert launch("123", available=lambda path: path != str(win))[0] == {}
    # Upgrade a legacy copy that differs only in JSON indentation.
    manifest.write_text(json.dumps(original_data))
    legacy = json.loads(icd.read_text())
    pretty = json.dumps(legacy, indent=4).encode()
    icd.write_bytes(pretty)
    policy.unlink()
    install(base, turnip, choices, base / "missing")
    assert icd.read_bytes() == pretty
    assert launch("630")[0]["VK_DRIVER_FILES"] == str(icd)
    assert launch("124")[0]["VK_DRIVER_FILES"] == str(win)
    assert launch("125")[0]["VK_DRIVER_FILES"] == str(icd)
    original_lib = lib.read_bytes()
    lib.write_bytes(elf + b"changed after staging")
    assert launch("630")[0]["VK_DRIVER_FILES"] == str(win)
    for bad in (b"", bytes(128), elf[:36], elf[:18] + bytes(50)):
        lib.write_bytes(bad)
        install(base, turnip, choices, base / "missing")
        assert json.loads(policy.read_bytes())["_available"] == ["winnative"]
        assert launch("630")[0]["VK_DRIVER_FILES"] == str(win)
    lib.write_bytes(original_lib)
    with patch.dict(install.__globals__, {"UNSUPPORTED_STABLE": hashlib.sha256(original_lib).hexdigest()}):
        install(base, turnip, choices, base / "missing")
        assert "devel" not in json.loads(policy.read_bytes())["_available"]
    install(base, turnip, choices, base / "missing")
    assert launch("630")[0]["VK_DRIVER_FILES"] == str(icd)
    original_data["ICD"]["api_version"] = "1.4.400"
    manifest.write_text(json.dumps(original_data))
    install(base, turnip, choices, base / "missing")
    assert json.loads(icd.read_text())["ICD"]["api_version"] == "1.4.400"
    assert json.loads(policy.read_text())["default"] == "devel"
    icd.write_text("custom")
    install(base, turnip, choices, base / "missing")
    assert icd.read_text() == "custom" and json.loads(policy.read_text())["default"] == "winnative"
    settings.write_text("custom")
    install(base, turnip, choices, base / "missing")
    assert settings.read_text() == "custom"

resolve = helper["supported_choices"]
assert resolve(choices, {"winnative", "devel"}) == {**choices, "125": "devel"}
assert resolve(choices, set())["125"] is None
assert resolve(choices, {"winnative"})["125"] == "winnative"
assert resolve(choices, {"devel"})["125"] == "devel"
assert resolve({"default": "user:mine"}, {"devel"}) == {"default": None}
print("Turnip selection, legacy manifests, library changes and fallback passed")
