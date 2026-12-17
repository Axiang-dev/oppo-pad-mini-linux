#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 2 ]]; then
    printf 'Usage: %s ROOTFS_COPY KERNEL_ARTIFACT_DIR\n' "$0" >&2
    exit 2
fi
dir=$(cd -- "$(dirname -- "$0")" && pwd)
root=$(realpath -e -- "$1")
artifact=$(realpath -e -- "$2")
assets="$dir/device-config"
release=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["kernel"]["release"])' "$dir/opd2515-build.lock.json")
test "$root" != /
test -d "$root/usr/lib/modules"
test "$(realpath -e "$root/lib")" = "$root/usr/lib"
test "$(realpath -e "$root/etc")" = "$root/etc"
test -d "$root/etc/systemd/system"
grep -qx 'ID=armada' "$root/usr/lib/os-release"
test ! -e "$root/lib/modules/$release"
(
    cd "$artifact"
    grep -F '  kernel-modules.tar.xz' SHA256SUMS | sha256sum -c -
)
tar -xJf "$artifact/kernel-modules.tar.xz" -C "$root/usr"
depmod -b "$root" "$release"

install -D -m 0755 "$assets/opd2515-usb-otg-load" "$root/etc/modprobe.d/opd2515-usb-otg-load"
install -D -m 0644 "$assets/opd2515-usb-otg.conf" "$root/etc/modprobe.d/opd2515-usb-otg.conf"
install -D -m 0755 "$assets/opd2515-otg-sleep-inhibit" "$root/var/lib/opd2515/usb-otg/opd2515-otg-sleep-inhibit"
install -D -m 0644 "$assets/90-opd2515-no-internal-controller.conf" \
    "$root/etc/systemd/system/armada-controller-type.service.d/90-opd2515-no-internal-controller.conf"
units=(opd2515-otg-sleep-inhibit.service opd2515-power-telemetry.service
       opd2515-xpad.service opd2515-playstation.service)
for unit in "${units[@]}"; do
    install -D -m 0644 "$assets/$unit" "$root/etc/systemd/system/$unit"
done
systemctl --root="$root" enable "${units[@]}"
for module in ucsi_glink qcom-spmi-adc5-gen3 pmic_glink qcom_battmgr xpad hid-playstation; do
    modinfo -b "$root" -k "$release" -F vermagic "$module" | grep -E "^$release "
done
