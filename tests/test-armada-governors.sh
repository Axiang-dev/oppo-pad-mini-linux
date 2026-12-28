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
helper=$repo/armada/early-boot/sources/bin/armada-governors
if (( $# > 1 )); then
    echo "Usage: $0 [PINNED_ARMADA_ROOT]" >&2
    exit 2
fi
stage() { sh "$helper" "$root" "$base" "$units" "$(command -v env)"; }
stage
test ! -e "$conf"
mkdir -p "$root"/{usr/libexec/armada,usr/lib/armada/devices,etc/systemd/system/multi-user.target.wants}
touch "$root/usr/lib/armada/devices/oppo-pad-mini.conf" "$root/etc/systemd/system/multi-user.target.wants/armada-powerd.service"
touch "$root/usr/libexec/armada/armada-powerd"
chmod +x "$root/usr/libexec/armada/armada-powerd"
for p in balanced powersave throughput-performance; do
    dir=$root/usr/lib/tuned/profiles/$p
    mkdir -p "$dir"
    if [[ $# == 1 ]]; then
        cp "$1/usr/lib/tuned/profiles/$p/tuned.conf" "$dir/tuned.conf"
    else
        printf '[cpu]\ngovernor=schedutil\nboost=1\n[disk]\ngovernor=keep\n' > "$dir/tuned.conf"
    fi
    cp "$dir/tuned.conf" "$tmp/$p.orig"
done
if [[ $# == 0 ]]; then
    # CI has no Armada image. Substitute only the fixture's digest.
    digest=$(sha256sum "$tmp/balanced.orig" | cut -d ' ' -f1)
    sed -E "s/digest=[a-f0-9]{64}/digest=$digest/" "$helper" > "$tmp/governors"
    helper=$tmp/governors
fi
stage
test "$(grep -c '^BindReadOnlyPaths=' "$conf")" = 3
for p in balanced powersave throughput-performance; do
    orig=/usr/lib/tuned/profiles/$p/tuned.conf
    grep -Fxq "BindReadOnlyPaths=$base/tuned/$p.conf:$orig" "$conf"
    cmp "$tmp/$p.orig" "$root$orig"
    sed '0,/^governor=/{ /^governor=/d; }' "$root$orig" | cmp - "$base/tuned/$p.conf"
done
mkdir -p "$root/etc/tuned/profiles/balanced"
touch "$root/etc/tuned/profiles/balanced/tuned.conf"
stage
if grep -q '/balanced.conf:' "$conf"; then exit 1; fi
# A changed packaged profile must not suppress handling of the others.
printf '\n# local change\n' >> "$root/usr/lib/tuned/profiles/powersave/tuned.conf"
stage
test "$(grep -c '^BindReadOnlyPaths=' "$conf")" = 1
grep -q '/throughput-performance.conf:' "$conf"
# Even if the bytes still match, do not bind over a symlink or remove
# the governor from a different profile because a package went missing.
balanced=$root/usr/lib/tuned/profiles/balanced/tuned.conf
powersave=$root/usr/lib/tuned/profiles/powersave/tuned.conf
rm "$root/etc/tuned/profiles/balanced/tuned.conf" "$balanced" "$powersave"
ln -s "$tmp/balanced.orig" "$balanced"
stage
test "$(grep -c '^BindReadOnlyPaths=' "$conf")" = 1
grep -q '/throughput-performance.conf:' "$conf"
ln -s /dev/null "$root/etc/systemd/system/armada-powerd.service"
rm "$conf"
stage
test ! -e "$conf"
echo 'Only CPU governor settings hidden from TuneD'
