#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Drive the pinned Windows Agent. Only install with a matching, approved plan."""

import argparse
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import tarfile
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

preview = runpy.run_path(str(Path(__file__).with_name("preview2.py")))
settings = runpy.run_path(str(Path(__file__).with_name("options.py")))
REV = "43483aae0c58b9b1ba29db05f44061cdc0bd73a6"
ZIP_URL = "https://codeload.github.com/Axiang-dev/oppo-pad-mini-linux/zip/" + REV
IMAGE = "df646774459da00f4e267c356fa3f457dd46c8148b6fb83a1d771f7d82ee6c28"
SIZE = 32 * 1024**3
EFI = "EFI/Armada/NativeArmadaLocal.efi"
ROOT = "/dev/block/sda17"
ESP = "/dev/block/sda16"
VERIFIED = ("ARMADA_ROOT_INSTALL_VERIFIED", "ARMADA_PRIVATE_FIRMWARE_VERIFIED",
            "ARMADA_ESP_INSTALL_VERIFIED")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_tools(directory):
    for name, digest in preview["TOOLS"].items():
        preview["verify"](directory / name, digest)


def tools_for(directory, fetch):
    if not directory.exists() and fetch:
        directory.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory.parent) as tmp:
            dest = Path(tmp) / "installer"
            archive = Path(tmp) / "tools.zip"
            with urlopen(ZIP_URL, timeout=90) as response, archive.open("xb") as target:
                require(response.geturl().startswith("https://"), "Expected HTTPS tools")
                while chunk := response.read(1024**2):
                    require(target.tell() + len(chunk) <= 32 * 1024**2, "Oversized installer ZIP")
                    target.write(chunk)
            # Ignore everything except the files with pinned digests. No archive paths are extracted.
            with ZipFile(archive) as package:
                for name in preview["TOOLS"]:
                    info = package.getinfo(f"oppo-pad-mini-linux-{REV}/{name}")
                    require(info.file_size <= 2 * 1024**2, "Oversized installer component")
                    path = dest / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(package.read(info))
            verify_tools(dest)
            dest.rename(directory)
    verify_tools(directory)
    return directory


def invoke(tools, serial, action, **parameters):
    # Pass values as data so Windows paths with spaces, quotes or non-ASCII text survive.
    verify_tools(tools)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONNOUSERSITE="1", PYTHONSAFEPATH="1",
               OPD_AGENT=json.dumps({"Serial": serial, "Action": action, **parameters}, default=str))
    env.pop("PYTHONPATH", None)
    script = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$params = @{}
($env:OPD_AGENT | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $params[$_.Name] = $_.Value }
& .\scripts\armada-agent.ps1 @params
if (-not $?) { exit 1 }
"""
    print("Preview 2", action, flush=True)
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
                             "Bypass", "-Command", script], cwd=tools, env=env,
                            stdout=subprocess.PIPE, encoding="utf-8", errors="replace")
    if result.returncode:
        # Do not echo the raw probe with device identifiers into a shared transcript.
        for marker in VERIFIED:
            if marker in result.stdout.splitlines():
                print(marker)
        raise ValueError(f"{action} failed ({result.returncode}). Stop and inspect this stage.")
    return result.stdout


def inspect(tools, serial):
    data = json.loads(invoke(tools, serial, "Inspect"))
    device = data["Device"]
    require(data["Stage"] == "INSPECTED" and data["Serial"] == serial
            and device["model"] == "OPD2515" and device["root_partition"] == ROOT
            and device["efi_partition"] == ESP and device["root_capacity_bytes"] >= SIZE
            and device["root_partuuid"] and device["coloros_build"], "Unexpected ColorOS layout")
    print("INSPECTED OPD2515", device["coloros_build"], "battery", device["battery_percent"],
          "% armada-esp sda16 512 MiB, armada-root sda17 bytes", device["root_capacity_bytes"])
    return device


def prepare(tools, serial, cache, parts, assets, fetch, capacity, extra):
    if not fetch:
        require(assets and assets.is_dir(), "Offline preparation needs --assets")
    missing = sum(size for name, (size, _) in preview["PARTS"].items() if not (parts / name).exists())
    cache.mkdir(parents=True, exist_ok=True)
    parts.mkdir(parents=True, exist_ok=True)
    combined = missing if parts.stat().st_dev == cache.stat().st_dev else 0
    require(shutil.disk_usage(parts).free >= missing and
            shutil.disk_usage(cache).free >= combined + 8 * 1024**3,
            "Insufficient free space for missing parts and the personalized package")
    preview["check_parts"](parts, fetch)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        scratch = Path(tmp).resolve()
        staged = prepare_fresh(tools, serial, scratch, parts, assets)
        settings["personalize"](staged, capacity, extra)
        package = cache / staged.name
        if package.exists() or package.is_symlink():
            raise ValueError("Unexpected existing package name")
        staged.rename(package)
    print("OPD2515_PACKAGE_READY=" + str(package))
    return package


def prepare_fresh(tools, serial, cache, parts, assets):
    params = dict(RootfsDirectory=parts, OutputDirectory=cache)
    if assets:
        params["AssetsDirectory"] = assets
    output = invoke(tools, serial, "Prepare", **params)
    paths = [Path(line.split("=", 1)[1]).resolve() for line in output.splitlines()
             if line.startswith("OPD2515_PACKAGE_READY=")]
    require(len(paths) == 1 and paths[0].is_dir() and paths[0].parent == cache,
            "No unique package from Prepare")
    return paths[0]


def check_package(tools, package):
    lock = json.loads((tools / "armada/opd2515-release-assets.json").read_bytes())
    for name in ("NativeArmadaLocal.efi", "NativeArmadaLocal.img", "NativeMulti.dtb", "NativeRadio.dtb"):
        preview["verify"](package / name, lock["files"][name])
    name = "armada-root.ext4.gz.sha256"
    size, digest = preview["PARTS"][name]
    preview["verify"](package / name, digest, size)
    require((package / "opd2515-device-addon.tar.gz").is_file(), "Missing device firmware package")


def plan(tools, serial, package, device):
    check_package(tools, package)
    capacity = device["root_capacity_bytes"]
    size, login = settings["inspect_package"](package, capacity)
    output = invoke(tools, serial, "Plan", PackageDirectory=package)
    lines = output.splitlines()
    require("ARMADA_ESP_PREFLIGHT_VERIFIED" in lines and any(line.startswith("Checks passed.")
            for line in lines), "Missing preflight results")
    data = json.loads("\n".join(lines[lines.index("{"):]))
    require(data["Stage"] == "AWAITING_OWNER_APPROVAL" and data["Serial"] == serial
            and data["Model"] == "OPD2515" and Path(data["Package"]).resolve() == package
            and data["RootPartition"] == ROOT and data["EfiPartition"] == ESP
            and data["RootPartUuid"] == device["root_partuuid"] and data["EfiEntry"] == EFI
            and data["RootBytes"] == SIZE and data["RootImageSha256"] == IMAGE
            and re.fullmatch("[0-9a-f]{64}", data["PlanId"]), "Unexpected Preview 2 plan")
    print("AWAITING_OWNER_APPROVAL", data["PlanId"])
    print("OVERWRITE armada-root", ROOT, SIZE, "bytes SHA256", IMAGE)
    print("ADD armada-esp", ESP, EFI, "and companion files")
    if size:
        target = settings["target"](size, capacity)
        print(f"FIRST_BOOT_EXT4={size} ({target / (1 << 30):.2f} GiB total), partition unchanged")
    else:
        print("FIRST_BOOT_EXT4=32 GiB (original Preview 2, no automatic resize)")
    print("USB_LOGIN=" + ("manual, local account and sudo" if login else "not staged"))
    print("Preview 2 overlays /usr in RAM. RPM-installed programs may disappear on restart.")
    print("Normal Boot returns to ColorOS. It does not restore files lost on armada-root.")
    return data["PlanId"]


def run(args):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", args.serial), "Invalid ADB serial")
    install = args.action == "install"
    if install:
        require(args.package and re.fullmatch("[0-9a-f]{64}", args.approved_plan or "")
                and not args.fetch, "Install needs --package and --approved-plan, without --fetch")
    else:
        require(args.approved_plan is None, "Only install accepts --approved-plan")
    if args.action != "plan" or args.package:
        require(not args.parts and not args.assets, "Only a new plan accepts --parts and --assets")
    require(args.action != "inspect" or not args.package, "Inspect takes no package")
    if (args.action != "plan" or args.package) and (args.size is not None or args.usb_login):
        raise ValueError("Options apply only to a fresh plan. Existing packages are never edited.")
    cache = args.cache.resolve()
    tools = tools_for((args.tools or cache / REV).resolve(), args.fetch)
    device = inspect(tools, args.serial)
    capacity = device["root_capacity_bytes"]
    settings["offer"](args.variant, capacity)
    if args.size is not None:
        settings["target"](args.size, capacity)
    if args.action == "inspect":
        return
    package = args.package.resolve() if args.package else prepare(
        tools, args.serial, cache, (args.parts or cache / "parts").resolve(),
        args.assets.resolve() if args.assets else None, args.fetch, capacity,
        settings["additions"](args.size, args.usb_login, args.fetch))
    plan_id = plan(tools, args.serial, package, device)
    if not install:
        return
    require(plan_id == args.approved_plan, "Plan changed. Stop and seek approval for the new plan.")
    result = invoke(tools, args.serial, "Install", PackageDirectory=package, ApprovedPlan=plan_id)
    for marker in VERIFIED:
        require(marker in result.splitlines(), "Readback incomplete. Missing " + marker)
        print(marker)
    print("Readback complete. Verify first boot separately via BDS", EFI)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inspect", "plan", "install"))
    parser.add_argument("--serial", required=True)
    parser.add_argument("--cache", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "OPD2515-Preview2"
                        if "LOCALAPPDATA" in os.environ else None)
    for name in ("tools", "parts", "assets", "package"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--fetch", action="store_true", help="Allow missing Preview 2 tools and assets")
    parser.add_argument("--variant", choices=settings["RECOMMENDED"], help="Show sizing guidance only")
    parser.add_argument("--size", metavar="GiB|max", help="Approved first-boot ext4 size for a new package")
    parser.add_argument("--usb-login", action="store_true", help="Install the manual USB login menu entry")

    parser.add_argument("--approved-plan")
    args = parser.parse_args()
    if os.name != "nt" or sys.version_info < (3, 11) or not args.cache:
        parser.error("Use Windows with Python 3.11+ and a local cache directory")
    try:
        run(args)
    except (OSError, EOFError, tarfile.TarError, HTTPException, KeyError, TypeError, BadZipFile, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
