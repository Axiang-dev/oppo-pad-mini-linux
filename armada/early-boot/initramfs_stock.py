#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Stage the locally collected firmware required before Armada switches root."""

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile
import tempfile


HERE = Path(__file__).resolve().parent
NXP = ("libtfadsp_sb7_0_rx.so", "libtfadsp_sb7_0_tx.so")
STOCK_KINDS = {"stock", "nxp"}


def read_input(root, name):
    candidate = (root / name).resolve(strict=True)
    if not candidate.is_relative_to(root) or not candidate.is_file():
        raise ValueError(f"Invalid input {name} under {root}")
    data = candidate.read_bytes()
    if not data:
        raise ValueError(f"Empty input: {name}")
    return data


def stock_entries(recipe):
    return sorted(
        (entry for entry in recipe if entry["kind"] in STOCK_KINDS),
        key=lambda entry: entry["path"],
    )


def firmware_data(stock, entry):
    if entry["kind"] == "stock":
        return read_input(stock, entry["input"])
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:xz", format=tarfile.USTAR_FORMAT) as bundle:
        for name in NXP:
            data = read_input(stock, f"speaker/{name}")
            if not data.startswith(b"\x7fELF"):
                raise ValueError(f"Invalid DSP binary: {name}")
            member = tarfile.TarInfo(name)
            member.mode = 0o644
            member.size = len(data)
            bundle.addfile(member, io.BytesIO(data))
    return output.getvalue()


def stage(stock, output):
    if output.exists() or output.is_symlink():
        raise ValueError(f"Output already exists: {output}")
    recipe = json.loads((HERE / "layout.json").read_bytes())
    with tempfile.TemporaryDirectory(prefix=".opd2515-stock-", dir=output.parent) as work:
        bundle = Path(work) / "early-firmware"
        bundle.mkdir(mode=0o700)
        hashes = []
        for entry in stock_entries(recipe):
            name = PurePosixPath(entry["path"])
            if name.is_absolute() or ".." in name.parts:
                raise ValueError(f"Unsafe firmware path: {name}")
            data = firmware_data(stock, entry)
            target = bundle / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod(0o644)
            hashes.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        (bundle / "SHA256SUMS").write_text("".join(hashes), encoding="ascii", newline="\n")
        bundle.rename(output)
    print(f"Staged {len(hashes)} private early-boot firmware files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("output", type=Path, help="New directory for private firmware")
    args = parser.parse_args()
    try:
        stage(args.stock.resolve(strict=True), args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
