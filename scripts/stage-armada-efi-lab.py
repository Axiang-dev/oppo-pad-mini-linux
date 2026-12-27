#!/usr/bin/env python3
"""Stage an offline, additive Armada EFI 0.8 experiment for the #188 lab boot."""
import argparse
import hashlib
import tempfile
from pathlib import Path

# Exact local test baseline. Never ship the debug loader or device firmware.
BASE = {
    "NativeTest188.efi": "a9ebae1b3747a7ad22f0f8dba4929c45024c1540a1269856eb3d4e5aa8aee895",
    "NativeTest188.img": "ae5aed7542380bb61fe398676376ab4895923bdb68fd6a91e795e30c930c153e",
    "NativeRadio.dtb": "ff9bd9c76ed3e63fb4957e2641d4c5425027bc5da4113742f3c3e6bf3d61dc7f",
}
RADIO = {
    "Radio-qupv3fw.elf": (65536, 65536),
    "Radio-ornbcscal10.b11": (1, 65536),
    "Radio-ornbcscal10.bin": (1, 65536),
    "Radio-ornbtfw10.tlv": (1, 524288),
    "Radio-ornnv10.bin": (1, 65536),
}
# The manager resolves both secondary paths from its own volume.
MANAGER = "EFI/Armada/ArmadaLab.efi"
DRIVER = "EFI/BOOT/drivers_aa64/adtbloaderaa64.efi"
SYSTEMD = "EFI/systemd/systemd-bootaa64.efi"
BOARD = "dtbloader/dtbs/qcom/molokai-oppo-ivy.dtb"
PIN = {
    MANAGER: "f78456bb9ee83aa54135bf2bcace3c03ac8b809897e35426b04cbb15e9b4d2ec",
    DRIVER: "c5c0121eb115359bbc929ea0367c4366655a4758233443c8e4a075bd82312969",
    SYSTEMD: "621d1cc4f64a7bfbb8f8454caeb35c8f662574200bc61b1db5488773db8b8096",
    BOARD: "91e42c47b51c7e12d86aee67d7235e5d8f7a11d7cdcf88ab8a814830130cfbf3",
}
ENTRY = "loader/entries/armada-opd2515-lab.conf"
BLS = b"title Armada OPD2515 lab 188\nefi /EFI/Armada/NativeTest188.efi\n"


def verify(path, digest):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    if h.hexdigest() != digest:
        raise ValueError(f"unexpected SHA-256 for {path.name}")


def stage(manager, rootfs, board, native, radio, output):
    if output.exists() or output.is_symlink():
        raise FileExistsError("choose a new offline output directory")
    for name, digest in BASE.items():
        verify(native / name, digest)
    for name, (minimum, maximum) in RADIO.items():
        path = radio / name
        if not path.is_file() or not minimum <= path.stat().st_size <= maximum:
            raise ValueError(f"missing or invalid firmware size for {name}")

    sources = {
        MANAGER: manager,
        DRIVER: rootfs / "usr/lib/dtbloader/dtbloaderaa64.efi",
        SYSTEMD: rootfs / "usr/lib/systemd/boot/efi/systemd-bootaa64.efi",
        BOARD: board,
    }
    # Never write a default boot path, loader.conf, or an EFI variable.
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        tree = Path(tmp) / "delta"
        for name, src in sources.items():
            dst = tree / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
            verify(dst, PIN[name])
        entry = tree / ENTRY
        entry.parent.mkdir(parents=True)
        entry.write_bytes(BLS)
        tree.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("manager", "rootfs", "board", "native", "radio", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    try:
        stage(**vars(parser.parse_args()))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("Staged five offline files. Requires the existing #188 ESP files.")
