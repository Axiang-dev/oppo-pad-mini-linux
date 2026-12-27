#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 1 && ! ( $# == 2 && $2 == --addon ) ]]; then
    printf 'Usage: %s ROOTFS_COPY [--addon]\n' "$0" >&2
    exit 2
fi
root=$(realpath -e -- "$1")
assets=$(cd -- "$(dirname -- "$0")/device-config" && pwd)
test "$root" != /
test "$(realpath -e -- "$root/etc")" = "$root/etc"
if [[ ${2:-} == --addon ]]; then
    # The boot seed is a partial tree without /usr/lib/os-release.
    test -f "$root/etc/systemd/system/opd2515-bluetooth-address.service"
    test ! -e "$root/usr/lib/os-release"
else
    grep -qx 'ID=armada' "$root/usr/lib/os-release"
fi
for path in etc/opd2515 etc/systemd/system etc/systemd/zram-generator.conf.d \
            etc/systemd/system/swap.target.wants; do
    test "$(realpath -m -- "$root/$path")" = "$root/$path"
done

install -D -m 0755 "$assets/opd2515-create-swap" "$root/etc/opd2515/create-swap"
install -D -m 0644 "$assets/99-opd2515-no-zram.conf" \
    "$root/etc/systemd/zram-generator.conf.d/99-opd2515-no-zram.conf"
install -D -m 0644 "$assets/opd2515-swapfile.service" \
    "$root/etc/systemd/system/opd2515-swapfile.service"
install -D -m 0644 "$assets/var-lib-opd2515-swap-swapfile.swap" \
    "$root/etc/systemd/system/var-lib-opd2515-swap-swapfile.swap"
systemctl --root="$root" enable var-lib-opd2515-swap-swapfile.swap
