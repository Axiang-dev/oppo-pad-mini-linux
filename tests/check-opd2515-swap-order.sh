#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Resolve the actual swap and tmpfs ordering without starting either unit.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
swap=var-lib-opd2515-swap-swapfile.swap
service=opd2515-swapfile.service
# Refresh a stale seed, then refresh the complete root independently.
root="$work/root"
units="$root/etc/systemd/system"
stage="$repo/armada/stage-opd2515-swap.sh"
mkdir -p "$units" "$root/usr/lib/systemd/system"
printf '[Unit]\nDescription=Test swap target\n' >"$root/usr/lib/systemd/system/swap.target"
touch "$units/opd2515-bluetooth-address.service"
if bash "$stage" "$root" 2>/dev/null; then exit 1; fi
for mode in addon rootfs; do
    args=()
    if [[ $mode == addon ]]; then
        args+=(--addon)
    else
        echo 'ID=armada' >"$root/usr/lib/os-release"
    fi
    echo 'After=local-fs.target' >"$units/$service"
    bash "$stage" "$root" "${args[@]}"
    bash "$stage" "$root" "${args[@]}"
    cmp "$repo/armada/device-config/$service" "$units/$service"
    cmp "$repo/armada/device-config/$swap" "$units/$swap"
    systemctl --root="$root" is-enabled --quiet "$swap"
    test ! -e "$root/var/lib/opd2515/swap/swapfile"
done
cp "$units/$swap" "$work/"
sed 's|^ExecStart=/etc/opd2515/create-swap$|ExecStart=/bin/true|' \
    "$units/$service" >"$work/$service"
grep -Fxq 'After=systemd-remount-fs.service' "$work/$service"
grep -Fxq 'RequiresMountsFor=/var/lib/opd2515/swap' "$work/$service"
grep -Fxq 'WantedBy=swap.target' "$work/$swap"
mkdir "$work/swap.target.wants" "$work/local-fs.target.wants"
ln -s "../$swap" "$work/swap.target.wants/$swap"
ln -s ../tmp.mount "$work/local-fs.target.wants/tmp.mount"
if [[ $# -gt 0 ]]; then
    cp "$1" "$work/tmp.mount"
else
    cat >"$work/tmp.mount" <<'EOF'
[Unit]
DefaultDependencies=no
Before=local-fs.target umount.target
After=swap.target
Conflicts=umount.target
[Mount]
What=tmpfs
Where=/tmp
Type=tmpfs
EOF
fi
export SYSTEMD_UNIT_PATH="$work:" LC_ALL=C
verify() {
    systemd-analyze verify --man=no "$work/tmp.mount" "$work/$swap" local-fs.target swap.target >"$work/log" 2>&1
}
if ! verify || grep -qi 'ordering cycle' "$work/log"; then
    cat "$work/log" >&2
    exit 1
fi
sed -i 's/^After=systemd-remount-fs.service$/After=local-fs.target/' "$work/$service"
verify || true
grep -qi 'ordering cycle' "$work/log" || { cat "$work/log" >&2; exit 1; }
echo 'Swap graph passed and the previous ordering cycle was detected.'
