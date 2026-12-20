#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

root=$(realpath -e -- "$1")
root=${root%/}
grep -qx 'ID=armada' "$root/usr/lib/os-release"

# The plugin is built against these versions from the pinned Armada image.
for abi in Qt6Core:6:6.11.2 Qt6DBus:6:6.11.2 Qt6Qml:6:6.11.2 KF6CoreAddons:6:6.31.0 KSysGuardSystemStats:2:6.8.2; do
    IFS=: read -r name soname version <<<"$abi"
    name="$root/usr/lib64/lib$name.so"
    if [[ "$(realpath -e -- "$name.$soname")" != "$name.$version" ]]; then
        printf 'Incompatible Armada monitor library: %s\n' "$name.$soname" >&2
        exit 1
    fi
done
