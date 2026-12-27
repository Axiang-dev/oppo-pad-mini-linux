#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 3 ]]; then
    printf 'Usage: %s ROOTFS VERIFIED_RELEASE_ASSETS RPM_CACHE\n' "$0" >&2
    exit 2
fi

here=$(cd -- "$(dirname -- "$0")" && pwd)
root=$(realpath -e -- "$1")
assets=$(realpath -e -- "$2")
rpm_cache=$(realpath -m -- "$3")
rpm_manifest="$here/device-config/input/fcitx-rpms.SHA256SUMS"
if [[ ! -e "$rpm_cache" ]]; then
    python3 "$here/fetch-fedora-rpms.py" "$rpm_manifest" "$rpm_cache"
fi
(cd "$rpm_cache"; sha256sum --strict -c "$rpm_manifest")

tar -xJf "$assets/opd2515-system-addon.tar.xz" -C "$root" --numeric-owner --same-permissions

python3 "$here/stage-opd2515-profile.py" "$root"
python3 "$here/stage-opd2515-performance.py" "$root"
bash "$here/stage-opd2515-services.sh" "$root"
bash "$here/stage-opd2515-swap.sh" "$root"
rpm_target="$root/var/lib/opd2515/fcitx-rpms"
while read -r digest filename; do
    name=${filename#./}
    [[ "$digest" =~ ^[a-f0-9]{64}$ && "$name" =~ ^[A-Za-z0-9.+_-]+\.rpm$ ]]
    install -m 0644 -- "$rpm_cache/$name" "$rpm_target/"
done < "$rpm_manifest"
(cd "$rpm_target"; sha256sum --strict -c SHA256SUMS)
test -s "$root/var/home/armada/.local/lib/opd2515/qt6/plugins/ksystemstats/ksystemstats_plugin_gpu.so"
