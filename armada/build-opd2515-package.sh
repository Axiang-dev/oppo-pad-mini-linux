#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 11 ]]; then
    printf 'Usage: %s OCI_CACHE RAW_CONFIG VERIFIED_BOOT STOCK_FIRMWARE ADSP_FIRMWARE RPM_CACHE MONITOR_ASSETS BT_ADDRESS_FILE ROOT_UUID NEW_WORK NEW_OUTPUT\n' "$0" >&2
    exit 2
fi
cache=$(realpath -e -- "$1")
config=$(realpath -e -- "$2")
boot=$(realpath -e -- "$3")
firmware=$(realpath -e -- "$4")
adsp=$(realpath -e -- "$5")
rpms=$(realpath -e -- "$6")
monitor=$(realpath -e -- "$7")
address_file=$(realpath -e -- "$8")
uuid=$9
work=$(realpath -m -- "${10}")
output=$(realpath -m -- "${11}")
here=$(cd -- "$(dirname -- "$0")" && pwd)

test "$(id -u)" -eq 0
[[ "$uuid" =~ ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$ ]]
test ! -e "$work"
test ! -e "$output"
[[ "$work" != "$output" && "$work" != "$output/"* && "$output" != "$work/"* ]]
for tool in python3 umoci git cpio depmod modinfo systemctl readelf mke2fs e2fsck blkid; do
    command -v "$tool" >/dev/null
done

commit=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["kernel"]["commit"])' "$here/opd2515-build.lock.json")
test "$(git -C "$boot/linux-clean" rev-parse HEAD)" = "$commit"
(
    cd "$boot/result"
    sha256sum --strict -c SHA256SUMS
)
boot_script=$(cpio -i --quiet --to-stdout -F "$boot/inputs/rebuilt-autonomous.cpio" bin/boot-armada)
grep -Fxq "armada_uuid=$uuid" <<<"$boot_script"

python3 "$here/unpack-rootfs.py" "$cache" "$config" "$work"
root="$work/bundle/rootfs"
bash "$here/stage-opd2515-modules.sh" "$root" "$boot/result"
bash "$here/stage-opd2515-input.sh" "$root" "$rpms"
bash "$here/stage-opd2515-device.sh" "$root" "$boot" "$firmware" "$adsp" "$address_file"
bash "$here/stage-opd2515-swap.sh" "$root"
bash "$here/stage-opd2515-monitor.sh" "$root" "$monitor"

mkdir -m 0700 -- "$output"
install -m 0600 "$boot/result/NativeGh184.efi" "$boot/result/NativeGh184.img" "$output/"
image="$output/armada-root.ext4"
install -m 0600 /dev/null "$image"
truncate -s 32G "$image"
mke2fs -q -t ext4 -L armada-root -U "$uuid" -m 1 -d "$root" "$image"
e2fsck -fn "$image" | tee "$output/e2fsck.txt"
test "$(blkid -p -s UUID -o value "$image")" = "$uuid"
test "$(blkid -p -s LABEL -o value "$image")" = armada-root
(
    cd "$output"
    sha256sum NativeGh184.efi NativeGh184.img armada-root.ext4 > SHA256SUMS
)
printf 'OPD2515 package verified at %s\n' "$output"
