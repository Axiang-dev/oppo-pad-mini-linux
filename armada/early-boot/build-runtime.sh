#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 2 ]]; then
    printf 'Usage: %s PINNED_ARMADA_ROOT NEW_RUNTIME_DIRECTORY\n' "$0" >&2
    exit 2
fi

here=$(cd -- "$(dirname -- "$0")" && pwd)
root=$(realpath -e -- "$1")
output=$(realpath -m -- "$2")
test ! -e "$output"
test -d "$(dirname -- "$output")"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/runtime"

fetch_source() {
    local directory=$1 remote=$2 revision=$3
    git init -q "$directory"
    git -C "$directory" remote add origin "$remote"
    for attempt in 1 2 3; do
        if git -C "$directory" -c http.version=HTTP/1.1 fetch -q --depth=1 origin "$revision"; then
            break
        fi
        if [[ $attempt == 3 ]]; then
            return 1
        fi
    done
    git -C "$directory" checkout -q --detach FETCH_HEAD
    test "$(git -C "$directory" rev-parse HEAD)" = "$revision"
}

busybox_revision=8d953658e2028f3fe05a96e5984c44714afba7da
curl --fail --silent --show-error --location --retry 3 --output "$scratch/runtime/busybox" \
    "https://raw.githubusercontent.com/Magisk-Modules-Repo/busybox-ndk/$busybox_revision/busybox-arm64"
printf '%s  %s\n' c629fce4b0dd3ba9775f851d0941e74582115f423258d3a79800f2bd11d30f5c \
    "$scratch/runtime/busybox" | sha256sum -c -
chmod 0755 "$scratch/runtime/busybox"

python3 - "$root/usr/lib64/libgallium-26.2.6.so" "$scratch/runtime/libgallium.xz" <<'PY'
from pathlib import Path
import hashlib
import lzma
import struct
import sys

source, output = map(Path, sys.argv[1:])
mesa = bytearray(source.read_bytes())
before = "b44a8aa6b88d78230e20343bfd5628980446da2e642702c32ab9b713e69d5e6f"
after = "da4f2cb3100845bb80233d1ac49307d69ad9b326e903e2c165de0113e2296337"
if hashlib.sha256(mesa).hexdigest() != before:
    sys.exit("Mesa input does not match the pinned Armada OCI image")
offset = 0x259D100
if struct.unpack_from("<Q", mesa, offset)[0] != 0x44030A20:
    sys.exit("Unexpected Adreno 829 chip ID in pinned Mesa")
struct.pack_into("<Q", mesa, offset, 0xFFFF44030A20)
if hashlib.sha256(mesa).hexdigest() != after:
    sys.exit("Reconstructed Mesa payload does not match the validated version")
output.write_bytes(lzma.compress(mesa, check=lzma.CHECK_CRC32))
print("Mesa payload matches the validated userspace ABI")
PY
printf '%s  %s\n' 9460a129204d15d995b2c79d2e0c18ee5a5a86922a00e78a4107b645609d1c43 \
    "$scratch/runtime/libgallium.xz" | sha256sum -c -

fetch_source "$scratch/audioreach" https://github.com/linux-msm/audioreach-topology.git \
    592149f12d1606ba905f4a70dfa4d436c3aac160
fetch_source "$scratch/iceland" https://github.com/mzakamin-hub/iceland-mainline.git \
    ffadac46ae9d5ca537fcb321ab55269be769a799
reference="$scratch/iceland/packaging/arch/iceland-device/audio/topology"
m4 --fatal-warnings -I "$scratch/audioreach" -I "$reference" -I "$here/topology" \
    -D OPD2515_TEST_GAIN_LIMIT=82 -D OPD2515_FEEDBACK_FORMAT=S32_LE \
    "$here/topology/OPD2515-SpeakerFeedback.m4" > "$scratch/speaker.conf"
alsatplg -c "$scratch/speaker.conf" -o "$scratch/runtime/OPD2515-Speaker-feedback.bin"
printf '%s  %s\n' 42d5089df1c9df72e94da7a877aeef89ef55710d9ad47b2c4b86d38c23bdf30a \
    "$scratch/runtime/OPD2515-Speaker-feedback.bin" | sha256sum -c -

fetch_source "$scratch/fastrpc" https://github.com/qualcomm/fastrpc.git \
    cee3789f0dad7238908acf3c6fded7d17a71ba6a
bash "$here/build-fastrpc.sh" "$scratch/fastrpc" "$scratch/runtime/fastrpc-arm64.tar.xz"
bash "$here/build-helpers.sh" "$scratch/runtime"

mkdir -- "$output"
cp -a "$scratch/runtime/." "$output"
(cd "$output"; sha256sum -- * > SHA256SUMS)
printf 'Prepared early-boot runtime at %s\n' "$output"
