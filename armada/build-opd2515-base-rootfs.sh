#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 7 ]]; then
    printf 'Usage: %s OCI_CACHE RAW_CONFIG KERNEL_ARTIFACTS RPM_CACHE MONITOR_ASSETS NEW_WORK NEW_OUTPUT\n' "$0" >&2
    exit 2
fi

here=$(cd -- "$(dirname -- "$0")" && pwd)
work=$(realpath -m -- "$6")
output=$(realpath -m -- "$7")
test "$(id -u)" -eq 0
test ! -e "$work"
test ! -e "$output"
[[ "$work" != "$output" && "$work" != "$output/"* && "$output" != "$work/"* ]]

python3 "$here/unpack-rootfs.py" "$1" "$2" "$work"
root="$work/bundle/rootfs"
bash "$here/stage-opd2515-modules.sh" "$root" "$3"
bash "$here/stage-opd2515-input.sh" "$root" "$4"
bash "$here/stage-opd2515-swap.sh" "$root"
bash "$here/stage-opd2515-monitor.sh" "$root" "$5"

private_paths=(
    etc/opd2515/bluetooth-address
    usr/lib/firmware/qcom/opd2515
    usr/lib/firmware/vnd_tp_fw_main.bin
)
for path in "${private_paths[@]}"; do
    if [[ -e "$root/$path" || -L "$root/$path" ]]; then
        printf 'Unexpected device-specific input in the base rootfs: %s\n' "$path" >&2
        exit 1
    fi
done

mkdir -m 0700 -- "$output"
image="$output/armada-base.ext4"
install -m 0600 /dev/null "$image"
truncate -s 32G "$image"
mke2fs -q -t ext4 -L armada-base -m 1 -d "$root" "$image"
e2fsck -fn "$image" | tee "$output/e2fsck.txt"
zstd -T4 -3 -c "$image" > "$output/armada-base.ext4.zst.tmp"
mv -- "$output/armada-base.ext4.zst.tmp" "$output/armada-base.ext4.zst"
cp "$here/opd2515-build.lock.json" "$output/"
(
    cd "$output"
    sha256sum armada-base.ext4.zst opd2515-build.lock.json > SHA256SUMS.tmp
    mv -- SHA256SUMS.tmp SHA256SUMS
)
printf 'Prepared the base rootfs for local device-specific assembly at %s\n' "$output"
