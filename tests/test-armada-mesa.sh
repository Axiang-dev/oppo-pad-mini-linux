#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
root=$tmp/root
lib=libgallium-26.2.6.so
target=$root/usr/lib64/$lib
unit=plasma-kwin_wayland.service
dropin=systemd/user/$unit.d/50-opd2515-mesa.conf
mkdir -p "$root/usr/lib64" "$root/usr/lib/systemd/user" "$root/usr/bin"
kwin=$root/usr/bin/kwin_wayland
wrapper=${kwin}_wrapper
service=$root/usr/lib/systemd/user/$unit
mkdir -p "$root/usr/lib/armada/devices"
touch "$root/usr/lib/armada/devices/oppo-pad-mini.conf"
printf kwin >"$kwin"
printf wrapper >"$wrapper"
printf service >"$service"
chmod 0755 "$kwin" "$wrapper"
printf stock >"$target"
printf patched >"$tmp/patch"
xz -c "$tmp/patch" >"$tmp/lib.xz"
src=$repo/armada/early-boot/sources/bin
sed -e "s/b44a8aa6[0-9a-f]\\{56\\}/$(sha256sum "$target" | cut -d' ' -f1)/" \
    -e "s/da4f2cb3[0-9a-f]\\{56\\}/$(sha256sum "$tmp/patch" | cut -d' ' -f1)/" \
    -e "s/dd72ca51[0-9a-f]\\{56\\}/$(sha256sum "$kwin" | cut -d' ' -f1)/" \
    -e "s/65b82814[0-9a-f]\\{56\\}/$(sha256sum "$wrapper" | cut -d' ' -f1)/" \
    -e "s/7b9e88ff[0-9a-f]\\{56\\}/$(sha256sum "$service" | cut -d' ' -f1)/" \
    "$src/armada-mesa" >"$tmp/stage"
stage() {
    base=$tmp/$1/run/opd2515-armada
    mkdir -p "$base"
    if [[ ${2:-} == diagnostic ]]; then touch "$base/diagnostic-console"; fi
    sh "$tmp/stage" "$root" "$base" "$tmp/lib.xz" "$(command -v env)"
}
stage exact
cmp "$base/mesa/$lib" "$tmp/patch"
test "$(stat -c %a "$base/mesa/$lib")" = 644
test "$(cat "$target")" = stock
test -x "$base/mesa-session"
# A private user mount namespace breaks Xwayland socket ownership.
test ! -e "$tmp/exact/run/$dropin"
test -s "$tmp/exact/run/environment.d/60-opd2515-mesa.conf"
sed 's|^exec /usr/share/sddm/scripts/wayland-session |printf "%s\\n" "$LD_LIBRARY_PATH" |' \
    "$base/mesa-session" > "$tmp/fake"
prefix=/run/opd2515-armada/mesa
test "$(env -u LD_LIBRARY_PATH sh "$tmp/fake" 'a b')" = "$(printf '%s\na b' "$prefix")"
for existing in "/opt/driver" "$prefix:/opt/driver"; do
    test "$(LD_LIBRARY_PATH="$existing" sh "$tmp/fake")" = "$prefix:/opt/driver"
done
stage gpu diagnostic
cmp "$kwin" "$base/kwin/kwin_wayland"
test ! "$kwin" -ef "$base/kwin/kwin_wayland"
test "$(stat -c %a "$base/kwin/kwin_wayland")" = 755
conf=$tmp/gpu/run/$dropin
grep -Fxq 'Environment=PATH=/run/opd2515-armada/kwin:/usr/local/bin:/usr/bin:/usr/local/sbin:/usr/sbin' "$conf"
grep -Fxq "Environment=LD_LIBRARY_PATH=$prefix" "$conf"
! grep -Eq 'Bind(ReadOnly)?Paths|ExecStart|PrivateUsers' "$conf"
! grep -q '/kwin:' "$tmp/gpu/run/environment.d/60-opd2515-mesa.conf"
for f in "$kwin" "$wrapper" "$service"; do
    mv "$f" "$f.orig"
    printf updated >"$f"
    chmod 755 "$f"
    name=changed-$(basename "$f")
    stage "$name" diagnostic
    test ! -e "$tmp/$name/run/$dropin"
    test ! -d "$base/kwin"
    mv "$f.orig" "$f"
done
mv "$kwin" "$kwin.orig"
ln -s "$kwin.orig" "$kwin"
stage kwin-link diagnostic
test ! -e "$tmp/kwin-link/run/$dropin"
mv -T "$kwin.orig" "$kwin"

printf corrupted | xz -c > "$tmp/lib.xz"
if stage bad diagnostic 2>/dev/null; then exit 1; fi
test ! -e "$base/mesa-session"
test ! -e "$base/mesa/$lib"
test ! -e "$tmp/bad/run/$dropin"
test ! -d "$tmp/bad/run/environment.d"
printf upgraded > "$tmp/replacement"
mv "$tmp/replacement" "$target"
stage changed diagnostic
test ! -e "$tmp/changed/run/$dropin"
test ! -d "$base/mesa"
mv "$target" "$tmp/orig"
ln -s "$tmp/orig" "$target"
stage link
test ! -d "$base/mesa"
! grep -q 'mesa_target\|--bind .*gallium' "$src/boot-armada"
echo 'Mesa compatibility and RPM replacement fixtures passed'
