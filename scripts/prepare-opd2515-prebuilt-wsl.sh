#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 3 ]]; then
    printf 'Usage: %s WINDOWS_RELEASE_ASSETS WINDOWS_DEVICE_INPUTS WSL_USER_ID\n' "$0" >&2
    exit 2
fi
test "$(id -u)" = 0
grep -qx 'VERSION_CODENAME=noble' /etc/os-release
repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
assets=$(wslpath -a -u "$1")
device=$(wslpath -a -u "$2")
owner=$3
[[ "$owner" =~ ^[0-9]+$ ]]
group=$(id -g "$owner")
python3 "$repo/scripts/fetch-opd2515-release-assets.py" "$assets" --verify-only
(cd "$device"; sha256sum --strict -c SHA256SUMS)

dependencies=(ca-certificates curl e2fsprogs skopeo umoci xz-utils)
missing=()
for package in "${dependencies[@]}"; do
    if [[ "$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null)" != installed ]]; then
        missing+=("$package")
    fi
done
if (( ${#missing[@]} )); then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing[@]}"
fi

session=$(mktemp -d /var/tmp/opd2515-prebuilt.XXXXXXXX)
printf 'Private WSL assembly directory: %s\n' "$session"
bash "$repo/armada/fetch-opd2515-oci.sh" "$session/oci"
bash "$repo/scripts/assemble-opd2515-installer-image.sh" "$assets" "$session/oci" "$device" \
    "$session/work" "$session/package"
chown "$owner:$group" "$session" "$session/package" "$session/package/"*
printf 'OPD2515_PACKAGE_READY=%s\n' "$(wslpath -w "$session/package")"
