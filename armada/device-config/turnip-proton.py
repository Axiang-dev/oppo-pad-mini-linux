# SPDX-License-Identifier: GPL-2.0-only
import hashlib
import json
import tempfile
from pathlib import Path

TURNIP = Path("/usr/share/armada/turnip/devel")
PROTON = Path("/var/home/armada/.local/share/Steam/steamapps/common/Proton 11.0 (ARM64)")
# Only migrate byte-identical configurations from earlier tablet helpers.
PREVIOUS = {
    "300c0f8fb8acb70afcaae73a62282c0e17285c79d8e5e4fea235c9f1fd822404",
    "90cc339b2651f7ef4770980b9e47ebfde99276c37d274c56adf115d925ce43cf",
    "3f1620f40299edad01260b0487cf8e1bda5aebb55c4679833cfd6a463a8872df",
    "d8a3bcfd0753e8dd7305441820d5ba83d5d22235046822311a4af985120dcd55",
    "6e4405cd259c75247d8ebbeef6474f519aae2dc8f4ed4c2b60a7f38136b9e9fe",
    "edf389bd05b242bca833df4f4808a17bcfecd873879077f365543e1118eeb0dd",
}
SETTINGS = r'''# OPD2515 ARM Proton Turnip selection
import hashlib
import json
import os
import sys

user_settings = {}
keys = ("VK_DRIVER_FILES", "VK_ICD_FILENAMES")


def appid():
    # Same precedence as Armada's armada-game-launch, including shortcuts.
    for key in ("STEAM_COMPAT_APP_ID", "SteamAppId", "SteamGameId"):
        value = os.environ.get(key, "").strip()
        if value.isdigit() and value != "0":
            return value
    return None


def runtime_defaults(value):
    # SteamLinuxRuntime_4-arm64 fills both variables with its discovery list.
    # A selected driver also passes through pressure-vessel, as a single ICD.
    prefix = "/usr/lib/pressure-vessel/overrides/share/vulkan/icd.d/"
    names = value.split(":")
    return (prefix + "freedreno_icd.aarch64.json" in names
            and prefix + "lvp_icd.aarch64.json" in names
            and all(name.startswith(prefix) and name.endswith("_icd.aarch64.json")
                    for name in names))


def select_driver():
    base = os.path.dirname(__file__)
    policy = os.path.join(base, "opd2515-turnip.json")
    if os.path.islink(policy) or not os.path.isfile(policy):
        return None
    try:
        with open(policy) as stream:
            choices = json.load(stream)
        preferred = choices.get(app, choices["default"])
        active = choices["_available"]
        digests = choices["_icds"]
        libraries = choices["_libraries"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if (preferred not in ("stable", "devel", "winnative")
            or not isinstance(active, list) or not isinstance(digests, dict)
            or not isinstance(libraries, dict)):
        return None
    # A package update or a local edit may have invalidated the selected
    # ICD since staging. Only fall back to another intact, current manifest.
    for name in dict.fromkeys((preferred, "devel", "winnative")):
        if name not in active:
            continue
        icd = os.path.join(base, "adreno829" + ("" if name == "devel" else "-" + name) + ".json")
        if os.path.islink(icd) or not os.path.isfile(icd):
            continue
        try:
            with open(icd, "rb") as stream:
                content = stream.read()
            if hashlib.sha256(content).hexdigest() != digests.get(name):
                continue
            lib = json.loads(content)["ICD"]["library_path"]
            if isinstance(lib, str) and lib.startswith("/run/host/") and os.path.isfile(lib):
                with open(lib, "rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() == libraries.get(name):
                        return name, icd
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return None


def choose(env):
    # A loader prefers VK_DRIVER_FILES even if a user selected a driver
    # via VK_ICD_FILENAMES. Never let the runtime list mask that choice.
    explicit = {}
    for source in (os.environ, env):
        for key in keys:
            if key in source and not runtime_defaults(source[key]):
                explicit[key] = source[key]
    if explicit:
        env.update(explicit)
        if len(explicit) == 1:
            for key in keys:
                if key in env and key not in explicit:
                    env[key] = next(iter(explicit.values()))
        return
    selected = select_driver()
    if selected:
        name, icd = selected
        for key in keys:
            env[key] = icd
        # Match Armada's per-driver vkd3d-proton cache when the launcher
        # did not already set one. A read-only cache must not block play.
        root = env.get("STEAM_COMPAT_SHADER_PATH", os.environ.get("STEAM_COMPAT_SHADER_PATH", ""))
        if (os.path.isabs(root) and "VKD3D_SHADER_CACHE_PATH" not in env
                and "VKD3D_SHADER_CACHE_PATH" not in os.environ):
            cache = os.path.join(root, "vkd3d-" + hashlib.sha256(name.encode()).hexdigest()[:16])
            try:
                os.makedirs(cache, exist_ok=True)
            except OSError:
                return
            env["VKD3D_SHADER_CACHE_PATH"] = cache


def swarm_defaults(env):
    if "TU_DEBUG" not in env and "TU_DEBUG" not in os.environ:
        user_settings["TU_DEBUG"] = "sysmem"
    if not any(os.path.basename(arg.replace("\\", "/")).lower() == "swarm.exe" for arg in sys.argv):
        return
    # Keep resolution and window mode together. Supplying just a width
    # must not add a conflicting height or force a fullscreen game to 720p.
    flags = {arg.lower().partition("=")[0] for arg in sys.argv}
    if flags.isdisjoint(("-w", "-width", "-h", "-height", "-windowed", "-window", "-sw",
                         "-startwindowed", "-fullscreen", "-full", "-noborder", "-border",
                         "-safe", "-autoconfig", "+mat_setvideomode")):
        sys.argv.extend("-windowed -noborder -w 1280 -h 720".split())
    if flags.isdisjoint(("-nod3d9ex", "-d3d9ex")):
        sys.argv.append("-nod3d9ex")
    if "+mat_queue_mode" not in flags:
        sys.argv.extend(("+mat_queue_mode", "0"))


app = appid()
if app and os.environ.get("OPD2515_TURNIP") != "0":
    import __main__
    env = __main__.g_session.env
    if env.get("OPD2515_TURNIP") != "0":
        choose(env)
        if app == "630":
            swarm_defaults(env)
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
    usable = set(available)
    # #194: both alternatives enumerated the GPU, automatic discovery
    # found only llvmpipe. Never substitute for a user or unknown driver.
    fallback = next((name for name in ("devel", "winnative") if name in usable), None)
    drivers = {name: name if name in usable else fallback for name in ("stable", "devel", "winnative")}
    return {app: drivers.get(driver) for app, driver in choices.items()}


def library_digest(path):
    # Only index readable ELF64 little-endian AArch64 shared objects.
    try:
        with path.open("rb") as stream:
            header = stream.read(64)
            if (len(header) < 64 or header[:7] != b"\x7fELF\x02\x01\x01"
                    or header[16:20] != b"\x03\x00\xb7\x00"):
                return None
            stream.seek(0)
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
            return None if digest == UNSUPPORTED_STABLE else digest
    except OSError:
        return None


def stage_icd(target, data, previous):
    # Track the exact generated files. A driver package can change its
    # api_version, but a local edit or symlink is never a migration target.
    if target.is_symlink():
        return None
    content = json.dumps(data)
    if target.exists():
        if not target.is_file():
            return None
        old = target.read_bytes()
        if old != content.encode():
            # Older tablet builds copied the factory manifest with its
            # indentation intact. Recognize that exact output in place.
            if old == json.dumps(data, indent=4).encode():
                return hashlib.sha256(old).hexdigest()
            if hashlib.sha256(old).hexdigest() != previous:
                return None
            write_atomic(target, content)
    else:
        with target.open("x") as stream:
            stream.write(content)
    return hashlib.sha256(content.encode()).hexdigest()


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
    policy = proton / "opd2515-turnip.json"
    if policy.is_symlink() or (policy.exists() and not policy.is_file()):
        return
    try:
        previous = json.loads(policy.read_text()).get("_icds")
    except (OSError, ValueError, AttributeError):
        previous = None
    if not isinstance(previous, dict):
        previous = {}
    staged_icds = {}
    libraries = {}
    for name in ("devel", "winnative", "stable"):
        source = turnip.parent / name
        manifest = stable if name == "stable" else source / "icd.aarch64.json"
        if not manifest.is_file():
            continue
        try:
            data = json.loads(manifest.read_text())
            library = Path(data["ICD"]["library_path"])
        except (OSError, ValueError, KeyError, TypeError):
            print(f"OPD2515: skipping invalid {name} Turnip manifest")
            continue
        expected = (Path("/usr/lib64/libvulkan_freedreno.so") if name == "stable"
                    else source / "aarch64/libvulkan_freedreno.so")
        if library != expected:
            print(f"OPD2515: skipping unexpected {name} Turnip library path")
            continue
        if not library.is_file():
            continue
        fingerprint = library_digest(library)
        if not fingerprint:
            print(f"OPD2515: excluding invalid or unsupported {name} library")
            continue
        data["ICD"]["library_path"] = "/run/host" + str(library)
        target = proton / ("adreno829.json" if name == "devel" else f"adreno829-{name}.json")
        try:
            digest = stage_icd(target, data, previous.get(name))
        except OSError:
            print(f"OPD2515: unable to stage {name} Turnip manifest")
            continue
        if digest:
            staged_icds[name] = digest
            libraries[name] = fingerprint
    resolved = supported_choices(choices, staged_icds)
    # Keep ownership across a transient package removal. Only files staged
    # in this run are eligible for selection.
    resolved["_icds"] = {**previous, **staged_icds}
    resolved["_available"] = list(staged_icds)
    resolved["_libraries"] = libraries
    write_atomic(policy, json.dumps(resolved))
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
