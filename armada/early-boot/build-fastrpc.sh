#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 2 ]]; then
    printf 'Usage: %s FASTRPC_SOURCE NEW_ARCHIVE\n' "$0" >&2
    exit 2
fi

source_tree=$(realpath -e -- "$1")
output=$(realpath -m -- "$2")
test ! -e "$output"
revision=cee3789f0dad7238908acf3c6fded7d17a71ba6a
test "$(git -C "$source_tree" rev-parse HEAD)" = "$revision"

scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch"/{source,sysroot,packages,runtime} "$scratch/runtime/lib"
git -C "$source_tree" archive "$revision" | tar -x -C "$scratch/source"

cd "$scratch/packages"
apt_options=(-o Acquire::Retries=2 -o Acquire::http::Timeout=30)
if [[ -n "${OPD2515_FASTRPC_APT_CONFIG:-}" ]]; then
    apt_options+=(-c "$OPD2515_FASTRPC_APT_CONFIG")
fi
apt-get "${apt_options[@]}" download \
    libyaml-dev:arm64=0.2.5-1build1 libyaml-0-2:arm64=0.2.5-1build1 \
    libbsd-dev:arm64=0.12.1-1build1.1 libbsd0:arm64=0.12.1-1build1.1 \
    libmd-dev:arm64=1.1.0-2build1.1 libmd0:arm64=1.1.0-2build1.1 \
    patchelf=0.18.0-1.1build1
for deb in ./*.deb; do dpkg-deb -x "$deb" "$scratch/sysroot"; done

include="$scratch/sysroot/usr/include"
lib="$scratch/sysroot/usr/lib/aarch64-linux-gnu"
export YAML_CFLAGS="-I$include"
export YAML_LIBS="-L$lib -lyaml"
export BSD_CFLAGS="-isystem $include/bsd -DLIBBSD_OVERLAY"
# The libbsd development linker script names an absolute system library path.
# Link the shared libraries extracted into this build's sysroot.
export BSD_LIBS="-L$lib -l:libbsd.so.0 -l:libmd.so.0"

cd "$scratch/source"
autoreconf -fi
CC=aarch64-linux-gnu-gcc LDFLAGS="-Wl,-rpath-link,$lib" ./configure \
    --host=aarch64-linux-gnu --prefix=/usr --with-config-base-dir=/run/opd-spk-test/fastrpc/config
make -C src -j8 adsprpcd libadsp_default_listener.la libadsprpc.la
cp src/adsprpcd "$scratch/runtime/"
cp -a src/.libs/libadsprpc.so* src/.libs/libadsp_default_listener.so* "$scratch/runtime/lib/"
cp -a "$lib"/libyaml-0.so.2* "$lib"/libbsd.so.0* "$lib"/libmd.so.0* "$scratch/runtime/lib/"
aarch64-linux-gnu-strip --strip-debug "$scratch/runtime/adsprpcd" \
    "$scratch/runtime/lib/libadsprpc.so.1.0.0" "$scratch/runtime/lib/libadsp_default_listener.so.1.0.0"
# The speaker service supplies LD_LIBRARY_PATH for its unpacked runtime.
"$scratch/sysroot/usr/bin/patchelf" --remove-rpath "$scratch/runtime/lib/libadsp_default_listener.so.1.0.0"
aarch64-linux-gnu-readelf -h "$scratch/runtime/adsprpcd" | grep -q 'AArch64'
tar -C "$scratch" --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cJf "$output" runtime
