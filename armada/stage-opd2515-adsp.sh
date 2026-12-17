#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 2 ]]; then
    printf 'Usage: %s ROOTFS LOCAL_ADSP_FIRMWARE\n' "$0" >&2
    exit 2
fi

root=$(realpath -e -- "$1")
source_dir=$(realpath -e -- "$2")
destination="$root/usr/lib/firmware/qcom/opd2515"
test "$root" != /
grep -qx 'ID=armada' "$root/usr/lib/os-release"
test "$(realpath -m -- "$destination")" = "$destination"

cd -- "$source_dir"
test -s SHA256SUMS
declare -a payload=()
while read -r hash name; do
    name=${name%$'\r'}
    [[ "$hash" =~ ^[0-9a-f]{64}$ && "$name" =~ ^adsp(_dtb)?\.(mdt|b[0-9]{2})$ ]]
    test -f "$name" && test ! -L "$name"
    payload+=("$name")
done < SHA256SUMS
printf '%s\n' "${payload[@]}" | grep -qx 'adsp.mdt'
printf '%s\n' "${payload[@]}" | grep -qx 'adsp_dtb.mdt'
sha256sum --strict -c SHA256SUMS

install -d -m 0755 "$destination"
install -m 0644 -- "${payload[@]}" "$destination/"
(
    cd -- "$destination"
    sha256sum --strict --quiet -c "$source_dir/SHA256SUMS"
)
printf 'Verified %s OPD2515 ADSP files in the root filesystem\n' "${#payload[@]}"
