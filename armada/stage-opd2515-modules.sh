#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 2 ]]; then
    printf 'Usage: %s ROOTFS_COPY KERNEL_ARTIFACT_DIR\n' "$0" >&2
    exit 2
fi
dir=$(cd -- "$(dirname -- "$0")" && pwd)
root=$(realpath -e -- "$1")
artifact=$(realpath -e -- "$2")
release=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["kernel"]["release"])' "$dir/opd2515-build.lock.json")
test "$root" != /
test -d "$root/usr/lib/modules"
test "$(realpath -e "$root/lib")" = "$root/usr/lib"
test "$(realpath -e "$root/etc")" = "$root/etc"
test -d "$root/etc/systemd/system"
grep -qx 'ID=armada' "$root/usr/lib/os-release"
test ! -e "$root/lib/modules/$release"
(
    cd "$artifact"
    grep -F '  kernel-modules.tar.xz' SHA256SUMS | sha256sum -c -
)
tar -xJf "$artifact/kernel-modules.tar.xz" --same-permissions -C "$root/usr"
(umask 022; depmod -b "$root" "$release")

python3 "$dir/stage-opd2515-profile.py" "$root"
python3 "$dir/stage-opd2515-performance.py" "$root"
bash "$dir/stage-opd2515-services.sh" "$root"
bash "$dir/check-opd2515-modules.sh" "$root" "$release"
