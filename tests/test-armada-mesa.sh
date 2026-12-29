#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
root=$tmp/root
lib=libgallium-26.2.6.so
target=$root/usr/lib64/$lib
dropin=systemd/system/sddm.service.d/50-opd2515-mesa.conf
mkdir -p "$root/usr/lib64" "$root/usr/lib/systemd/system" "$root/usr/bin"
mkdir -p "$root/usr/lib/armada/devices"
profile=$root/usr/lib/armada/devices/oppo-pad-mini.conf
service=$root/usr/lib/systemd/system/sddm.service
touch "$profile" "$service" "$root/usr/bin/ldconfig"
chmod 0755 "$root/usr/bin/ldconfig"
printf stock >"$target"
printf patched >"$tmp/patch"
xz -c "$tmp/patch" >"$tmp/lib.xz"
src=$repo/armada/early-boot/sources/bin
sed -e "s/b44a8aa6[0-9a-f]\\{56\\}/$(sha256sum "$target" | cut -d' ' -f1)/" \
    -e "s/da4f2cb3[0-9a-f]\\{56\\}/$(sha256sum "$tmp/patch" | cut -d' ' -f1)/" \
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
# Plain and diagnostic images must use the same loader path. Keep the
# packaged KWin, file capabilities and the normal Xwayland namespace.
verify_sddm() {
    local run=$tmp/$1/run
    test ! -e "$run/systemd/user/plasma-kwin_wayland.service.d"
    test ! -e "$run/opd2515-armada/kwin"
    test "$base/mesa-cache/$lib" -ef "$base/mesa/$lib"
    test "$(stat -c %a "$base/mesa-cache")" = 755
    test "$(find "$base/mesa-cache" -mindepth 1 | wc -l)" = 1
    test "$(cat "$run/$dropin")" = "$(printf '%s\n' '[Service]' \
        'ExecStartPre=-/usr/bin/ldconfig -X /run/opd2515-armada/mesa-cache')"
}
verify_sddm exact
test -s "$tmp/exact/run/environment.d/60-opd2515-mesa.conf"
sed 's|^exec /usr/share/sddm/scripts/wayland-session |printf "%s\\n" "$LD_LIBRARY_PATH" |' \
    "$base/mesa-session" > "$tmp/fake"
prefix=/run/opd2515-armada/mesa
test "$(env -u LD_LIBRARY_PATH sh "$tmp/fake" 'a b')" = "$(printf '%s\na b' "$prefix")"
for existing in "/opt/driver" "$prefix:/opt/driver"; do
    test "$(LD_LIBRARY_PATH="$existing" sh "$tmp/fake")" = "$prefix:/opt/driver"
done
stage gpu diagnostic
verify_sddm gpu
for f in "$profile" "$service" "$root/usr/bin/ldconfig"; do
    mv "$f" "$f.orig"
    name=missing-$(basename "$f")
    stage "$name" diagnostic
    test ! -e "$tmp/$name/run/$dropin"
    test ! -e "$base/mesa-cache"
    mv "$f.orig" "$f"
done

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
