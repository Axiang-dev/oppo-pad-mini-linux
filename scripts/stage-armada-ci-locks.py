#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Derive isolated development locks from the same run's boot job."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ARMADA = Path(__file__).resolve().parents[1] / "armada"
BUILD = "opd2515-build.lock.json"
ASSETS = "opd2515-release-assets.json"
NAMES = {"NativeArmadaLocal.efi", "NativeArmadaLocal.img", "NativeMulti.dtb",
         "NativeRadio.dtb", "opd2515-system-addon.tar.xz"}


def encode(data):
    return (json.dumps(data, indent=2) + "\n").encode("ascii")


def build_lock():
    lock = json.loads((ARMADA / BUILD).read_bytes())
    pin = json.loads((ARMADA / "opd2515-candidate-kernel.json").read_bytes())
    if (lock["device"] != "OPD2515" or set(pin) != {"commit", "tree", "release", "build"}
            or any(not re.fullmatch("[a-f0-9]{40}", pin[key]) for key in ("tree", "commit"))
            or type(pin["build"]) is not int or pin["build"] <= 0
            or not re.fullmatch(r"[0-9][a-zA-Z0-9.-]+-opd2515-maint[0-9]+", pin["release"])):
        raise ValueError("unexpected candidate kernel pin")
    lock["kernel"].update(pin)
    return lock


def verified_boot(lock, assets, index_sha256):
    expected = NAMES | {BUILD}
    if assets.is_symlink() or {p.name for p in assets.iterdir()} != expected | {"SHA256SUMS"}:
        raise ValueError("incomplete or unexpected boot artifact")
    if any(p.is_symlink() or not p.is_file() or not p.stat().st_size for p in assets.iterdir()):
        raise ValueError("unexpected boot artifact type")
    raw = (assets / "SHA256SUMS").read_bytes()
    if hashlib.sha256(raw).hexdigest() != index_sha256:
        raise ValueError("boot index differs from the boot job output")
    pins = {}
    for line in raw.decode("ascii").splitlines():
        sha, sep, name = line.partition("  ")
        if not sep or name not in expected or name in pins or not re.fullmatch("[a-f0-9]{64}", sha):
            raise ValueError("invalid or duplicate boot index entry")
        with (assets / name).open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != sha:
                raise ValueError("boot digest mismatch for " + name)
        pins[name] = sha
    if pins.keys() != expected or (assets / BUILD).read_bytes() != encode(lock):
        raise ValueError("missing file or another kernel build")
    if pins["NativeMulti.dtb"] != lock["boot"]["native_multi_dtb_sha256"]:
        raise ValueError("unexpected boot template")
    del pins[BUILD]
    return pins


def stage(output, assets=None, index=None, run=None, commit=None):
    lock = build_lock()
    files = {BUILD: encode(lock)}
    if any(v is not None for v in (assets, index, run, commit)):
        if (not assets or not index or not re.fullmatch("[1-9][0-9]*", run or "")
                or not re.fullmatch("[a-f0-9]{40}", commit or "")):
            raise ValueError("need boot inputs, repository commit and run number together")
        pins = verified_boot(lock, assets, index)
        files[ASSETS] = encode({"tag": "opd2515-ci-" + run, "files": pins, "actions_run": int(run),
                                "candidate_commit": commit, "boot_index_sha256": index})
    output.mkdir(mode=0o700, exist_ok=False)
    for name, contents in files.items():
        (output / name).write_bytes(contents)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory outside the source tree")
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--index")
    parser.add_argument("--run")
    parser.add_argument("--commit")
    try:
        stage(**vars(parser.parse_args()))
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.error(str(error))
