#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Exercise the boot selector with the bind operation captured in a fixture.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
root=$tmp/root
dir=$root/etc/sddm.conf.d
mkdir -p "$dir"
src="$repo/armada/early-boot/sources/bin/boot-armada"
sed -n '/^    login_dir=/,/^    fi$/p' "$src" > "$tmp/session"
test -s "$tmp/session"
export bb=session_command
session_command() {
    if [[ $1 == mount ]]; then
        [[ $2 == --bind && $3 == "$base/sddm.conf.d" && $4 == "$dir" ]]
    else
        command "$@"
    fi
}
fail() { echo "$*" >&2; exit 1; }
start() {
    base=$tmp/$1
    mkdir "$base"
    sessions_mounted=0
    # shellcheck disable=SC1090
    source "$tmp/session"
}
session() { awk -F= '/^Session=/{s=$2}END {print s}' "$base"/sddm.conf.d/*.conf; }
printf '[Autologin]\nSession=gamescope-session-steam.desktop\nUser=armada\nRelogin=true\n' > "$dir/armada.conf"
echo 'InputMethod=qtvirtualkeyboard' > "$dir/virtualkbd.conf"
start clean
test "$sessions_mounted" = 1
test "$(session)" = armada-plasma.desktop
cp "$base/desktop-default" "$dir/zzz-opd2515-desktop.conf"
for f in zz-holo-autologin zz-steamos-autologin zzt-steamos-temp-login; do
    printf '[Autologin]\nSession=gamescope-wayland.desktop\n' > "$dir/$f.conf"
done
before=$(sha256sum "$dir"/*)
start upgrade
test "$(session)" = armada-plasma.desktop
cmp "$dir/virtualkbd.conf" "$base/sddm.conf.d/virtualkbd.conf"
for choice in gamescope-wayland.desktop armada-plasma.desktop gamescope-session-steam.desktop; do
    printf '[Autologin]\nSession=%s\n' "$choice" > "$base/sddm.conf.d/zz-steamos-autologin.conf"
    test "$(session)" = "$choice"
done
start reboot
test "$(session)" = armada-plasma.desktop
test "$before" = "$(sha256sum "$dir"/*)"
echo 'Session=custom.desktop' > "$dir/zzz-opd2515-desktop.conf"
start custom
test "$sessions_mounted" = 0
echo 'Desktop default and temporary session selection passed'
