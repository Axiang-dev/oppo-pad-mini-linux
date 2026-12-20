#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
export LC_ALL=C

if [[ $# != 2 ]]; then
    printf 'Usage: %s ROOTFS MONITOR_ASSETS\n' "$0" >&2
    exit 2
fi
root=$(realpath -e -- "$1")
here=$(cd -- "$(dirname -- "$0")" && pwd)
plugin=ksystemstats_plugin_gpu.so
home="$root/var/home/armada"
plugin_target="$home/.local/lib/opd2515/qt6/plugins/ksystemstats/$plugin"
service_target="$home/.config/systemd/user/plasma-ksystemstats.service.d/90-opd2515-adreno.conf"

test "$root" != /
grep -qx 'ID=armada' "$root/usr/lib/os-release"
test -x "$root/usr/bin/ksystemstats"
test -f "$root/usr/lib/systemd/user/plasma-ksystemstats.service"
if [[ "$2" == - ]]; then
    work=$(mktemp -d)
    trap 'rm -rf -- "$work"' EXIT
    artifacts="$work/monitor"
    bash "$here/build-opd2515-monitor.sh" "$root" - "$artifacts"
else
    artifacts=$(realpath -e -- "$2")
fi
for path in "$plugin_target" "$service_target"; do
    test "$(realpath -m -- "$path")" = "$path"
done
(
    cd -- "$artifacts"
    test -f "$plugin" && test ! -L "$plugin"
    sed 's/\r$//' SHA256SUMS |
        grep -Ex '[0-9a-f]{64}  ksystemstats_plugin_gpu\.so' | sha256sum --strict -c -
    readelf -h "$plugin" | grep -Eq 'Machine:[[:space:]]+AArch64$'
)

overview="$root/usr/share/plasma-systemmonitor/overview.page"
for sensor in cpu/all/usage gpu/all/usage memory/physical/used memory/physical/total memory/swap/used memory/swap/total; do
    grep -Fq "\"$sensor\"" "$overview"
done
read -r uid gid < <(awk -F: '$1 == "armada" && $6 == "/var/home/armada" {print $3, $4}' "$root/etc/passwd")
install -d -o "$uid" -g "$gid" -m 0755 "$(dirname -- "$plugin_target")" "$(dirname -- "$service_target")"
install -m 0644 -o "$uid" -g "$gid" "$artifacts/$plugin" "$plugin_target"
install -m 0644 -o "$uid" -g "$gid" "$here/device-config/90-opd2515-adreno.conf" "$service_target"
cmp "$artifacts/$plugin" "$plugin_target"
