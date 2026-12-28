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
    units=$base/systemd/system
    mkdir -p "$units"
    touch "$base/mesa-session"
    chmod +x "$base/mesa-session"
    sessions_mounted=0
    # shellcheck disable=SC1090
    source "$tmp/session"
}
session() { awk -F= '/^Session=/{s=$2}END {print s}' "$base"/sddm.conf.d/*.conf; }
printf '[Autologin]\nSession=gamescope-session-steam.desktop\nUser=armada\nRelogin=true\n' > "$dir/armada.conf"
echo 'InputMethod=qtvirtualkeyboard' > "$dir/virtualkbd.conf"
mkdir -p "$root/usr/share/sddm/scripts"
touch "$root/usr/share/sddm/scripts/wayland-session"
chmod +x "$root/usr/share/sddm/scripts/wayland-session"
start clean
grep -Fxq SessionCommand=/run/opd2515-armada/mesa-session "$base/sddm.conf.d/60-opd2515-mesa.conf"
printf '[Wayland]\nSessionCommand=/opt/owner\n' > "$dir/local.conf"
start custom_command
test ! -e "$base/sddm.conf.d/60-opd2515-mesa.conf"
rm "$dir/local.conf"
test "$sessions_mounted" = 1
test "$(session)" = armada-plasma.desktop
override=armada-session-default.service.d/50-opd2515-desktop.conf
test ! -e "$units/$override"
# In the locked rootfs this oneshot runs between initramfs and SDDM.
# Replacing the seed alone would still drop the user into Game Mode.
vendor=$root/usr/lib/systemd/system/armada-session-default.service
control=/usr/libexec/armada/session-control
mkdir -p "$(dirname "$vendor")" "$(dirname "$root$control")"
printf '[Service]\nExecStart=%s default-gamemode\n' "$control" > "$vendor"
touch "$root$control"
chmod 755 "$root$control"
apply_default() {
    local action
    action=$(awk -F= '/^ExecStart=/{a=$2}END{print a}' "$vendor" "$units/$override")
    grep -Fxq 'ExecStart=' "$units/$override"
    grep -Fxq 'Before=sddm.service' "$units/$override"
    case "$action" in
        "$control default-desktop") choice=armada-plasma.desktop ;;
        "$control default-gamemode") choice=gamescope-session-steam.desktop ;;
        *) return 1 ;;
    esac
    printf '[Autologin]\nSession=%s\n' "$choice" > "$base/sddm.conf.d/zz-holo-autologin.conf"
    rm -f "$base/sddm.conf.d/zz-steamos-autologin.conf"
}
cp "$base/desktop-default" "$dir/zzz-opd2515-desktop.conf"
for f in zz-holo-autologin zz-steamos-autologin zzt-steamos-temp-login; do
    printf '[Autologin]\nSession=gamescope-wayland.desktop\n' > "$dir/$f.conf"
done
before=$(sha256sum "$dir"/*)
start upgrade
apply_default
test "$(session)" = armada-plasma.desktop
cmp "$dir/virtualkbd.conf" "$base/sddm.conf.d/virtualkbd.conf"
for choice in gamescope-wayland.desktop armada-plasma.desktop gamescope-session-steam.desktop; do
    printf '[Autologin]\nSession=%s\n' "$choice" > "$base/sddm.conf.d/zz-steamos-autologin.conf"
    test "$(session)" = "$choice"
done
start reboot
apply_default
test "$(session)" = armada-plasma.desktop
test "$before" = "$(sha256sum "$dir"/*)"
mkdir -p "$root/etc/systemd/system/armada-session-default.service.d"
start owner
test ! -e "$units/$override"
rmdir "$root/etc/systemd/system/armada-session-default.service.d"
echo 'Session=custom.desktop' > "$dir/zzz-opd2515-desktop.conf"
start custom
test "$sessions_mounted" = 0
test ! -e "$units/$override"
echo 'Desktop default and temporary session selection passed'
