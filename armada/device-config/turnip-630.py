# SPDX-License-Identifier: GPL-2.0-only
import json
from pathlib import Path

TURNIP = Path("/usr/share/armada/turnip/devel")
PROTON = Path("/var/home/armada/.local/share/Steam/steamapps/common/Proton 11.0 (ARM64)")
SETTINGS = '''# OPD2515 Alien Swarm
import os
import sys

user_settings = {}
if os.environ.get("SteamAppId") == "630":
    import __main__
    icd = os.path.join(os.path.dirname(__file__), "adreno829.json")
    user_settings.update(TU_DEBUG="sysmem", VK_DRIVER_FILES=icd)
    # Proton keeps inherited Vulkan variables ahead of user_settings.
    for key in ("VK_DRIVER_FILES", "VK_ICD_FILENAMES"):
        __main__.g_session.env[key] = icd
    if any(arg.lower().endswith("swarm.exe") for arg in sys.argv):
        sys.argv.extend("-windowed -noborder -w 1280 -h 720 -nod3d9ex +mat_queue_mode 0".split())
'''


def install(proton, turnip):
    settings = proton / "user_settings.py"
    manifest = turnip / "icd.aarch64.json"
    library = turnip / "aarch64/libvulkan_freedreno.so"
    if not all(path.is_file() for path in (proton / "proton", manifest, library)):
        return
    if settings.exists() or settings.is_symlink():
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
    with settings.open("x") as stream:
        stream.write(SETTINGS)


if __name__ == "__main__":
    install(PROTON, TURNIP)
