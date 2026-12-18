#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 10 ]]; then
    printf 'Usage: %s ADB_SERIAL OCI_CACHE RAW_CONFIG KERNEL_ARCHIVE EDK2_INCLUDE NATIVE_MULTI_DTB RPM_CACHE MONITOR_ASSETS NEW_WORK NEW_OUTPUT\n' "$0" >&2
    exit 2
fi

serial=$1
cache=$(realpath -e -- "$2")
config=$(realpath -e -- "$3")
archive=$(realpath -e -- "$4")
edk2=$(realpath -e -- "$5")
template=$(realpath -e -- "$6")
rpms=$(realpath -e -- "$7")
monitor=$(realpath -e -- "$8")
work=$(realpath -m -- "$9")
output=$(realpath -m -- "${10}")
here=$(cd -- "$(dirname -- "$0")" && pwd)
test "$(id -u)" -eq 0
test ! -e "$work"
test ! -e "$output"
[[ "$work" != "$output" && "$work" != "$output/"* && "$output" != "$work/"* ]]
for tool in python3 umoci git cpio dtc depmod modinfo systemctl readelf mke2fs e2fsck blkid clang lld-link; do
    command -v "$tool" >/dev/null
done
mkdir -m 0700 -- "$work"
stock="$work/device-inputs"
boot="$work/boot"
runtime="$work/runtime"
uuid=$(cat /proc/sys/kernel/random/uuid)
python3 "$here/../scripts/collect-opd2515-coloros.py" --adb "${OPD2515_ADB:-adb}" \
    --serial "$serial" --speaker-calibration --root-partition "$stock"

python3 "$here/unpack-rootfs.py" "$cache" "$config" "$work/armada"
root="$work/armada/bundle/rootfs"
bash "$here/early-boot/build-runtime.sh" "$root" "$runtime"
bash "$here/early-boot/build-locked-kernel.sh" "$archive" "$stock" "$runtime" "$edk2" "$template" "$uuid" "$boot"
bash "$here/stage-opd2515-rootfs.sh" "$root" "$boot" "$stock" "$stock/adsp" "$rpms" "$monitor" "$stock/bluetooth-address"
bash "$here/pack-opd2515-rootfs.sh" "$root" "$boot" "$uuid" "$output" NativeGh184Runtime
