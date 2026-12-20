#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generate ArmadaRoot.cfg from the target GPT identifier and a local ext4 image."""

import argparse
import gzip
from pathlib import Path
import re
from uuid import UUID


def root_uuid(image):
    opener = gzip.open if image.suffix == ".gz" else open
    with opener(image, "rb") as stream:
        stream.seek(1024)
        superblock = stream.read(1024)
    if (len(superblock) != 1024 or superblock[0x38:0x3a] != b"\x53\xef"
            or superblock[0x78:0x88].rstrip(b"\0") != b"armada-root"):
        raise ValueError("Expected the raw ext4 image labeled armada-root")
    return UUID(bytes=superblock[0x68:0x78])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="Raw ext4 image or its gzip archive")
    parser.add_argument("partuuid", type=Path, help="The armada-root-partuuid file from the target tablet")
    parser.add_argument("output", type=Path, help="A new ArmadaRoot.cfg file")
    args = parser.parse_args()
    try:
        partition = args.partuuid.read_text(encoding="ascii").strip()
        if not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", partition):
            raise ValueError("Invalid Armada root partition UUID")
        partition_id = UUID(partition)
        filesystem_id = root_uuid(args.image)
        if not partition_id.int or not filesystem_id.int:
            raise ValueError("Both UUIDs must be nonzero")
        with args.output.open("xb") as output:
            output.write(f"OPD2515_ARMADA_ROOT_V1\nPARTUUID={partition_id}\nROOTUUID={filesystem_id}\n".encode("ascii"))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
