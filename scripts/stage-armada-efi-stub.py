#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Stage a private, inactive ARM64 EFI Stub experiment in a new local directory."""
import argparse
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tarfile
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
STUB = runpy.run_path(str(HERE / "inspect-armada-efi-stub.py"))
LAB = STUB["LAB"]
local = STUB["local"]
digest = STUB["digest"]
PIN = HERE.parent / "armada/opd2515-candidate-kernel.json"
MODULES = "kernel-modules.tar.xz"
EXPECTED = {"kernel.json", MODULES, "linux.efi", "board.dtb", "base.cpio",
            "speaker-calibration-runtime"}
ENTRY = b"""title Armada OPD2515 EFI Stub experiment
linux /EFI/ArmadaLab/linux.efi
devicetree /EFI/ArmadaLab/board.dtb
initrd /EFI/ArmadaLab/initrd.cpio
"""


def verify_index(result, index):
    data = local(result / "SHA256SUMS").read_bytes()
    if digest(data) != index:
        raise ValueError("wrong build index")
    seen = set()
    for line in data.decode("ascii").splitlines():
        sha, sep, name = line.partition("  ")
        if not sep or name not in EXPECTED or name in seen:
            raise ValueError("unexpected or duplicate build entry")
        LAB["verify"](local(result / name), sha)
        seen.add(name)
    if seen != EXPECTED or (result / "kernel.json").read_bytes() != PIN.read_bytes():
        raise ValueError("incomplete or stale lab build")
    if (result / "speaker-calibration-runtime").read_bytes() != b"1\n":
        raise ValueError("missing local calibration requirement")


def check_image(image, release):
    STUB["check_pe"](image)
    _, cfg = STUB["embedded_config"](image)
    required = {"CONFIG_EFI=y", "CONFIG_EFI_STUB=y", "CONFIG_EFI_PARAMS_FROM_FDT=y",
                "CONFIG_BLK_DEV_INITRD=y", "CONFIG_CMDLINE_FORCE=y",
                "CONFIG_OPD2515_ICC_BOOT_QUIRKS=y", 'CONFIG_EXTRA_FIRMWARE=""',
                'CONFIG_INITRAMFS_SOURCE=""', "# CONFIG_PSTORE_RAM is not set",
                "# CONFIG_ARM64_BUILTIN_FDT is not set", "# CONFIG_INITRAMFS_FORCE is not set"}
    probes = {"CONFIG_OPD2515_VISUAL_ENTRY=y", "CONFIG_OPD2515_EARLY_LOG=y"}
    if not required.issubset(cfg) or probes.intersection(cfg) or not any(re.fullmatch(
            r'CONFIG_CMDLINE="rdinit=/init .* efi=noruntime,novamap"', line) for line in cfg):
        raise ValueError("expected a resolved, external-DTB lab configuration")
    if b"Linux version " + release.encode("ascii") + b" " not in image:
        raise ValueError("wrong Image ABI")


def check_modules(path, release):
    prefix = "lib/modules/" + release
    missing = {"modules.dep.bin", "modules.alias.bin", "modules.builtin"}
    count = 0
    with tarfile.open(path, "r|xz") as tree:
        for item in tree:
            if item.name == prefix and item.isdir():
                continue
            if (not item.name.startswith(prefix + "/") or ".." in item.name.split("/")
                    or not (item.isfile() or item.isdir())):
                raise ValueError("unexpected module tree")
            if item.isfile() and item.size:
                name = item.name[len(prefix) + 1:]
                missing.discard(name)
                if name.endswith(".ko"):
                    if b"vermagic=" + release.encode() + b" " not in tree.extractfile(item).read():
                        raise ValueError("module ABI mismatch")
                    count += 1
    if missing or not count:
        raise ValueError("missing driver modules or indexes")


def check_base(path, release):
    # Read the archive without unpacking it onto the host.
    def read(*names):
        return subprocess.check_output(["cpio", "--quiet", "-i", "--to-stdout", "-F", path, *names])

    names = set(subprocess.check_output(["cpio", "--quiet", "-it", "-F", path]).decode().splitlines())
    required = {"bin/early-firmware.paths", "bin/armada-mesa",
                "speaker-root/usr/lib/opd2515/speaker-assets/require-local-calibration"}
    if (not required.issubset(names) or any(STUB["radio_target"](s) in names for s in LAB["RADIO"])
            or read("bin/read-armada-root-config") != STUB["READER"].read_bytes()
            or b"diagnostic_console=0" not in read("init").splitlines()
            or not {b"armada_uuid=", b"armada_partuuid="}.issubset(read("bin/boot-armada").splitlines())):
        raise ValueError("expected a non-diagnostic base with external firmware and root binding")
    modules = [name for name in names if name.endswith(".ko")]
    if not {"modules/armada/uinput.ko", "modules/opd2515-speaker-id.ko"}.issubset(modules):
        raise ValueError("missing early drivers")
    tags = re.findall(rb"vermagic=([^ \0]+) ", read(*modules))
    if len(tags) != len(modules) or set(tags) != {release.encode()}:
        raise ValueError("wrong early module ABI")


def stage(result, index, menu, package, output):
    output = output.absolute()
    if (output.exists() or output.is_symlink() or output != output.resolve()
            or output.is_relative_to(HERE.parent)):
        raise ValueError("choose a new private directory outside this repository")
    verify_index(result, index)
    pin = json.loads(PIN.read_bytes())
    release = pin["release"] + "-efilab"
    for name, sha in LAB["menu_pins"](pin["build"]).items():
        LAB["verify"](local(menu / name), sha)
    LAB["verify"](result / "board.dtb", STUB["BOARD"])
    if STUB["check_layout"](result / "board.dtb"):
        raise ValueError("overlapping GPU reservation")
    check_image((result / "linux.efi").read_bytes(), release)
    check_modules(result / MODULES, release)
    check_base(result / "base.cpio", release)
    radio = STUB["inspect_package"](package)
    # The Linux initramfs parser accepts consecutive, 4-byte aligned newc
    # archives. Put the private files first so /init arrives only with the base.
    radio.extend(bytes(-len(radio) % 512))
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp) / "private"
        work.mkdir(mode=0o700)
        for name in ("linux.efi", "board.dtb", MODULES):
            shutil.copyfile(result / name, work / name)
        (work / "initrd.cpio").write_bytes(radio + (result / "base.cpio").read_bytes())
        # No live loader entry, fallback path, default, partition settings or EFI variables.
        (work / "armada-stub.conf.pending").write_bytes(ENTRY)
        lines = []
        for file in sorted(work.iterdir()):
            file.chmod(0o600)
            lines.append(f"{digest(file.read_bytes())}  {file.name}\n")
        (work / "SHA256SUMS").write_text("".join(lines), encoding="ascii")
        work.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("result", "menu", "package", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--index", required=True, help="SHA-256 of SHA256SUMS from the lab build")
    try:
        stage(**vars(parser.parse_args()))
    except (OSError, ValueError, zlib.error, tarfile.TarError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print("Private lab inputs staged. No active entry. Firmware memory map and hardware are untested.")
