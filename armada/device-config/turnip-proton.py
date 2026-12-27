# SPDX-License-Identifier: GPL-2.0-only
import hashlib
import json
import tempfile
from pathlib import Path

TURNIP = Path("/usr/share/armada/turnip/devel")
PROTON = Path("/var/home/armada/.local/share/Steam/steamapps/common/Proton 11.0 (ARM64)")
# Only migrate byte-identical configurations from the device trial and first staging script.
PREVIOUS = {
    "3f1620f40299edad01260b0487cf8e1bda5aebb55c4679833cfd6a463a8872df",
    "d8a3bcfd0753e8dd7305441820d5ba83d5d22235046822311a4af985120dcd55",
    "6e4405cd259c75247d8ebbeef6474f519aae2dc8f4ed4c2b60a7f38136b9e9fe",
}
SETTINGS = '''# OPD2515 ARM Proton Turnip selection
import json
import os
import sys

user_settings = {}
app = os.environ.get("SteamAppId", "")
keys = ("VK_DRIVER_FILES", "VK_ICD_FILENAMES")


def runtime_defaults(value):
    # SteamLinuxRuntime_4-arm64 fills both variables with its discovery list.
    # A selected driver also passes through pressure-vessel, as a single ICD.
    prefix = "/usr/lib/pressure-vessel/overrides/share/vulkan/icd.d/"
    names = value.split(":")
    return (prefix + "freedreno_icd.aarch64.json" in names
            and prefix + "lvp_icd.aarch64.json" in names
            and all(name.startswith(prefix) and name.endswith("_icd.aarch64.json")
                    for name in names))


def choose(env):
    if any(k in source and not runtime_defaults(source[k])
           for source in (os.environ, env) for k in keys):
        return
    base = os.path.dirname(__file__)
    try:
        with open(os.path.join(base, "opd2515-turnip.json")) as stream:
            choices = json.load(stream)
        name = choices.get(app, choices["default"])
        if name not in ("stable", "devel", "winnative"):
            return
        icd = os.path.join(base, "adreno829" + ("" if name == "devel" else "-" + name) + ".json")
        with open(icd) as stream:
            lib = json.load(stream)["ICD"]["library_path"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return
    if isinstance(lib, str) and os.path.isfile(icd) and os.path.isfile(lib):
        for key in keys:
            env[key] = icd


if app.isdecimal() and app != "0" and os.environ.get("OPD2515_TURNIP") != "0":
    import __main__
    choose(__main__.g_session.env)
    if app == "630" and "TU_DEBUG" not in __main__.g_session.env:
        user_settings["TU_DEBUG"] = "sysmem"
    if app == "630" and any(arg.lower().endswith("swarm.exe") for arg in sys.argv):
        sys.argv.extend("-windowed -noborder -w 1280 -h 720 -nod3d9ex +mat_queue_mode 0".split())
'''


def driver_choices(tweaks):
    # Resolve policy on the host, where Armada sees /etc and factory defaults.
    # Store no game environment, command lines, or custom library paths.
    data = tweaks.load()

    def pick(app):
        name = tweaks.merged_settings(data, app).get("turnipDriver")
        if not name:
            return "devel"
        return name if name in ("stable", "devel", "winnative") else None

    choices = {"default": pick(None)}
    for app in data["games"]:
        if app.isdecimal():
            choices[app] = pick(app)
    return choices


def write_atomic(path, content):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        staged = Path(stream.name)
        stream.write(content)
    try:
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


# #194 vulkaninfo under SteamLinuxRuntime_4-arm64 rejected this exact
# system Mesa 26.2.6 library. Re-evaluate Stable when the package changes.
UNSUPPORTED_STABLE = "57af6f7906b117d8ddf3b6605db8e46ac1afd7b13e0dffd19906c0b4deeb17c1"


def supported_choices(choices, available):
    resolved = {k: v if v in available else None for k, v in choices.items()}
    if "stable" in resolved.values() and "devel" in available:
        library = Path("/usr/lib64/libvulkan_freedreno.so")
        if hashlib.sha256(library.read_bytes()).hexdigest() == UNSUPPORTED_STABLE:
            print("OPD2515: installed Stable cannot enumerate Adreno 829, using Devel")
            return {k: "devel" if v == "stable" else v for k, v in resolved.items()}
    return resolved


def install(proton, turnip, choices, stable=Path("/usr/share/vulkan/icd.d/freedreno_icd.aarch64.json")):
    settings = proton / "user_settings.py"
    if not (proton / "proton").is_file():
        return

    def managed():
        return (not settings.is_symlink() and settings.is_file()
                and hashlib.sha256(settings.read_bytes()).hexdigest() in PREVIOUS)

    current = not settings.is_symlink() and settings.is_file() and settings.read_bytes() == SETTINGS.encode()
    if settings.is_symlink() or (settings.exists() and not current and not managed()):
        return
    available = set()
    for name in ("devel", "winnative", "stable"):
        source = turnip.parent / name
        manifest = stable if name == "stable" else source / "icd.aarch64.json"
        if not manifest.is_file():
            continue
        data = json.loads(manifest.read_text())
        library = Path(data["ICD"]["library_path"])
        expected = (Path("/usr/lib64/libvulkan_freedreno.so") if name == "stable"
                    else source / "aarch64/libvulkan_freedreno.so")
        if library != expected:
            raise ValueError("Unexpected Turnip library path")
        if not library.is_file():
            continue
        data["ICD"]["library_path"] = "/run/host" + str(library)
        target = proton / ("adreno829.json" if name == "devel" else f"adreno829-{name}.json")
        if target.exists() or target.is_symlink():
            if target.is_symlink() or not target.is_file() or json.loads(target.read_text()) != data:
                continue
        else:
            with target.open("x") as stream:
                json.dump(data, stream)
        available.add(name)
    policy = proton / "opd2515-turnip.json"
    if policy.is_symlink() or (policy.exists() and not policy.is_file()):
        return
    write_atomic(policy, json.dumps(supported_choices(choices, available)))
    if current:
        return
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
    import sys
    sys.path.insert(0, "/usr/lib/armada")
    import armada_game_tweaks
    install(PROTON, TURNIP, driver_choices(armada_game_tweaks))
