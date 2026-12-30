#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Assemble a clean OPD2515 7.4 build tree without touching the source checkout."""
import argparse
import hashlib
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
AUDIT = runpy.run_path(str(HERE / "audit-opd2515-kernel.py"))
REF = "68c0ef3bcb20f662bcf0d2f72a6eced5a901dfd1"
TAR = "59e4a4492710120c2bbbb4308a230137d40e5c3addfda656ef443153f02c5db6"
COMPAT = HERE.parent / "armada/compat-7.4"


def prepare(kernel, archive, package, output):
    output = output.absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError("choose a new output directory")
    series = AUDIT["series"](package, AUDIT["ARMADA"])
    base = AUDIT["QCOM"]
    names = AUDIT["git"](kernel, "diff", "--name-only", "--no-renames", base, REF).decode().splitlines()
    if len(names) != 144:
        raise ValueError("unexpected candidate delta")
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        work = Path(scratch)
        src = work / "linux-7.4"
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != TAR:
                raise ValueError("expected the original Linux 7.4 tar.xz")
            stream.seek(0)
            subprocess.run(["tar", "--no-same-owner", "-xJf", "-"], cwd=work, stdin=stream, check=True)
        for rev in (base, REF):
            index = AUDIT["tree"](kernel, rev, *names)
            AUDIT["extract"](kernel, index, set(names), work / rev)
        AUDIT["replay"](series, src)
        local, parent = work / REF, work / base
        conflicts = AUDIT["compare"](names, local, parent, src)
        AUDIT["resolve_board"](local, src, conflicts, work / "resolved")
        for name in names:
            source, pre, out = local / name, parent / name, src / name
            if not source.is_file() or out.resolve() != out:
                raise ValueError(f"invalid source or target for {name}")
            if name in conflicts:
                data = (work / "resolved" / name).read_bytes()
            elif not out.exists() and not pre.exists():
                data = source.read_bytes()
            elif out.read_bytes() in (source.read_bytes(), pre.read_bytes()):
                data = source.read_bytes()
            else:
                data = subprocess.check_output(["git", "merge-file", "-p", source, pre, out])
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            out.chmod(0o755 if index[name].startswith(b"100755") else 0o644)
        AUDIT["replay"]({"dwc3-utmi.patch": (COMPAT / "dwc3-utmi.patch").read_bytes()}, src)
        tools = src / "tools/opd2515"
        shutil.copyfile(COMPAT / "speaker-feedback.patch", tools / "speaker-feedback.patch")
        # The full Armada set includes both upstream series. Keep board patches only.
        stage = tools / "stage-external.sh"
        text = stage.read_text()
        for group in ("qdsp6", "ath12k"):
            start = text.index(f'series="$here/armada-{group}"')
            end = text.index('done < "$series/series"\n', start) + len('done < "$series/series"\n')
            text = text[:start] + text[end:]
        stage.write_text(text.replace("Apply the upstream series before board quirks.",
                                     "The full Armada series has already been applied."))
        config = src / "arch/arm64/configs/opd2515_defconfig"
        text = config.read_text()
        if text.count("-opd2515-maint16") != 1:
            raise ValueError("missing expected release suffix")
        # The 7.4 Qualcomm wrapper inherits TYPEC's tristate limit.
        # PID 1 needs the UDC before it can reach the module directory.
        if text.count("CONFIG_TYPEC=m\n") != 1:
            raise ValueError("review the changed Type-C configuration")
        config.write_text(text.replace("-opd2515-maint16", "-opd2515-74lab2")
                          .replace("CONFIG_TYPEC=m\n", "CONFIG_TYPEC=y\n"))
        check = tools / "check-armada-config.sh"
        marker = "# GuestOS mounts"
        if check.read_text().count(marker) != 1:
            raise ValueError("missing early boot configuration guard insertion point")
        check.write_text(check.read_text().replace(marker,
                         "require_options y TYPEC USB_DWC3_QCOM USB_DWC3 USB_CONFIGFS USB_CONFIGFS_ACM\n" + marker))
        builder = tools / "build-ci.sh"
        builder.write_text(builder.read_text().replace("KBUILD_BUILD_VERSION=200", "KBUILD_BUILD_VERSION=202"))
        src.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("kernel", "archive", "package", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    prepare(**vars(parser.parse_args()))
