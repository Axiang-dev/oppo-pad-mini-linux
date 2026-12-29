#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Local test for the trusted, locked ARM64 image. No live services or GPU.
set -euo pipefail
if [[ $# != 2 || $EUID != 0 ]]; then
    echo 'Usage as root in a disposable Linux builder: check-mesa-loader.sh PINNED_ROOT RUNTIME' >&2
    exit 2
fi
src=$(realpath -e "$1")
runtime=$(realpath -e "$2")
repo=$(cd "$(dirname "$0")/.." && pwd)
test "$src" != /
(
    cd "$src"
    sha256sum --quiet -c - <<'PINS'
757da47b5583abdd2ff7a0da6f810c8786b919ea9e766d9d72827a243efa5758  usr/bin/ldconfig
78471431cacc6ec3176652b9be53828c7146f6046cd64fd25f145b296b919158  usr/lib/ld-linux-aarch64.so.1
325ef8d206243a481aa3046b24cb7f641fdfb6e5a8cb40740cdbb2dc5837b85c  usr/lib64/libEGL_mesa.so.0
b44a8aa6b88d78230e20343bfd5628980446da2e642702c32ab9b713e69d5e6f  usr/lib64/libgallium-26.2.6.so
PINS
)
printf '%s  %s\n' 9460a129204d15d995b2c79d2e0c18ee5a5a86922a00e78a4107b645609d1c43 \
    "$runtime/libgallium.xz" | sha256sum --quiet -c -
root=$(mktemp -d)
trap 'rmdir "$root"' EXIT
# The mount namespace exits before the parent removes the empty directory.
unshare --mount --propagation private bash -se -- "$root" "$src" "$runtime" "$repo" <<'TEST'
set -euo pipefail
root=$1 src=$2 runtime=$3 repo=$4
mount -t tmpfs -o size=192M,mode=0755 none "$root"
mkdir -p "$root"/{usr,etc/ld.so.conf.d,var/cache/ldconfig,run/opd2515-armada}
mount --bind "$src/usr" "$root/usr"
mount -o remount,bind,ro "$root/usr"
ln -s usr/lib "$root/lib"
ln -s usr/lib64 "$root/lib64"
cp "$src/etc/ld.so.conf" "$root/etc/"
cp "$(command -v qemu-aarch64-static)" "$root/qemu"
base=$root/run/opd2515-armada
# Only the device marker may be absent on a pristine Armada base.
mkdir -p "$root/fixture/usr/lib/armada/devices"
touch "$root/fixture/usr/lib/armada/devices/oppo-pad-mini.conf"
ln -s "$root/usr/bin" "$root/fixture/usr/bin"
ln -s "$root/usr/lib64" "$root/fixture/usr/lib64"
ln -s "$root/usr/lib/systemd" "$root/fixture/usr/lib/systemd"
sh "$repo/armada/early-boot/sources/bin/armada-mesa" "$root/fixture" "$base" \
    "$runtime/libgallium.xz" /usr/bin/env
arm() {
    env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin chroot "$root" /qemu "$@"
}
lookup() {
    arm /lib/ld-linux-aarch64.so.1 --list /lib64/libEGL_mesa.so.0 |
        awk '$1 == "libgallium-26.2.6.so" {print $3}'
}
# First boot against an existing rootfs, then a normal RPM cache refresh
# with the configuration staged by the current image builder.
lib=libgallium-26.2.6.so
cache=/run/opd2515-armada/mesa-cache
arm /usr/bin/ldconfig -X
old=$(lookup)
[[ $old == "/lib64/$lib" || $old == "/usr/lib64/$lib" ]]
grep -Fxq "ExecStartPre=-/usr/bin/ldconfig -X $cache" \
    "$root/run/systemd/system/sddm.service.d/50-opd2515-mesa.conf"
arm /usr/bin/ldconfig -X "$cache"
test "$(lookup)" = "$cache/$lib"
python3 -B - "$repo" "$root" <<'PY'
from pathlib import Path
import runpy, sys
repo, root = map(Path, sys.argv[1:])
stage = runpy.run_path(str(repo / "armada/stage-opd2515-profile.py"))
for change in stage["mesa_changes"](root):
    stage["install"](*change)
PY
arm /usr/bin/ldconfig -X
test "$(lookup)" = "$cache/$lib"
# Old entries and a different Mesa package do not supply this path.
mv "$base/mesa-cache" "$base/disabled"
test "$(lookup)" = "$old"
arm /usr/bin/ldconfig -X
test "$(lookup)" = "$old"
echo "ARM64 Gallium lookup, cache refresh and fallback passed"
TEST
