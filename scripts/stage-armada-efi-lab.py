#!/usr/bin/env python3
"""Stage one Armada EFI 0.8 menu entry for a verified offline lab pair."""
import argparse
import hashlib
import tempfile
from pathlib import Path

# Exact local test baseline. Never ship the debug loader or device firmware.
PAIRS = {
    200: {
        "NativeTest200.efi": "e95d9ea23828d87b52b1db2085c9347c243f27fda5132d6693fa2bde9e6c8617",
        "NativeTest200.img": "5ae2df68b39bca79d35a94843dadf9d0fc1df65ea8ed45f79dccb1d0a2f82f48",
    },
    199: {
        "NativeTest199.efi": "117e519f363c29b7d0b11f51118fd01c25262ab70f9737a1eff25717c4df8177",
        "NativeTest199.img": "831b0f5e6ce5da9a78ddeb920e8298f98a092aa6d114d305d976344d3e5bc5ef",
    },
    198: {
        "NativeTest198.efi": "66c2d01166ca4abe144d53eda62ea8fe42e4fae9af409d21bf1f4352ed122731",
        "NativeTest198.img": "dcae9fff65659cabd026935434d76237fa41b3318ac0b443e46b8544f200cb8a",
    },
    197: {
        "NativeTest197.efi": "d439227016eaf57247da0a9e9d8f4f17f274863e790b02751836b753233b214d",
        "NativeTest197.img": "8a71dc46a132ec2899e5b6e13dba07a370be6e19be6a692fa6f2687bf2fc97e0",
    },
    196: {
        "NativeTest196.efi": "dbca39fff4b15080450fc216021b806177903c0c910e1a460e9d231273154736",
        "NativeTest196.img": "fdc73ed9144276ddc4b7f2390f302e799f49902dc94cc5a7ccbbbc62d79906e4",
    },
    195: {
        "NativeTest195.efi": "18b22d5a0dc15b2e4f788b24a471bfd14ff175e18f2f2f95f71b1d9cd9438837",
        "NativeTest195.img": "c84cae3bdc3bcba6645e28896beef32d82939834b021977d32d95b88532f43a3",
    },
    194: {
        "NativeTest194.efi": "2bf3d6a273e4dc2796b2db74aa5d512852aae140a23b67454e570fa2c3cfafec",
        "NativeTest194.img": "939254971be917793886922965b41c802eb3c515aa8e3541d4914c3dbfbf624b",
    },
    193: {
        "NativeTest193.efi": "228e1d45f352c9a67e3223c11fbb839f28ce87656c3d4b99cacd5a6965e2f6bf",
        "NativeTest193.img": "42d3cd8cad054aa390fe48138b1bd13e3f0ad2b81872f26f01ccbbf3877c96ba",
    },
    188: {
        "NativeTest188.efi": "a9ebae1b3747a7ad22f0f8dba4929c45024c1540a1269856eb3d4e5aa8aee895",
        "NativeTest188.img": "ae5aed7542380bb61fe398676376ab4895923bdb68fd6a91e795e30c930c153e",
    },
}
BASE = {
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
# #194 split the last 8 KiB of firmware-hold into gpu-microcode.
# #195 on the tablet still uses the original menu DTB.
SPLIT_BOARD = "17fedd934cb707455b10cde98d718e00f1e2baea5a9d6cc9903f58d93f3ccf6a"


def menu_pins(candidate):
    return PIN if candidate <= 195 else PIN | {BOARD: SPLIT_BOARD}


def verify(path, digest):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    if h.hexdigest() != digest:
        raise ValueError(f"unexpected SHA-256 for {path.name}")


def stage(manager, rootfs, board, native, radio, output, *, candidate=188):
    if candidate not in PAIRS:
        raise ValueError("unverified lab version")
    if output.exists() or output.is_symlink():
        raise FileExistsError("choose a new offline output directory")
    for name, digest in (BASE | PAIRS[candidate]).items():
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
        pins = menu_pins(candidate)
        for name, src in sources.items():
            dst = tree / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
            verify(dst, pins[name])
        entry = tree / ENTRY
        entry.parent.mkdir(parents=True)
        entry.write_bytes(f"title Armada OPD2515 lab {candidate}\n"
                          f"efi /EFI/Armada/NativeTest{candidate}.efi\n".encode("ascii"))
        tree.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("manager", "rootfs", "board", "native", "radio", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--candidate", type=int, choices=sorted(PAIRS), default=188)
    args = parser.parse_args()
    try:
        stage(**vars(args))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"Staged five offline files. Requires the existing #{args.candidate} ESP files.")
