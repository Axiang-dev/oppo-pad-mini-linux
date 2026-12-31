#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""First-boot preferences in a fresh, device-specific Preview 2 add-on."""

import hashlib
import io
from pathlib import Path, PurePosixPath
import re
import tarfile
from urllib.request import urlopen

GIB = 1 << 30
RECOMMENDED = {"8+256": 96, "12+256": 96, "12+512": 192}
REV = "b43a1a5fa9e46490bc58f509ce15b35552031eae"
HASHES = {
    "scripts/grow-armada.py": "8f56b304a5b4db5e7843779b8d1f0457376653ab315791eb95a24e18755e70a9",
    "armada/device-config/opd2515-grow.service": "b1aae6ebcdb35e7f69b5d2dc77448e69170ac9f61e54e69088be2057718746ba",
    "armada/device-config/opd2515-usb-login.service": "089f7e869d51acecb8e1370d3d6ab075fdd4e3f208f87de22a696f83fd355794",
    "armada/device-config/opd2515-usb-login.desktop": "06268c2475e9a1d5c866bc396336322ef5b338289f534338f93e7b03ac006472"
}
GROW = "etc/opd2515/grow-armada.py"
SIZE = "etc/opd2515/first-boot-size"
UNIT = "etc/systemd/system/opd2515-grow.service"
WANTS = "etc/systemd/system/multi-user.target.d/90-opd2515-grow.conf"
WANTS_DATA = b"[Unit]\nWants=opd2515-grow.service\n"
LOGIN = "etc/systemd/system/opd2515-usb-login.service"
DESKTOP = "usr/share/applications/opd2515-usb-login.desktop"
SOURCES = {
    GROW: "scripts/grow-armada.py",
    UNIT: "armada/device-config/opd2515-grow.service",
    LOGIN: "armada/device-config/opd2515-usb-login.service",
    DESKTOP: "armada/device-config/opd2515-usb-login.desktop",
}
ADDON = "opd2515-device-addon.tar.gz"
FILES = "device-files.sha256"


def target(choice, capacity):
    if choice == "max":
        value = capacity // 4096 * 4096
    elif re.fullmatch("[1-9][0-9]{1,4}", choice):
        value = int(choice) * GIB
    else:
        raise ValueError("Choose integer GiB or max")
    if not 32 * GIB <= value <= capacity:
        raise ValueError(f"Choose 32..{capacity // GIB} GiB or max within the existing armada-root")
    return value


def offer(variant, capacity):
    print(f"armada-root limit {capacity / GIB:.2f} GiB. Choose 32..{capacity // GIB} GiB or max.")
    if variant:
        hint = min(RECOMMENDED[variant], capacity // GIB)
        print(f"{variant} suggested {hint} GiB, limited to the existing partition")
    print("A smaller filesystem does not return space to Android. RAM and GPT stay unchanged.")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def asset(name, fetch):
    here = Path(__file__).resolve().parent.parent
    source = SOURCES[name]
    bundled = here / "assets" / Path(source).name
    if bundled.exists():
        data = bundled.read_bytes()
    elif (here.parent.name == "skills" and here.parent.parent.name == ".agents"
          and (here.parents[2] / source).is_file()):
        data = (here.parents[2] / source).read_bytes()
    elif fetch:
        with urlopen(f"https://raw.githubusercontent.com/Axiang-dev/oppo-pad-mini-linux/{REV}/{source}",
                     timeout=60) as response:
            if not response.geturl().startswith("https://"):
                raise ValueError("Expected HTTPS installer component")
            data = response.read(1024 ** 2)
    else:
        raise ValueError(f"Missing offline installer component: {source}")
    if digest(data) != HASHES[source]:
        raise ValueError(f"Installer component changed: {source}")
    return data


def additions(choice, login, fetch):
    extra = {}
    if choice:
        extra = {SIZE: (choice + "\n").encode("ascii"), WANTS: WANTS_DATA,
                 GROW: asset(GROW, fetch), UNIT: asset(UNIT, fetch)}
    if login:
        extra.update({LOGIN: asset(LOGIN, fetch), DESKTOP: asset(DESKTOP, fetch)})
    return extra


def read_sums(path):
    sums = {}
    for row in path.read_text(encoding="ascii").splitlines():
        sha, _, name = row.partition("  ")
        if not re.fullmatch("[0-9a-f]{64}", sha) or not name or name in sums:
            raise ValueError("Invalid or duplicate manifest entry")
        sums[name] = sha
    return sums


def save_sums(path, sums):
    path.write_bytes("".join(f"{sha}  {name}\n" for name, sha in sums.items()).encode("ascii"))


def inspect_package(folder, capacity, *, writer=None):
    hashes = read_sums(folder / "SHA256SUMS")
    for filename in (ADDON, FILES):
        path = folder / filename
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected a regular file for " + filename)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != hashes[filename]:
                raise ValueError("Changed add-on: " + filename)
    remaining = read_sums(folder / FILES)
    found = set()
    choice = None
    seen = set()
    with tarfile.open(folder / ADDON, "r:gz") as archive:
        for item in archive:
            name = item.name
            path = PurePosixPath(name)
            if (not name or name == '.' or path.is_absolute() or ".." in path.parts or str(path) != name or name in seen
                    or "\\" in name or not (item.isfile() or item.isdir())):
                raise ValueError("Invalid private add-on member")
            seen.add(name)
            if item.isdir():
                if writer:
                    writer.addfile(item)
                continue
            with archive.extractfile(item) as stream:
                sha = hashlib.file_digest(stream, "sha256").hexdigest()
            if remaining.pop(name, None) != sha:
                raise ValueError("Private file checksum mismatch: " + name)
            if name in SOURCES or name in (SIZE, WANTS):
                if writer or item.uid or item.gid or item.mode != 0o644:
                    raise ValueError("Unexpected installation option or permissions")
                found.add(name)
                if name == SIZE:
                    if item.size > 8:
                        raise ValueError("Invalid first-boot size")
                    data = archive.extractfile(item).read().decode("ascii")
                    choice = data.removesuffix("\n")
                    if data != choice + "\n":
                        raise ValueError("Malformed first-boot size")
                    target(choice, capacity)
                elif sha != (digest(WANTS_DATA) if name == WANTS else HASHES[SOURCES[name]]):
                    raise ValueError("Unrecognized installation component: " + name)
            if writer:
                with archive.extractfile(item) as stream:
                    writer.addfile(item, stream)
    if remaining:
        raise ValueError("Incomplete private add-on")
    expected = {SIZE, WANTS, GROW, UNIT} if choice else set()
    if LOGIN in found:
        expected.update({LOGIN, DESKTOP})
    if found != expected:
        raise ValueError("Incomplete first-boot options")
    return choice, LOGIN in found


def personalize(folder, capacity, extra):
    """Only called inside a private temporary staging directory before the package is published."""
    if not extra:
        return
    files = read_sums(folder / FILES)
    updated = folder / "pending.tar.gz"
    with tarfile.open(updated, "x:gz", format=tarfile.GNU_FORMAT) as writer:
        inspect_package(folder, capacity, writer=writer)
        if WANTS in extra:
            directory = tarfile.TarInfo(str(PurePosixPath(WANTS).parent))
            directory.type = tarfile.DIRTYPE
            directory.mode = 0o755
            writer.addfile(directory)
        for name, data in extra.items():
            item = tarfile.TarInfo(name)
            item.size = len(data)
            item.mode = 0o644
            writer.addfile(item, io.BytesIO(data))
            files[name] = digest(data)
    updated.replace(folder / ADDON)
    save_sums(folder / FILES, files)
    hashes = read_sums(folder / "SHA256SUMS")
    for name in (ADDON, FILES):
        with (folder / name).open("rb") as stream:
            hashes[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    save_sums(folder / "SHA256SUMS", hashes)
    inspect_package(folder, capacity)
