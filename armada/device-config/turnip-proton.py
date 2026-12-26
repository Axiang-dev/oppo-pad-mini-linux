# SPDX-License-Identifier: GPL-2.0-only
import hashlib
import json
import tempfile
from pathlib import Path

TURNIP = Path("/usr/share/armada/turnip/devel")
PROTON = Path("/var/home/armada/.local/share/Steam/steamapps/common/Proton 11.0 (ARM64)")
# Only migrate byte-identical configurations from the device trial and first staging script.
PREVIOUS = {
    "d8a3bcfd0753e8dd7305441820d5ba83d5d22235046822311a4af985120dcd55",
    "6e4405cd259c75247d8ebbeef6474f519aae2dc8f4ed4c2b60a7f38136b9e9fe",
}
SETTINGS = '''# OPD2515 ARM Proton Turnip selection
import os
import sys

user_settings = {}
app = os.environ.get("SteamAppId", "")
icd = os.path.join(os.path.dirname(__file__), "adreno829.json")
lib = "/run/host/usr/share/armada/turnip/devel/aarch64/libvulkan_freedreno.so"
if (app.isdecimal() and app != "0" and os.environ.get("OPD2515_TURNIP") != "0"
        and os.path.isfile(icd) and os.path.isfile(lib)):
    import __main__
    user_settings["VK_DRIVER_FILES"] = icd
    # Proton keeps inherited Vulkan variables ahead of user_settings.
    for key in ("VK_DRIVER_FILES", "VK_ICD_FILENAMES"):
        __main__.g_session.env[key] = icd
    if app == "630":
        user_settings["TU_DEBUG"] = "sysmem"
    if app == "630" and any(arg.lower().endswith("swarm.exe") for arg in sys.argv):
        sys.argv.extend("-windowed -noborder -w 1280 -h 720 -nod3d9ex +mat_queue_mode 0".split())
'''


def install(proton, turnip):
    settings = proton / "user_settings.py"
    manifest = turnip / "icd.aarch64.json"
    library = turnip / "aarch64/libvulkan_freedreno.so"
    if not all(path.is_file() for path in (proton / "proton", manifest, library)):
        return
    def managed():
        return (not settings.is_symlink() and settings.is_file()
                and hashlib.sha256(settings.read_bytes()).hexdigest() in PREVIOUS)

    if settings.is_symlink() or (settings.exists() and not managed()):
        return
    data = json.loads(manifest.read_text())
    if data["ICD"]["library_path"] != str(library):
        raise ValueError("Unexpected Turnip library path")
    data["ICD"]["library_path"] = "/run/host" + str(library)
    target = proton / "adreno829.json"
    if target.exists() or target.is_symlink():
        if target.is_symlink() or not target.is_file() or json.loads(target.read_text()) != data:
            return
    else:
        with target.open("x") as stream:
            json.dump(data, stream)
    with tempfile.NamedTemporaryFile(mode="w", dir=proton, delete=False) as stream:
        staged = Path(stream.name)
        stream.write(SETTINGS)
    try:
        if managed():
            staged.replace(settings)
        elif not settings.exists():
            settings.hardlink_to(staged)
    finally:
        staged.unlink(missing_ok=True)


if __name__ == "__main__":
    install(PROTON, TURNIP)
