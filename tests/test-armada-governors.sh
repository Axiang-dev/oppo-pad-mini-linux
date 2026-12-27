#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
root=$tmp/root
base=$tmp/run
units=$base/systemd/system
conf=$units/tuned.service.d/50-opd2515-governors.conf
stage() { sh "$repo/armada/early-boot/sources/bin/armada-governors" "$root" "$base" "$units" "$(command -v env)"; }
stage
test ! -e "$conf"
mkdir -p "$root"/{usr/libexec/armada,usr/lib/armada/devices,etc/systemd/system/multi-user.target.wants}
touch "$root/usr/lib/armada/devices/oppo-pad-mini.conf" "$root/etc/systemd/system/multi-user.target.wants/armada-powerd.service"
touch "$root/usr/libexec/armada/armada-powerd"
chmod +x "$root/usr/libexec/armada/armada-powerd"
for p in balanced powersave throughput-performance; do
    dir=$root/usr/lib/tuned/profiles/$p
    mkdir -p "$dir"
    printf '[cpu]\ngovernor=schedutil\nboost=1\n[disk]\ngovernor=keep\n' > "$dir/tuned.conf"
done
stage
test "$(grep -c '^BindReadOnlyPaths=' "$conf")" = 3
for p in balanced powersave throughput-performance; do
    orig=/usr/lib/tuned/profiles/$p/tuned.conf
    grep -Fxq "BindReadOnlyPaths=$base/tuned/$p.conf:$orig" "$conf"
    grep -Fxq 'governor=schedutil' "$root$orig"
    sed '2d' "$root$orig" | cmp - "$base/tuned/$p.conf"
done
mkdir -p "$root/etc/tuned/profiles/balanced"
touch "$root/etc/tuned/profiles/balanced/tuned.conf"
stage
if grep -q '/balanced.conf:' "$conf"; then exit 1; fi
echo 'Only CPU governor settings hidden from TuneD'
