#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
export LC_ALL=C

if [[ $# != 3 ]]; then
    printf 'Usage: %s ARMADA_ROOTFS SDK_RPM_CACHE|- NEW_OUTPUT\n' "$0" >&2
    exit 2
fi

root=$(realpath -e -- "$1")
output=$(realpath -m -- "$3")
here=$(cd -- "$(dirname -- "$0")" && pwd)
source="$here/system-monitor"
library_dir="$root/usr/lib64"
loader="$root/usr/lib/ld-linux-aarch64.so.1"
library_path="$library_dir:$root/usr/lib"

test "$root" != /
test ! -e "$output"
test ! -L "$output"
test -f "$loader"
bash "$source/check-monitor-runtime.sh" "$root"

target=("$loader" --library-path "$library_path")
case "$(uname -m)" in
    x86_64)
        compiler=aarch64-linux-gnu-g++
        target=(qemu-aarch64-static "${target[@]}")
        ;;
    aarch64) compiler=g++ ;;
    *) printf 'Use an x86-64 or ARM64 Linux build host.\n' >&2; exit 1 ;;
esac
for tool in "$compiler" "${target[0]}" bsdtar readelf; do
    command -v "$tool" >/dev/null
done

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
manifest="$source/sdk-rpms.SHA256SUMS"
if [[ "$2" == - ]]; then
    cache="$work/rpms"
    python3 "$here/fetch-fedora-rpms.py" "$manifest" "$cache"
else
    cache=$(realpath -e -- "$2")
fi
sdk="$work/sdk"
mkdir "$sdk"
(
    cd "$cache"
    sha256sum --strict -c "$manifest"
    while read -r hash filename; do
        bsdtar -xf "$filename" -C "$sdk"
    done < "$manifest"
)

cp -- "$source/"{AdrenoGpuPlugin.cpp,metadata.json} "$work/"
cd "$work"
headers="$sdk/usr/include"
includes=(-I"$headers/qt6" -I"$headers/qt6/QtCore" -I"$headers/qt6/QtDBus"
          -I"$headers/qt6/QtQml" -I"$headers/KF6/KCoreAddons" -I"$headers/ksysguard")
"${target[@]}" "$sdk/usr/lib64/qt6/libexec/moc" "${includes[@]}" -DQT_NO_DEBUG \
    AdrenoGpuPlugin.cpp -o AdrenoGpuPlugin.moc
plugin=ksystemstats_plugin_gpu.so
# Link against the Armada runtime. The cross compiler's system libc can be older.
"$compiler" -std=c++20 -O2 -fPIC -shared -DQT_NO_DEBUG -Wl,-z,defs \
    -Wno-deprecated-declarations "${includes[@]}" \
    AdrenoGpuPlugin.cpp -nodefaultlibs -L"$library_dir" -L"$root/usr/lib" \
    -Wl,-rpath-link,"$library_path" -l:libQt6Core.so.6 -l:libQt6DBus.so.6 -l:libQt6Qml.so.6 \
    -l:libKF6CoreAddons.so.6 -l:libKSysGuardSystemStats.so.2 -l:libstdc++.so.6 \
    -lgcc -l:libgcc_s.so.1 -l:libc.so.6 -l:ld-linux-aarch64.so.1 -o "$plugin"
readelf -h "$plugin" | grep -Eq 'Machine:[[:space:]]+AArch64$'
sha256sum -- "$plugin" > SHA256SUMS
mkdir -- "$output"
install -m 0644 -- "$plugin" SHA256SUMS "$output/"
