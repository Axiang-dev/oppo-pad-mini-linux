#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 9 ]]; then
    printf 'Usage: %s ADB_SERIAL OCI_CACHE RAW_CONFIG VERIFIED_BOOT RPM_CACHE MONITOR_ASSETS PRIVATE_INPUTS NEW_WORK NEW_OUTPUT\n' "$0" >&2
    exit 2
fi

test "$(id -u)" -eq 0
here=$(cd -- "$(dirname -- "$0")" && pwd)
boot=$(realpath -e -- "$4")
inputs=$(realpath -m -- "$7")
work=$(realpath -m -- "$8")
output=$(realpath -m -- "$9")
for path in "$inputs" "$work" "$output"; do
    test ! -e "$path"
done
if [[ "$inputs" == "$work" || "$inputs" == "$output" || "$inputs" == "$work/"* || "$inputs" == "$output/"* || "$work" == "$inputs/"* || "$output" == "$inputs/"* ]]; then
    printf 'Private inputs, build work, and output need separate directories\n' >&2
    exit 2
fi

ramdisk="$boot/inputs/rebuilt-autonomous.cpio"
boot_script=$(cpio -i --quiet --to-stdout -F "$ramdisk" bin/boot-armada)
uuid=$(sed -n 's/^armada_uuid=//p' <<<"$boot_script")
[[ "$uuid" =~ ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$ ]]

python3 "$here/../scripts/collect-opd2515-coloros.py" \
    --adb "$(printenv OPD2515_ADB 2>/dev/null || printf adb)" --serial "$1" \
    --boot-ramdisk "$ramdisk" "$inputs"
bash "$here/build-opd2515-package.sh" \
    "$2" "$3" "$boot" "$inputs" "$inputs/adsp" "$5" "$6" \
    "$inputs/bluetooth-address" "$uuid" "$work" "$output"
