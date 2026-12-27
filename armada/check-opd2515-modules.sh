#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

root=${1:?Pass a staging root}
release=${2:?Pass the kernel release}
tree="$root/usr/lib/modules/$release"
test -f "$tree/modules.dep.bin"
if [[ -n "$(find "$tree" \( -type f ! -perm -004 -o -type d ! -perm -005 \) -print -quit)" ]]; then
    echo "Unreadable module or index in $release" >&2
    exit 1
fi
for module in cpufreq_conservative hci_uart btqca btbcm ucsi_glink qcom-spmi-adc5-gen3 pmic_glink \
              qcom_battmgr xpad led-class-multicolor hid-playstation hid-nintendo hid-sony hid-steam; do
    abi=$(modinfo -b "$root" -k "$release" -F vermagic "$module")
    if [[ "$abi" != "$release "* ]]; then
        printf 'Unexpected module ABI for %s: %s\n' "$module" "$abi" >&2
        exit 1
    fi
done
# The OTG loader must match the connector driver's parameter interface.
modinfo -b "$root" -k "$release" -p ucsi_glink | grep '^opd2515_otg_enable:' >/dev/null

# The tablet relies on the normal USB/HID hotplug path and depmod indexes.
for driver in usbhid hid-generic xhci-hcd xhci-plat-hcd; do
    grep -Fq "/$driver.ko" "$tree/modules.builtin"
done
for driver in xpad hid_playstation hid_sony hid_nintendo hid_steam; do
    bus=hid:b0003
    if [[ $driver == xpad ]]; then bus=usb:v; fi
    pattern=$(awk -v bus="$bus" -v driver="$driver" \
        '$3 == driver && index($2, bus) == 1 {print $2; exit}' "$tree/modules.alias")
    [[ -n "$pattern" ]] || { echo "Missing USB alias for $driver" >&2; exit 1; }
    # Exercise the binary alias index without inserting host modules.
    modprobe -C /dev/null -d "$root" -S "$release" -R "${pattern//\*/0000}" | grep -Fx "$driver" >/dev/null
done
